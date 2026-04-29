"""pose-tracker headless service entry point."""
from __future__ import annotations

import argparse
import logging
import signal
import sys
import time
from typing import Optional

from .backends.base import PoseBackend
from .calibration import CalibrationData, load_calibration
from .capture import RealCameraSource, grab_sync
from .orientation import compute_orientation
from .publisher import PosePublisher
from .triangulate import triangulate_keypoints

log = logging.getLogger("pose-tracker")


def _build_backend(name: str, model: Optional[str]) -> PoseBackend:
    if name == "yolo":
        from .backends.yolo_backend import YoloBackend
        return YoloBackend(model or "yolov8n-pose.pt")
    if name == "mediapipe":
        from .backends.mediapipe_backend import MediaPipeBackend
        return MediaPipeBackend()
    if name == "aruco":
        from .backends.aruco_backend import ArucoBackend
        return ArucoBackend()
    raise ValueError(f"Unknown backend: {name!r}. Choose yolo/mediapipe/aruco")


def run(
    calib_path: str,
    camera_ids: list,
    backend_name: str = "yolo",
    model_path: Optional[str] = None,
    zmq_endpoint: str = "tcp://127.0.0.1:5550",
    width: int = 640,
    height: int = 480,
) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )

    calib: CalibrationData = load_calibration(calib_path)
    log.info("Calibration loaded from %s", calib_path)

    intrinsic0 = {"camera_matrix": calib.cam0_K, "dist_coeffs": calib.cam0_D}
    intrinsic1 = {"camera_matrix": calib.cam1_K, "dist_coeffs": calib.cam1_D}

    source = RealCameraSource(camera_ids)
    caps = source.open(camera_ids, width, height)
    log.info("Cameras %s opened at %dx%d", camera_ids, width, height)

    backend = _build_backend(backend_name, model_path)
    backend.warmup()
    log.info("Backend %r ready", backend.name)

    publisher = PosePublisher(zmq_endpoint)
    log.info("Publisher connected to %s", zmq_endpoint)

    frame_id = 0
    running = True

    def _stop(sig, frame):
        nonlocal running
        log.info("Shutting down (signal %d)", sig)
        running = False

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    log.info("Pose tracker running (backend=%s)", backend_name)
    try:
        while running:
            frames = grab_sync(caps)
            if frames is None:
                log.warning("Frame grab failed, retrying")
                time.sleep(0.01)
                continue

            cam_ts = int(time.time() * 1_000_000)

            kps0 = backend.detect(frames[0])
            kps1 = backend.detect(frames[1])

            kps3d = triangulate_keypoints(
                kps0, kps1,
                intrinsic0, intrinsic1,
                calib.R, calib.T,
            )

            if kps3d:
                publisher.publish_skeleton(
                    kps3d, calib, frame_id,
                    backend=backend.name,
                    cam_ts=cam_ts,
                )
                ori = compute_orientation(kps3d)
                publisher.publish_orientation(ori, frame_id)

            frame_id += 1
    finally:
        publisher.close()
        for cap in caps:
            cap.release()
        log.info("Pose tracker stopped after %d frames", frame_id)


def main() -> None:
    parser = argparse.ArgumentParser(description="Stabilo pose tracker service")
    parser.add_argument("--calib", required=True, help="Path to calibration.json")
    parser.add_argument("--cameras", nargs=2, type=int, default=[0, 1],
                        metavar=("CAM0", "CAM1"))
    parser.add_argument("--backend", default="yolo",
                        choices=["yolo", "mediapipe", "aruco"])
    parser.add_argument("--model", default=None, help="Model path (YOLO only)")
    parser.add_argument("--zmq", default="tcp://127.0.0.1:5550",
                        help="ZMQ XSUB endpoint to publish to")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    args = parser.parse_args()

    run(
        calib_path=args.calib,
        camera_ids=args.cameras,
        backend_name=args.backend,
        model_path=args.model,
        zmq_endpoint=args.zmq,
        width=args.width,
        height=args.height,
    )


if __name__ == "__main__":
    main()
