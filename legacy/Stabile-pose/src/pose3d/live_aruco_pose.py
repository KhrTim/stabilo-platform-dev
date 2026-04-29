"""
Live Multi-Camera ArUco Marker Pose Estimation with 3D Reconstruction

Detects ArUco markers placed on body landmarks and triangulates their 3D
positions using calibrated stereo cameras. No deep learning required.

Marker layout (DICT_4X4_50):
  ID 0 – Left Shoulder
  ID 1 – Right Shoulder
  ID 2 – Throat (below throat / upper sternum)
  ID 3 – Belly

Connections (torso diamond):
  0-1  shoulder bar
  0-2, 1-2  V up to throat
  0-3, 1-3  V down to belly
  2-3  centre spine line

Visibility rules:
  - Both cameras must see a marker for 3D triangulation.
  - If only one (or zero) cameras see a marker, the last known 3D position
    is shown greyed-out and a red error banner lists the lost markers.
"""

import io
import sys

import cv2
import matplotlib
matplotlib.use('Agg')          # must be before pyplot import
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401 – registers 3D projection
import numpy as np

from pose3d.reconstruction import (
    get_camera_pose,
    load_extrinsic_calibration,
    load_intrinsic_calibration,
    triangulate_point,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MARKER_NAMES: dict[int, str] = {
    0: "L.Shoulder",
    1: "R.Shoulder",
    2: "Throat",
    3: "Belly",
}
MARKER_IDS = [0, 1, 2, 3]

# Edges connecting markers – forms a diamond / torso outline
CONNECTIONS = [(0, 1), (0, 2), (1, 2), (0, 3), (1, 3), (2, 3)]

# BGR draw colours per marker
MARKER_COLORS_BGR: dict[int, tuple[int, int, int]] = {
    0: (255, 180,   0),   # cyan-ish
    1: (  0, 150, 255),   # orange
    2: ( 80, 220,  80),   # green
    3: (200,   0, 200),   # purple
}

# Matplotlib RGB colours (0-1) per marker
MARKER_COLORS_MPL: dict[int, tuple[float, float, float]] = {
    0: (1.00, 0.71, 0.00),
    1: (0.00, 0.59, 1.00),
    2: (0.31, 0.86, 0.31),
    3: (0.78, 0.00, 0.78),
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_aruco_detector():
    """
    Build an ArUco detector compatible with both OpenCV 4.6 and 4.7+.
    Returns either an ArucoDetector object (new API) or a (dict, params) tuple
    for the legacy detectMarkers() function.
    """
    aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    try:
        # OpenCV 4.7+
        params = cv2.aruco.DetectorParameters()
        return cv2.aruco.ArucoDetector(aruco_dict, params)
    except AttributeError:
        # OpenCV 4.6 and earlier
        params = cv2.aruco.DetectorParameters_create()  # type: ignore[attr-defined]
        return (aruco_dict, params)


# ---------------------------------------------------------------------------
# Main class
# ---------------------------------------------------------------------------

class LiveArucoPose3D:
    """
    Live multi-camera ArUco marker tracking with stereo 3D reconstruction.

    Requires at least 2 calibrated cameras with existing intrinsic/extrinsic
    calibration pickle files produced by the calibration pipeline.
    """

    def __init__(
        self,
        camera_ids: list[int],
        calib_dir: str = "calibration_data",
        width: int = 640,
        height: int = 480,
        z_offset: float = 0.0,
        marker_size_mm: float = 50.0,
    ):
        self.camera_ids    = list(camera_ids)
        self.num_cameras   = len(camera_ids)
        self.calib_dir     = calib_dir
        self.width         = width
        self.height        = height
        self.z_offset      = float(z_offset)
        self.marker_size_mm = float(marker_size_mm)

        # Calibration (populated by _load_calibration)
        self.intrinsics: dict = {}   # cam_id -> calibration dict
        self.extrinsic          = None
        self.Rmat: dict         = {}  # cam_id -> 3×3 rotation matrix
        self.Tvec: dict         = {}  # cam_id -> 3×1 translation vector

        # ArUco detector (new or old API)
        _det = _build_aruco_detector()
        if isinstance(_det, tuple):
            self._old_api    = True
            self._aruco_dict = _det[0]
            self._params     = _det[1]
            self._detector   = None
        else:
            self._old_api    = False
            self._detector   = _det

        # Per-marker tracking state
        self.last_known: dict[int, np.ndarray] = {}   # last valid 3D position
        self.visible:    dict[int, bool]        = {m: False for m in MARKER_IDS}

        # 3D view state
        self.show_3d   = True
        self.view_azim = 45.0
        self.view_elev = 30.0

        self._load_calibration()

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    def _load_calibration(self) -> None:
        for cam_id in self.camera_ids:
            self.intrinsics[cam_id] = load_intrinsic_calibration(
                cam_id, self.calib_dir
            )
        self.extrinsic = load_extrinsic_calibration(
            self.camera_ids, self.calib_dir
        )
        for cam_id in self.camera_ids:
            R, T = get_camera_pose(cam_id, self.camera_ids, self.extrinsic)
            self.Rmat[cam_id] = R
            self.Tvec[cam_id] = T

    def _open_cameras(self) -> list:
        caps = []
        for cam_id in self.camera_ids:
            if sys.platform == "win32":
                cap = cv2.VideoCapture(cam_id, cv2.CAP_DSHOW)
            else:
                cap = cv2.VideoCapture(cam_id)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH,  self.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            cap.set(cv2.CAP_PROP_FPS, 30)
            if not cap.isOpened():
                raise RuntimeError(f"Cannot open camera {cam_id}")
            # Drain stale buffer frames
            for _ in range(5):
                cap.grab()
            caps.append(cap)
        return caps

    # ------------------------------------------------------------------
    # Detection
    # ------------------------------------------------------------------

    def _detect_markers(self, frame: np.ndarray) -> dict[int, tuple[float, float]]:
        """
        Detect ArUco markers in one camera frame.

        Returns:
            {marker_id: (centre_x, centre_y)} for every marker whose ID is
            in MARKER_IDS and is visible in this frame.
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if self._old_api:
            corners, ids, _ = cv2.aruco.detectMarkers(  # type: ignore[attr-defined]
                gray, self._aruco_dict, parameters=self._params
            )
        else:
            corners, ids, _ = self._detector.detectMarkers(gray)  # type: ignore[union-attr]

        result: dict[int, tuple[float, float]] = {}
        if ids is not None:
            for i, mid in enumerate(ids.ravel()):
                mid = int(mid)
                if mid in MARKER_IDS:
                    cx = float(corners[i][0, :, 0].mean())
                    cy = float(corners[i][0, :, 1].mean())
                    result[mid] = (cx, cy)
        return result

    # ------------------------------------------------------------------
    # 3D reconstruction
    # ------------------------------------------------------------------

    def _triangulate_markers(
        self,
        detections_per_cam: dict[int, dict[int, tuple[float, float]]],
    ) -> dict[int, np.ndarray | None]:
        """
        Triangulate each marker using the first two cameras that see it.

        Returns:
            {marker_id: np.array([X, Y, Z]) or None if fewer than 2 cameras
             can see the marker}
        """
        results: dict[int, np.ndarray | None] = {}

        for mid in MARKER_IDS:
            seeing = [
                (cam_id, detections_per_cam[cam_id][mid])
                for cam_id in self.camera_ids
                if mid in detections_per_cam.get(cam_id, {})
            ]
            if len(seeing) < 2:
                results[mid] = None
                continue

            cam1, pt1 = seeing[0]
            cam2, pt2 = seeing[1]

            K1 = self.intrinsics[cam1]["camera_matrix"]
            D1 = self.intrinsics[cam1]["dist_coeffs"]
            K2 = self.intrinsics[cam2]["camera_matrix"]
            D2 = self.intrinsics[cam2]["dist_coeffs"]
            R2 = self.Rmat[cam2]
            T2 = self.Tvec[cam2]

            try:
                pt3d = np.array(
                    triangulate_point(pt1, pt2, K1, D1, K2, D2, R2, T2),
                    dtype=float,
                )
                pt3d[2] += self.z_offset
                results[mid] = pt3d
            except Exception:
                results[mid] = None

        return results

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def _draw_2d_overlay(
        self,
        frame: np.ndarray,
        detections: dict[int, tuple[float, float]],
        lost_ids: list[int],
    ) -> np.ndarray:
        """Annotate a camera frame with detected markers and a lost-marker banner."""
        for mid, (cx, cy) in detections.items():
            color = MARKER_COLORS_BGR.get(mid, (200, 200, 200))
            ix, iy = int(cx), int(cy)
            cv2.circle(frame, (ix, iy), 8, color, -1)
            cv2.circle(frame, (ix, iy), 11, (255, 255, 255), 1)
            cv2.putText(
                frame, MARKER_NAMES.get(mid, str(mid)),
                (ix + 13, iy + 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.48, color, 1, cv2.LINE_AA,
            )

        if lost_ids:
            names = [MARKER_NAMES.get(m, str(m)) for m in lost_ids]
            msg = "LOST: " + ", ".join(names)
            cv2.rectangle(frame, (0, 0), (frame.shape[1], 30), (30, 30, 180), -1)
            cv2.putText(
                frame, msg, (8, 21),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA,
            )
        return frame

    # ------------------------------------------------------------------
    # 3D visualisation
    # ------------------------------------------------------------------

    def _render_3d(
        self,
        positions_3d: dict[int, np.ndarray | None],
    ) -> np.ndarray | None:
        """
        Render the 4-marker torso diamond into a BGR numpy image via matplotlib.

        Live markers are shown at full opacity; lost markers use their last
        known position drawn at reduced opacity.
        """
        fig = plt.figure(figsize=(5, 5), facecolor="#1e1e2e")
        ax = fig.add_subplot(111, projection="3d")
        ax.set_facecolor("#1e1e2e")
        ax.view_init(elev=self.view_elev, azim=self.view_azim)

        # Collect all known positions for axis scaling
        all_pts: list[np.ndarray] = []
        for mid in MARKER_IDS:
            pt = positions_3d.get(mid)
            if pt is None:
                pt = self.last_known.get(mid)
            if pt is not None:
                all_pts.append(pt)

        if all_pts:
            arr = np.array(all_pts)
            cx, cy, cz = arr.mean(axis=0)
            rng = max(float(np.ptp(arr, axis=0).max()) * 0.7, 200.0)
        else:
            cx, cy, cz = 0.0, 0.0, 0.0
            rng = 500.0

        ax.set_xlim(cx - rng, cx + rng)
        ax.set_ylim(cy - rng, cy + rng)
        ax.set_zlim(cz - rng, cz + rng)

        ax.set_xlabel("X", color="#cdd6f4", fontsize=8)
        ax.set_ylabel("Y", color="#cdd6f4", fontsize=8)
        ax.set_zlabel("Z", color="#cdd6f4", fontsize=8)
        ax.tick_params(colors="#585b70", labelsize=6)
        for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
            pane.fill = False
            pane.set_edgecolor("#313244")

        # Build display positions: live position if available, else last known
        pts: dict[int, tuple[np.ndarray, bool]] = {}  # mid -> (pos, is_lost)
        for mid in MARKER_IDS:
            live = positions_3d.get(mid)
            if live is not None:
                pts[mid] = (live, False)
            elif mid in self.last_known:
                pts[mid] = (self.last_known[mid], True)

        # Draw edges
        for a, b in CONNECTIONS:
            if a not in pts or b not in pts:
                continue
            pa, la = pts[a]
            pb, lb = pts[b]
            lost  = la or lb
            color = "#555566" if lost else "#89b4fa"
            alpha = 0.35    if lost else 0.85
            ax.plot(
                [pa[0], pb[0]], [pa[1], pb[1]], [pa[2], pb[2]],
                color=color, linewidth=2.0, alpha=alpha,
            )

        # Draw marker points
        for mid, (pt, lost) in pts.items():
            r, g, b = MARKER_COLORS_MPL[mid]
            alpha = 0.3 if lost else 1.0
            ax.scatter(
                pt[0], pt[1], pt[2],
                s=90, c=[[r, g, b, alpha]], depthshade=False,
            )
            ax.text(
                pt[0], pt[1], pt[2] + rng * 0.06,
                MARKER_NAMES[mid],
                color="#888899" if lost else "#cdd6f4",
                fontsize=7,
            )

        plt.tight_layout(pad=0.3)
        buf = io.BytesIO()
        fig.savefig(
            buf, format="png", dpi=80, bbox_inches="tight",
            facecolor=fig.get_facecolor(),
        )
        buf.seek(0)
        plt.close(fig)

        arr = np.frombuffer(buf.getvalue(), dtype=np.uint8)
        return cv2.imdecode(arr, cv2.IMREAD_COLOR)

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------

    def run(self) -> None:
        """Open cameras and run the detection + visualisation loop until 'q'."""
        caps = self._open_cameras()

        print("=" * 60)
        print("ArUco Pose 3D  –  classical CV, no deep learning")
        print("Markers: 0=L.Shoulder  1=R.Shoulder  2=Throat  3=Belly")
        print("Keys:    q=quit  3=toggle-3D  a/d=azimuth  w/z=elevation")
        print("=" * 60)

        try:
            while True:
                # Synchronized grab (all cameras first, then retrieve)
                for cap in caps:
                    cap.grab()
                frames: list[np.ndarray] = []
                for cap in caps:
                    ret, frame = cap.retrieve()
                    if not ret:
                        frame = np.zeros((self.height, self.width, 3), np.uint8)
                        cv2.putText(
                            frame, "NO SIGNAL", (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 180), 2,
                        )
                    frames.append(frame)

                # Detect in each camera
                detections_per_cam: dict[int, dict[int, tuple[float, float]]] = {
                    cam_id: self._detect_markers(frames[i])
                    for i, cam_id in enumerate(self.camera_ids)
                }

                # Triangulate
                positions_3d = self._triangulate_markers(detections_per_cam)

                # Update state and collect lost markers
                lost_ids: list[int] = []
                for mid in MARKER_IDS:
                    pt3d = positions_3d.get(mid)
                    if pt3d is not None:
                        self.last_known[mid] = pt3d.copy()
                        self.visible[mid] = True
                    else:
                        self.visible[mid] = False
                        lost_ids.append(mid)

                # Build display frames
                display: list[np.ndarray] = []
                for i, cam_id in enumerate(self.camera_ids):
                    vis = frames[i].copy()
                    self._draw_2d_overlay(vis, detections_per_cam[cam_id], lost_ids)
                    h, w = vis.shape[:2]
                    cv2.putText(
                        vis, f"Cam {cam_id}", (w - 90, h - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (160, 160, 160), 1,
                    )
                    display.append(vis)

                # Stack + scale cameras
                combined = np.vstack(display)
                max_h = 900
                if combined.shape[0] > max_h:
                    s = max_h / combined.shape[0]
                    combined = cv2.resize(
                        combined, (int(combined.shape[1] * s), max_h)
                    )
                cv2.imshow("ArUco Pose 3D – Cameras", combined)

                # 3D view
                if self.show_3d:
                    img_3d = self._render_3d(positions_3d)
                    if img_3d is not None:
                        cv2.imshow("ArUco Pose 3D – 3D View", img_3d)

                # Console status line
                n_vis = sum(1 for m in MARKER_IDS if self.visible[m])
                if lost_ids:
                    lost_str = ", ".join(MARKER_NAMES[m] for m in lost_ids)
                    print(f"\r[{n_vis}/4 visible] LOST: {lost_str:<30}", end="", flush=True)
                else:
                    print("\r[4/4 visible] All markers tracked               ", end="", flush=True)

                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                elif key == ord("3"):
                    self.show_3d = not self.show_3d
                    if not self.show_3d:
                        cv2.destroyWindow("ArUco Pose 3D – 3D View")
                elif key == ord("a"):
                    self.view_azim = (self.view_azim - 5) % 360
                elif key == ord("d"):
                    self.view_azim = (self.view_azim + 5) % 360
                elif key == ord("w"):
                    self.view_elev = min(self.view_elev + 5, 90)
                elif key == ord("z"):
                    self.view_elev = max(self.view_elev - 5, -90)

        finally:
            print()
            for cap in caps:
                cap.release()
            cv2.destroyAllWindows()

    def cleanup(self) -> None:
        """No-op – resources released in run() finally block."""
