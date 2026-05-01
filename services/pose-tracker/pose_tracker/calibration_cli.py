"""
pose-calibrate CLI — two-step stereo calibration pipeline.

Usage:
    pose-calibrate intrinsic --camera 0 --output cam0.json
    pose-calibrate intrinsic --camera 1 --output cam1.json
    pose-calibrate stereo --cam0 cam0.json --cam1 cam1.json --output calibration.json
    pose-calibrate generate-board --output board.png
"""
from __future__ import annotations

import argparse
import logging
import sys
from typing import Optional, Tuple

import cv2
import numpy as np

from .calibration import CalibrationData, save_calibration

log = logging.getLogger("pose-calibrate")

# ChArUco board parameters — must match across all calibration steps
_SQUARES_X = 7
_SQUARES_Y = 5
_SQUARE_LEN = 40.0   # mm
_MARKER_LEN = 30.0   # mm
_ARUCO_DICT_ID = cv2.aruco.DICT_6X6_250
_REPROJECTION_WARN = 1.5  # px — warn if RMS exceeds this


def _make_board():
    aruco_dict = cv2.aruco.getPredefinedDictionary(_ARUCO_DICT_ID)
    return cv2.aruco.CharucoBoard(
        (_SQUARES_X, _SQUARES_Y), _SQUARE_LEN, _MARKER_LEN, aruco_dict
    ), aruco_dict


def _detect_charuco(gray: np.ndarray, board, aruco_dict):
    """Detect ChArUco corners — compatible with OpenCV 4.7+ new API."""
    params = cv2.aruco.DetectorParameters()
    try:
        detector = cv2.aruco.CharucoDetector(board)
        charuco_corners, charuco_ids, _, _ = detector.detectBoard(gray)
    except AttributeError:
        # Fallback for OpenCV < 4.7
        corners, ids, _ = cv2.aruco.detectMarkers(gray, aruco_dict, parameters=params)
        if ids is None or len(ids) == 0:
            return None, None
        _, charuco_corners, charuco_ids = cv2.aruco.interpolateCornersCharuco(
            corners, ids, gray, board
        )
    if charuco_corners is None or len(charuco_corners) < 6:
        return None, None
    return charuco_corners, charuco_ids


# ── Intrinsic calibration ────────────────────────────────────────────────────

