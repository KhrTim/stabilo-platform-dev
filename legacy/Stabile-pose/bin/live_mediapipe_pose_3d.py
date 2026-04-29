#!/usr/bin/env python3
"""
Live dual-camera MediaPipe Pose + 3D reconstruction.

Both cameras are grabbed synchronously (grab/retrieve pattern to minimise
temporal skew), each frame is processed by MediaPipe PoseLandmarker, and the
33 landmarks are triangulated into 3D using existing intrinsic + extrinsic
calibration data.

A matplotlib Agg canvas (no Qt/Tk conflict) renders the 3D skeleton and is
composited into the right-hand OpenCV window.

Usage:
    live-mediapipe-pose-3d --cameras 0 1
    live-mediapipe-pose-3d --cameras 0 1 --width 640 --height 480
    live-mediapipe-pose-3d --cameras 0 1 --model pose_landmarker_lite.task

Controls:
    q  - quit
    s  - save snapshot
    a/d - rotate 3D view left/right
    w/z - rotate 3D view up/down
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import threading
import time
import urllib.request
from typing import List, Optional, Tuple

import cv2
import numpy as np

DEFAULT_POSE_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_lite/float16/latest/pose_landmarker_lite.task"
)

# MediaPipe 33-landmark connections as (start_idx, end_idx) pairs
MP_POSE_CONNECTIONS: List[Tuple[int, int]] = [
    (0, 1), (1, 2), (2, 3), (3, 7),
    (0, 4), (4, 5), (5, 6), (6, 8),
    (9, 10),
    (11, 12),
    (11, 13), (13, 15), (15, 17), (15, 19), (15, 21), (17, 19),
    (12, 14), (14, 16), (16, 18), (16, 20), (16, 22), (18, 20),
    (11, 23), (12, 24), (23, 24),
    (23, 25), (24, 26), (25, 27), (26, 28),
    (27, 29), (28, 30), (29, 31), (30, 32), (27, 31), (28, 32),
]


# ---------------------------------------------------------------------------
# Calibration loading
# ---------------------------------------------------------------------------

def _load_calibration(cam_ids: List[int], calib_dir: pathlib.Path):
    """Load intrinsic + extrinsic calibration from pickle files."""
    import pickle

    intrinsics = {}
    for cid in cam_ids:
        p = calib_dir / f"camera_{cid}_intrinsic_latest.pkl"
        if not p.exists():
            raise FileNotFoundError(
                f"Intrinsic calibration not found: {p}\n"
                f"Run: calibrate-intrinsic {cid}"
            )
        with open(p, "rb") as f:
            intrinsics[cid] = pickle.load(f)

    ids_str = "_".join(str(c) for c in sorted(cam_ids))
    ex_path = calib_dir / f"multicam_{ids_str}_extrinsic_latest.pkl"
    if not ex_path.exists():
        raise FileNotFoundError(
            f"Extrinsic calibration not found: {ex_path}\n"
            f"Run: calibrate-extrinsic {' '.join(map(str, cam_ids))}"
        )
    with open(ex_path, "rb") as f:
        extrinsic = pickle.load(f)

    return intrinsics, extrinsic


def _projection_matrices(cam_ids, intrinsics, extrinsic):
    """Return K0,D0,P0, K1,D1,P1, R, T — all cached (computed once)."""
    cid0, cid1 = cam_ids[0], cam_ids[1]

    K0 = np.array(intrinsics[cid0]["camera_matrix"], dtype=np.float64)
    D0 = np.array(intrinsics[cid0]["dist_coeffs"], dtype=np.float64).flatten()

    K1 = np.array(intrinsics[cid1]["camera_matrix"], dtype=np.float64)
    D1 = np.array(intrinsics[cid1]["dist_coeffs"], dtype=np.float64).flatten()

    pair_key = f"cam{cid0}_to_cam{cid1}"
    params = extrinsic["extrinsic_params"][pair_key]
    R = np.array(params["rotation_matrix"], dtype=np.float64)
    T = np.array(params["translation"], dtype=np.float64).reshape(3, 1)

    # Pre-compute projection matrices once — not every frame
    P0 = K0 @ np.hstack([np.eye(3), np.zeros((3, 1))])
    P1 = K1 @ np.hstack([R, T])

    return (K0, D0, P0), (K1, D1, P1), R, T


# ---------------------------------------------------------------------------
# Model download
# ---------------------------------------------------------------------------

def _ensure_model(model_path: pathlib.Path) -> None:
    if model_path.exists() and model_path.stat().st_size > 0:
        return
    model_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading pose model…\n  -> {model_path}")
    urllib.request.urlretrieve(DEFAULT_POSE_MODEL_URL, model_path)


# ---------------------------------------------------------------------------
# Camera helpers
# ---------------------------------------------------------------------------

def _open_camera(cam_id: int, width: int, height: int) -> cv2.VideoCapture:
    if sys.platform == "win32":
        cap = cv2.VideoCapture(cam_id, cv2.CAP_DSHOW)
    else:
        cap = cv2.VideoCapture(cam_id)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap


# ---------------------------------------------------------------------------
# 2-D drawing helpers
# ---------------------------------------------------------------------------

def _draw_2d_pose(frame: np.ndarray, landmarks: list, h: int, w: int) -> None:
    pts = []
    for lm in landmarks:
        if lm.x is None or lm.y is None:
            pts.append(None)
        else:
            x = int(max(0, min(w - 1, lm.x * w)))
            y = int(max(0, min(h - 1, lm.y * h)))
            pts.append((x, y))

    for s, e in MP_POSE_CONNECTIONS:
        if pts[s] and pts[e]:
            cv2.line(frame, pts[s], pts[e], (0, 200, 0), 2, cv2.LINE_AA)
    for p in pts:
        if p:
            cv2.circle(frame, p, 3, (0, 140, 255), -1, cv2.LINE_AA)


# ---------------------------------------------------------------------------
# Triangulation
# ---------------------------------------------------------------------------

def _triangulate_landmarks(
    lms0: list,
    lms1: list,
    frame_w: int,
    frame_h: int,
    K0, D0, P0,
    K1, D1, P1,
) -> Optional[np.ndarray]:
    """Triangulate 33 pose landmarks to 3-D (mm). P0/P1 are pre-computed."""
    pts0, pts1 = [], []
    for lm0, lm1 in zip(lms0, lms1):
        if any(v is None for v in (lm0.x, lm0.y, lm1.x, lm1.y)):
            return None
        pts0.append([lm0.x * frame_w, lm0.y * frame_h])
        pts1.append([lm1.x * frame_w, lm1.y * frame_h])

    pts0_np = np.array(pts0, dtype=np.float32).reshape(-1, 1, 2)
    pts1_np = np.array(pts1, dtype=np.float32).reshape(-1, 1, 2)

    pts0_u = cv2.undistortPoints(pts0_np, K0, D0, P=K0).reshape(-1, 2)
    pts1_u = cv2.undistortPoints(pts1_np, K1, D1, P=K1).reshape(-1, 2)

    pts4d = cv2.triangulatePoints(P0, P1, pts0_u.T, pts1_u.T)
    pts3d = (pts4d[:3] / pts4d[3]).T  # (33, 3) in mm
    return pts3d


# ---------------------------------------------------------------------------
# Fast 3-D rendering via OpenCV perspective projection (no matplotlib)
# ---------------------------------------------------------------------------

def _rotation_matrix(azim_deg: float, elev_deg: float) -> np.ndarray:
    """Build view rotation matrix from azimuth and elevation angles."""
    az = np.radians(azim_deg)
    el = np.radians(elev_deg)
    Ry = np.array([[np.cos(az), 0, np.sin(az)],
                   [0,          1, 0          ],
                   [-np.sin(az),0, np.cos(az)]])
    Rx = np.array([[1, 0,        0         ],
                   [0, np.cos(el), -np.sin(el)],
                   [0, np.sin(el),  np.cos(el)]])
    return Rx @ Ry


def _render_3d(
    pts3d: Optional[np.ndarray],
    canvas_size: Tuple[int, int],
    azim: float,
    elev: float,
) -> np.ndarray:
    """
    Render 3D skeleton using pure OpenCV perspective projection.
    ~100-300x faster than matplotlib Agg backend.
    """
    w, h = canvas_size
    BG_COLOR = (30, 30, 46)   # #1e1e2e
    BONE_COLOR = (161, 227, 166)  # greenish
    JOINT_COLOR = (255, 165, 0)   # orange

    canvas = np.full((h, w, 3), BG_COLOR, dtype=np.uint8)

    # Label
    cv2.putText(canvas, "MediaPipe 3D", (8, 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 200), 1, cv2.LINE_AA)

    if pts3d is None or len(pts3d) == 0:
        cv2.putText(canvas, "no pose", (w // 2 - 35, h // 2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (100, 100, 120), 1)
        return canvas

    # Centre the skeleton
    centroid = pts3d.mean(axis=0)
    pts = pts3d - centroid

    # Scale so the skeleton fits nicely in the canvas
    scale = pts3d.ptp(axis=0).max()
    scale = max(scale, 1.0)
    pts = pts / scale

    # Apply view rotation
    R = _rotation_matrix(azim, elev)
    pts_rot = (R @ pts.T).T  # (N, 3)

    # Perspective projection (virtual camera at Z = -2)
    fov_scale = min(w, h) * 0.4
    cam_z = -2.0
    px, py = [], []
    for p in pts_rot:
        dz = p[2] - cam_z
        if dz <= 0.01:
            dz = 0.01
        xi = int(w / 2 + p[0] / dz * fov_scale)
        yi = int(h / 2 + p[1] / dz * fov_scale)
        px.append(xi)
        py.append(yi)

    # Draw bones
    for s, e in MP_POSE_CONNECTIONS:
        if 0 <= px[s] < w and 0 <= py[s] < h and 0 <= px[e] < w and 0 <= py[e] < h:
            cv2.line(canvas, (px[s], py[s]), (px[e], py[e]),
                     BONE_COLOR, 2, cv2.LINE_AA)

    # Draw joints
    for xi, yi in zip(px, py):
        if 0 <= xi < w and 0 <= yi < h:
            cv2.circle(canvas, (xi, yi), 4, JOINT_COLOR, -1, cv2.LINE_AA)

    return canvas


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main() -> int:
    root = pathlib.Path(__file__).resolve().parent.parent
    default_cache = root / ".cache" / "mediapipe" / "pose_landmarker_lite.task"
    default_calib = root / "calibration_data"

    parser = argparse.ArgumentParser(
        description="Live dual-camera MediaPipe Pose + 3D reconstruction"
    )
    parser.add_argument("--cameras", type=int, nargs=2, required=True,
                        metavar=("CAM1", "CAM2"),
                        help="Two camera IDs, e.g. --cameras 0 1")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--model", type=pathlib.Path, default=None,
                        help="Path to *.task model file (auto-downloaded if omitted)")
    parser.add_argument("--model-cache", type=pathlib.Path, default=default_cache)
    parser.add_argument("--calibration-dir", type=pathlib.Path, default=default_calib)
    parser.add_argument("--min-detection-confidence", type=float, default=0.5)
    parser.add_argument("--min-presence-confidence", type=float, default=0.5)
    parser.add_argument("--min-tracking-confidence", type=float, default=0.5)
    args = parser.parse_args()

    # --- mediapipe imports ---
    try:
        import mediapipe  # noqa: F401
        from mediapipe.tasks.python import BaseOptions
        from mediapipe.tasks.python.vision import (
            PoseLandmarker,
            PoseLandmarkerOptions,
            RunningMode,
        )
        from mediapipe.tasks.python.vision.core.image import Image as MPImage
        from mediapipe.tasks.python.vision.core.image import ImageFormat
    except ImportError as exc:
        print(
            f"[ERROR] MediaPipe import failed: {exc!r}\n"
            f"        Python: {sys.executable}\n"
            f"        Run: \"{sys.executable}\" -m pip install mediapipe"
        )
        return 1

    # --- model ---
    model_path = args.model or args.model_cache
    if args.model is None:
        _ensure_model(model_path)
    if not model_path.exists():
        print(f"[ERROR] Model file not found: {model_path}")
        return 1

    # --- calibration ---
    cam_ids = args.cameras
    try:
        intrinsics, extrinsic = _load_calibration(cam_ids, args.calibration_dir)
        (K0, D0, P0_mat), (K1, D1, P1_mat), R, T = _projection_matrices(
            cam_ids, intrinsics, extrinsic
        )
        calib_ok = True
    except FileNotFoundError as exc:
        print(f"[WARN] Calibration not loaded: {exc}")
        print("       3D view will be disabled until calibrated.")
        calib_ok = False
        K0 = D0 = P0_mat = K1 = D1 = P1_mat = R = T = None

    # --- cameras ---
    caps = [_open_camera(cid, args.width, args.height) for cid in cam_ids]
    for i, cap in enumerate(caps):
        if not cap.isOpened():
            print(f"[ERROR] Could not open camera {cam_ids[i]}")
            for c in caps:
                c.release()
            return 1

    # --- landmarkers (one per camera) ---
    options0 = PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(model_path)),
        running_mode=RunningMode.VIDEO,
        min_pose_detection_confidence=args.min_detection_confidence,
        min_pose_presence_confidence=args.min_presence_confidence,
        min_tracking_confidence=args.min_tracking_confidence,
    )
    options1 = PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(model_path)),
        running_mode=RunningMode.VIDEO,
        min_pose_detection_confidence=args.min_detection_confidence,
        min_pose_presence_confidence=args.min_presence_confidence,
        min_tracking_confidence=args.min_tracking_confidence,
    )

    print("=" * 60)
    print("MediaPipe Pose 3D  —  dual-camera")
    print("=" * 60)
    print(f"Cameras: {cam_ids}   Resolution: {args.width}x{args.height}")
    print(f"Model:   {model_path}")
    print(f"Calibration: {'OK' if calib_ok else 'MISSING – 3D disabled'}")
    print("Controls: q=quit  s=snapshot  a/d=rotate  w/z=tilt")
    print("=" * 60)

    W, H = args.width, args.height
    view3d_w, view3d_h = 480, 480
    azim, elev = -90.0, -75.0
    snap_idx = 0
    t0 = time.monotonic()

    with (
        PoseLandmarker.create_from_options(options0) as lm0,
        PoseLandmarker.create_from_options(options1) as lm1,
    ):
        while True:
            # --- Grab all cameras simultaneously (minimise temporal skew) ---
            for cap in caps:
                cap.grab()
            frames = []
            for cap in caps:
                ok, frame = cap.retrieve()
                frames.append(frame if ok else np.zeros((H, W, 3), dtype=np.uint8))

            # Real timestamp (ms) — required by MediaPipe VIDEO mode
            frame_ts_ms = int((time.monotonic() - t0) * 1000)

            # --- Parallel MediaPipe inference on both cameras ---
            results: list = [None, None]
            errors: list = [None, None]

            def _infer(idx, landmarker, frame):
                try:
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    mp_img = MPImage(image_format=ImageFormat.SRGB,
                                     data=np.ascontiguousarray(rgb))
                    results[idx] = landmarker.detect_for_video(mp_img, frame_ts_ms)
                except Exception as exc:  # noqa: BLE001
                    errors[idx] = exc

            t0_inf = threading.Thread(target=_infer, args=(0, lm0, frames[0]))
            t1_inf = threading.Thread(target=_infer, args=(1, lm1, frames[1]))
            t0_inf.start(); t1_inf.start()
            t0_inf.join();  t1_inf.join()

            # --- Draw 2-D overlays ---
            lms_per_cam = []
            for i, (res, frame) in enumerate(zip(results, frames)):
                h, w = frame.shape[:2]
                if res and res.pose_landmarks:
                    lms = res.pose_landmarks[0]
                    lms_per_cam.append(lms)
                    _draw_2d_pose(frame, lms, h, w)
                    cv2.putText(frame, f"Cam {cam_ids[i]}", (10, 24),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (180, 220, 255), 2)
                else:
                    lms_per_cam.append(None)
                    cv2.putText(frame, f"Cam {cam_ids[i]} — no pose", (10, 24),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (80, 80, 240), 2)

            # --- 3-D reconstruction (cached P0/P1) ---
            pts3d = None
            if calib_ok and all(lms is not None for lms in lms_per_cam):
                pts3d = _triangulate_landmarks(
                    lms_per_cam[0], lms_per_cam[1],
                    W, H, K0, D0, P0_mat, K1, D1, P1_mat,
                )

            # --- Render 3-D canvas (pure OpenCV, no matplotlib) ---
            canvas_3d = _render_3d(pts3d, (view3d_w, view3d_h), azim, elev)

            # --- Compose display: [cam0 | cam1 | 3D] ---
            row_h = max(frames[0].shape[0], frames[1].shape[0], view3d_h)
            stripe0  = cv2.resize(frames[0],  (W, row_h))
            stripe1  = cv2.resize(frames[1],  (W, row_h))
            stripe3d = cv2.resize(canvas_3d, (view3d_w, row_h))
            composite = np.hstack([stripe0, stripe1, stripe3d])

            cv2.imshow("MediaPipe Pose 3D", composite)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            elif key == ord("s"):
                fn = f"mediapipe3d_snap_{snap_idx:04d}.png"
                cv2.imwrite(fn, composite)
                print(f"Snapshot saved: {fn}")
                snap_idx += 1
            elif key == ord("a"):
                azim = (azim - 10) % 360
            elif key == ord("d"):
                azim = (azim + 10) % 360
            elif key == ord("w"):
                elev = min(elev + 10, 90)
            elif key == ord("z"):
                elev = max(elev - 10, -90)

    for cap in caps:
        cap.release()
    cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
