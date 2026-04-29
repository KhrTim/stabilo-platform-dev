#!/usr/bin/env python3
"""
Live single-camera MediaPipe pose detection (Tasks API).

MediaPipe 0.10+ wheels no longer expose `mediapipe.solutions`; this script uses
`PoseLandmarker` from `mediapipe.tasks.python.vision`.

Usage:
    live-mediapipe-pose --camera 0
    live-mediapipe-pose --camera 0 --width 640 --height 480
    live-mediapipe-pose --model C:\\path\\to\\pose_landmarker_lite.task
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import urllib.request

import cv2
import numpy as np

# Official lite model (downloaded once into --model-cache if --model omitted)
DEFAULT_POSE_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_lite/float16/latest/pose_landmarker_lite.task"
)


def _open_camera(camera_id: int, width: int, height: int) -> cv2.VideoCapture:
    if sys.platform == "win32":
        cap = cv2.VideoCapture(camera_id, cv2.CAP_DSHOW)
    else:
        cap = cv2.VideoCapture(camera_id)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap


def _ensure_model_file(model_path: pathlib.Path, url: str) -> None:
    if model_path.exists() and model_path.stat().st_size > 0:
        return
    model_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading pose model (first run)…\n  {url}\n  -> {model_path}")
    try:
        urllib.request.urlretrieve(url, model_path)  # noqa: S310 — fixed Google URL
    except OSError as exc:
        print(
            f"[ERROR] Could not download model: {exc}\n"
            "        Download manually and pass --model PATH"
        )
        raise


def _draw_pose(
    frame_bgr: np.ndarray,
    landmarks: list,
    connections: list,
) -> None:
    h, w = frame_bgr.shape[:2]
    pts: list[tuple[int, int]] = []
    for lm in landmarks:
        if lm.x is None or lm.y is None:
            pts.append((0, 0))
            continue
        x = int(max(0, min(w - 1, lm.x * w)))
        y = int(max(0, min(h - 1, lm.y * h)))
        pts.append((x, y))
    for conn in connections:
        cv2.line(frame_bgr, pts[conn.start], pts[conn.end], (0, 220, 0), 2)
    for p in pts:
        cv2.circle(frame_bgr, p, 3, (0, 165, 255), -1)


def main() -> int:
    root = pathlib.Path(__file__).resolve().parent.parent
    default_cache = root / ".cache" / "mediapipe" / "pose_landmarker_lite.task"

    parser = argparse.ArgumentParser(
        description="Live MediaPipe pose detection (single camera, Tasks API)"
    )
    parser.add_argument("--camera", type=int, default=0, help="Camera device ID")
    parser.add_argument("--width", type=int, default=640, help="Frame width")
    parser.add_argument("--height", type=int, default=480, help="Frame height")
    parser.add_argument(
        "--model",
        type=pathlib.Path,
        default=None,
        help="Path to pose_landmarker *.task file (default: download lite model)",
    )
    parser.add_argument(
        "--model-cache",
        type=pathlib.Path,
        default=default_cache,
        help="Where to store auto-downloaded model",
    )
    parser.add_argument(
        "--min-detection-confidence",
        type=float,
        default=0.5,
        help="min_pose_detection_confidence (0..1)",
    )
    parser.add_argument(
        "--min-presence-confidence",
        type=float,
        default=0.5,
        help="min_pose_presence_confidence (0..1)",
    )
    parser.add_argument(
        "--min-tracking-confidence",
        type=float,
        default=0.5,
        help="min_tracking_confidence (0..1)",
    )
    args = parser.parse_args()

    try:
        import mediapipe  # noqa: F401 — verify package
        from mediapipe.tasks.python import BaseOptions
        from mediapipe.tasks.python.vision import (
            PoseLandmarker,
            PoseLandmarkerOptions,
            PoseLandmarksConnections,
            RunningMode,
        )
        # `vision.core` package __init__ is empty — Image lives in `core.image`
        from mediapipe.tasks.python.vision.core.image import Image as MPImage
        from mediapipe.tasks.python.vision.core.image import ImageFormat
    except ImportError as exc:
        print(
            f"[ERROR] MediaPipe import failed ({exc!r}).\n"
            f"        Python: {sys.executable}\n"
            "        Install into this interpreter, e.g.:\n"
            f"        \"{sys.executable}\" -m pip install mediapipe"
        )
        return 1

    model_path = args.model if args.model is not None else args.model_cache
    if args.model is None:
        _ensure_model_file(model_path, DEFAULT_POSE_MODEL_URL)

    if not model_path.exists():
        print(f"[ERROR] Model file not found: {model_path}")
        return 1

    cap = _open_camera(args.camera, args.width, args.height)
    if not cap.isOpened():
        print(f"[ERROR] Could not open camera {args.camera}")
        return 1

    options = PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(model_path)),
        running_mode=RunningMode.VIDEO,
        min_pose_detection_confidence=args.min_detection_confidence,
        min_pose_presence_confidence=args.min_presence_confidence,
        min_tracking_confidence=args.min_tracking_confidence,
    )

    print("=" * 60)
    print("Live MediaPipe Pose (Tasks API)")
    print("=" * 60)
    print(f"Camera: {args.camera}")
    print(f"Resolution: {args.width}x{args.height}")
    print(f"Model: {model_path}")
    print("Press 'q' to quit")
    print("=" * 60)

    connections = PoseLandmarksConnections.POSE_LANDMARKS
    frame_ts_ms = 0

    with PoseLandmarker.create_from_options(options) as landmarker:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("[WARN] Failed to read frame")
                break

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = MPImage(image_format=ImageFormat.SRGB, data=rgb)
            frame_ts_ms += 33
            result = landmarker.detect_for_video(mp_image, frame_ts_ms)

            if result.pose_landmarks:
                for pose_lms in result.pose_landmarks:
                    _draw_pose(frame, pose_lms, connections)

            cv2.imshow("MediaPipe Pose", frame)
            if (cv2.waitKey(1) & 0xFF) == ord("q"):
                break

    cap.release()
    cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