def calibrate_intrinsic(camera_id: int, output: str,
                        width: int = 640, height: int = 480,
                        auto_delay: float = 0) -> dict:
    """
    Interactive intrinsic calibration for a single camera.
    Press SPACE to capture a frame, Q to finish and calibrate.
    Returns {'camera_matrix': K, 'dist_coeffs': D, 'reprojection_error': rms}.
    """
    import platform
    board, aruco_dict = _make_board()

    if platform.system() == "Windows":
        cap = cv2.VideoCapture(camera_id, cv2.CAP_DSHOW)
    else:
        cap = cv2.VideoCapture(camera_id)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    all_corners, all_ids = [], []
    print(f"Camera {camera_id}: press SPACE to capture, Q to finish")

    import time
    last_auto = 0.0

    while True:
        ok, frame = cap.read()
        if not ok:
            continue
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        corners, ids = _detect_charuco(gray, board, aruco_dict)

        display = frame.copy()
        if corners is not None:
            cv2.aruco.drawDetectedCornersCharuco(display, corners, ids)
        cv2.putText(display, f"Frames: {len(all_corners)}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.imshow(f"Intrinsic cam{camera_id}", display)

        now = time.time()
        key = cv2.waitKey(1) & 0xFF
        capture = (key == ord(' ')) or (auto_delay > 0 and now - last_auto >= auto_delay)

        if capture and corners is not None:
            all_corners.append(corners)
            all_ids.append(ids)
            last_auto = now
            print(f"  Captured frame {len(all_corners)}")
        if key == ord('q') or key == 27:
            break

    cap.release()
    cv2.destroyAllWindows()

    if len(all_corners) < 10:
        raise RuntimeError(f"Need at least 10 frames, got {len(all_corners)}")

    rms, K, D, _, _ = cv2.calibrateCamera(
        [board.getChessboardCorners()[[ids.ravel()]] for corners, ids in zip(all_corners, all_ids)],
        all_corners,
        (width, height), None, None,
    )
    # Use aruco calibration for better accuracy with ChArUco
    rms, K, D, _, _ = cv2.aruco.calibrateCameraCharuco(
        all_corners, all_ids, board, (width, height), None, None
    )
    log.info("Intrinsic cam%d RMS=%.4f px", camera_id, rms)
    if rms > _REPROJECTION_WARN:
        log.warning("RMS %.4f > %.1f px — recalibrate", rms, _REPROJECTION_WARN)

    result = {
        "camera_matrix": K,
        "dist_coeffs": D.ravel(),
        "reprojection_error": rms,
        "image_width": width,
        "image_height": height,
    }
    import json
    import numpy
    def _cvt(obj):
        if isinstance(obj, numpy.ndarray):
            return obj.tolist()
        return obj
    with open(output, "w") as fh:
        json.dump({k: _cvt(v) for k, v in result.items()}, fh, indent=2)
    print(f"Saved intrinsic to {output} (RMS={rms:.4f} px)")
    return result


# ── Stereo / extrinsic calibration ──────────────────────────────────────────

def calibrate_stereo(cam0_json: str, cam1_json: str, output: str,
                     camera_ids: Tuple[int, int] = (0, 1),
                     width: int = 640, height: int = 480,
                     auto_delay: float = 0) -> CalibrationData:
    """
    Interactive stereo calibration. Captures synchronised frames from both cameras.
    Press SPACE to capture, Q to finish.
    Saves CalibrationData JSON to output.
    """
    import json, platform, time

    def _load(path):
        with open(path) as fh:
            d = json.load(fh)
        return np.array(d["camera_matrix"]), np.array(d["dist_coeffs"])

    K0, D0 = _load(cam0_json)
    K1, D1 = _load(cam1_json)

    board, aruco_dict = _make_board()

    def _open(cam_id):
        if platform.system() == "Windows":
            cap = cv2.VideoCapture(cam_id, cv2.CAP_DSHOW)
        else:
            cap = cv2.VideoCapture(cam_id)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap

    caps = [_open(camera_ids[0]), _open(camera_ids[1])]
    pts_obj, pts_cam0, pts_cam1 = [], [], []
    print("Stereo: press SPACE to capture, Q to finish")
    last_auto = 0.0

    while True:
        for cap in caps:
            cap.grab()
        frames = [cap.retrieve()[1] for cap in caps]

        grays = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames]
        corners0, ids0 = _detect_charuco(grays[0], board, aruco_dict)
        corners1, ids1 = _detect_charuco(grays[1], board, aruco_dict)

        both_ok = corners0 is not None and corners1 is not None

        display = np.hstack([frames[0].copy(), frames[1].copy()])
        if corners0 is not None:
            cv2.aruco.drawDetectedCornersCharuco(display[:, :width], corners0, ids0)
        if corners1 is not None:
            cv2.aruco.drawDetectedCornersCharuco(display[:, width:], corners1, ids1)
        cv2.putText(display, f"Frames: {len(pts_obj)}  {'OK' if both_ok else '--'}",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0) if both_ok else (0, 0, 200), 2)
        cv2.imshow("Stereo calibration", display)

        now = time.time()
        key = cv2.waitKey(1) & 0xFF
        capture = (key == ord(' ')) or (auto_delay > 0 and now - last_auto >= auto_delay)

        if capture and both_ok:
            # Match corners by ChArUco ID
            ids0_set = {int(i): idx for idx, i in enumerate(ids0.ravel())}
            ids1_set = {int(i): idx for idx, i in enumerate(ids1.ravel())}
            common = sorted(set(ids0_set) & set(ids1_set))
            if len(common) >= 6:
                obj = board.getChessboardCorners()[common]
                c0  = corners0[[ids0_set[i] for i in common]]
                c1  = corners1[[ids1_set[i] for i in common]]
                pts_obj.append(obj.astype(np.float32))
                pts_cam0.append(c0.astype(np.float32))
                pts_cam1.append(c1.astype(np.float32))
                last_auto = now
                print(f"  Captured frame {len(pts_obj)} ({len(common)} common corners)")
        if key == ord('q') or key == 27:
            break

    for cap in caps:
        cap.release()
    cv2.destroyAllWindows()

    if len(pts_obj) < 10:
        raise RuntimeError(f"Need at least 10 frames, got {len(pts_obj)}")

    rms, _, _, _, _, R, T, _, _ = cv2.stereoCalibrate(
        pts_obj, pts_cam0, pts_cam1,
        K0, D0, K1, D1,
        (width, height),
        flags=cv2.CALIB_FIX_INTRINSIC,
    )
    log.info("Stereo RMS=%.4f px", rms)
    if rms > _REPROJECTION_WARN:
        log.warning("Stereo RMS %.4f > %.1f px — recalibrate", rms, _REPROJECTION_WARN)

    calib = CalibrationData(
        cam0_K=K0, cam0_D=D0.ravel(),
        cam1_K=K1, cam1_D=D1.ravel(),
        R=R, T=T,
        image_width=width, image_height=height,
    )
    save_calibration(calib, output)
    print(f"Saved stereo calibration to {output} (RMS={rms:.4f} px)")
    return calib


# ── Board generator ──────────────────────────────────────────────────────────

def verify_calibration(calib_json: str) -> None:
    """Print a human-readable summary of a calibration file."""
    import json, math
    with open(calib_json) as fh:
        data = json.load(fh)

    from .calibration import load_calibration, calibration_hash
    calib = load_calibration(calib_json)
    stored_hash  = data.get("hash", "missing")
    computed_hash = calibration_hash(calib)
    hash_ok = stored_hash == computed_hash

    K0 = calib.cam0_K
    K1 = calib.cam1_K
    T  = calib.T.ravel()
    baseline_mm = float(np.linalg.norm(T))

    # Focal length in pixels → rough FoV
    fov0_deg = math.degrees(2 * math.atan(calib.image_width / (2 * K0[0, 0])))
    fov1_deg = math.degrees(2 * math.atan(calib.image_width / (2 * K1[0, 0])))

    print(f"\nCalibration: {calib_json}")
    print(f"  Hash     : {'OK' if hash_ok else 'MISMATCH — file may be corrupted'}")
    print(f"  Image    : {calib.image_width}×{calib.image_height} px")
    print(f"  Cam0 fx  : {K0[0,0]:.1f} px   FoV {fov0_deg:.1f}°   cx={K0[0,2]:.1f}  cy={K0[1,2]:.1f}")
    print(f"  Cam1 fx  : {K1[0,0]:.1f} px   FoV {fov1_deg:.1f}°   cx={K1[0,2]:.1f}  cy={K1[1,2]:.1f}")
    print(f"  Baseline : {baseline_mm:.1f} mm   T={np.round(T,1)}")
    rpe0 = data.get("reprojection_error")
    if rpe0:
        status = "OK" if rpe0 < _REPROJECTION_WARN else f"WARN > {_REPROJECTION_WARN} px"
        print(f"  Stereo RMS: {rpe0:.4f} px  [{status}]")
    print()


def generate_board(output: str, dpi: int = 150) -> None:
    board, _ = _make_board()
    px_per_mm = dpi / 25.4
    w_px = int(_SQUARES_X * _SQUARE_LEN * px_per_mm)
    h_px = int(_SQUARES_Y * _SQUARE_LEN * px_per_mm)
    img = board.generateImage((w_px, h_px), marginSize=20)
    cv2.imwrite(output, img)
    print(f"ChArUco board saved to {output} ({w_px}×{h_px} px @ {dpi} dpi)")
    print(f"  Board: {_SQUARES_X}×{_SQUARES_Y} squares, {_SQUARE_LEN}mm square, {_MARKER_LEN}mm marker")


# ── CLI ──────────────────────────────────────────────────────────────────────

def main() -> None:
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(name)s %(levelname)s %(message)s")

    parser = argparse.ArgumentParser(description="Stabilo camera calibration pipeline")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_int = sub.add_parser("intrinsic", help="Calibrate a single camera (intrinsic)")
    p_int.add_argument("--camera", type=int, required=True)
    p_int.add_argument("--output", required=True)
    p_int.add_argument("--width", type=int, default=640)
    p_int.add_argument("--height", type=int, default=480)
    p_int.add_argument("--auto-delay", type=float, default=0,
                       help="Auto-capture interval in seconds (0 = manual SPACE)")

    p_ste = sub.add_parser("stereo", help="Stereo extrinsic calibration")
    p_ste.add_argument("--cam0", required=True, help="cam0 intrinsic JSON")
    p_ste.add_argument("--cam1", required=True, help="cam1 intrinsic JSON")
    p_ste.add_argument("--cameras", nargs=2, type=int, default=[0, 1],
                       metavar=("CAM0", "CAM1"))
    p_ste.add_argument("--output", required=True)
    p_ste.add_argument("--width", type=int, default=640)
    p_ste.add_argument("--height", type=int, default=480)
    p_ste.add_argument("--auto-delay", type=float, default=0)

    p_ver = sub.add_parser("verify", help="Print summary of a calibration file")
    p_ver.add_argument("--calib", required=True, help="Path to calibration.json")

    p_brd = sub.add_parser("generate-board", help="Generate ChArUco board image")
    p_brd.add_argument("--output", default="charuco_board.png")
    p_brd.add_argument("--dpi", type=int, default=150)

    args = parser.parse_args()

    if args.cmd == "intrinsic":
        calibrate_intrinsic(args.camera, args.output,
                            args.width, args.height, args.auto_delay)
    elif args.cmd == "stereo":
        calibrate_stereo(args.cam0, args.cam1, args.output,
                         tuple(args.cameras), args.width, args.height, args.auto_delay)
    elif args.cmd == "verify":
        verify_calibration(args.calib)
    elif args.cmd == "generate-board":
        generate_board(args.output, args.dpi)


if __name__ == "__main__":
    main()
