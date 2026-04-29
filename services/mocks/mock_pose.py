#!/usr/bin/env python3
"""
Mock pose + orientation publisher. Publishes synthetic 17-keypoint YOLO skeleton at 30 Hz.
Patient stands at origin, gently swaying — joints trace small sinusoids.

Usage:
    python mock_pose.py [--host 127.0.0.1] [--port 5550]
"""
from __future__ import annotations
import argparse
import math
import time
import zmq
import msgpack
from stabilo_bus.messages import PoseMsg, OrientationMsg

RATE_HZ = 30

# COCO 17 keypoint ids (name for reference)
# 0 nose, 1 l_eye, 2 r_eye, 3 l_ear, 4 r_ear,
# 5 l_shoulder, 6 r_shoulder, 7 l_elbow, 8 r_elbow,
# 9 l_wrist, 10 r_wrist, 11 l_hip, 12 r_hip,
# 13 l_knee, 14 r_knee, 15 l_ankle, 16 r_ankle

# Rest pose: (x, y, z) relative to platform center, in meters
_REST: list[tuple[float, float, float]] = [
    (0.00,  0.05, 1.70),  # 0 nose
    (-0.04, 0.05, 1.72),  # 1 l_eye
    ( 0.04, 0.05, 1.72),  # 2 r_eye
    (-0.08, 0.04, 1.71),  # 3 l_ear
    ( 0.08, 0.04, 1.71),  # 4 r_ear
    (-0.18, 0.02, 1.45),  # 5 l_shoulder
    ( 0.18, 0.02, 1.45),  # 6 r_shoulder
    (-0.22, 0.00, 1.18),  # 7 l_elbow
    ( 0.22, 0.00, 1.18),  # 8 r_elbow
    (-0.20, 0.00, 0.92),  # 9 l_wrist
    ( 0.20, 0.00, 0.92),  # 10 r_wrist
    (-0.10, 0.00, 0.95),  # 11 l_hip
    ( 0.10, 0.00, 0.95),  # 12 r_hip
    (-0.11, 0.00, 0.52),  # 13 l_knee
    ( 0.11, 0.00, 0.52),  # 14 r_knee
    (-0.11, 0.00, 0.05),  # 15 l_ankle
    ( 0.11, 0.00, 0.05),  # 16 r_ankle
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5550)
    args = ap.parse_args()

    ctx = zmq.Context()
    sock = ctx.socket(zmq.PUB)
    endpoint = f"tcp://{args.host}:{args.port}"
    sock.connect(endpoint)
    print(f"mock-pose → {endpoint}  ({RATE_HZ} Hz)")

    interval = 1.0 / RATE_HZ
    t0 = time.time()
    frame_id = 0

    try:
        while True:
            t = time.time() - t0
            sway_x = 0.02 * math.sin(2 * math.pi * 0.03 * t)
            sway_z = 0.005 * math.sin(2 * math.pi * 0.06 * t)

            kps = [
                [i, rx + sway_x, ry, rz + sway_z, 0.95]
                for i, (rx, ry, rz) in enumerate(_REST)
            ]

            cam_ts = [int((time.time()) * 1e6)] * 2
            pose_msg = PoseMsg.build(
                src="mock-pose",
                backend="yolo",
                calib_hash="deadbeef",
                kps=kps,
                frame_id=frame_id,
                cam_ts=cam_ts,
            )
            payload = msgpack.packb(pose_msg, use_bin_type=True)
            sock.send_multipart([b"pose", payload])

            # Derive lean from sway
            lean = math.atan2(sway_x, 1.65)
            orient_msg = OrientationMsg.build(
                src="mock-pose",
                qw=1.0, qx=0.0, qy=math.sin(lean / 2), qz=0.0,
                lean=lean,
                twist=0.01 * math.sin(2 * math.pi * 0.02 * t),
                conf=0.95,
                frame_id=frame_id,
            )
            payload2 = msgpack.packb(orient_msg, use_bin_type=True)
            sock.send_multipart([b"orientation", payload2])

            frame_id += 1
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        sock.close(linger=0)
        ctx.term()


if __name__ == "__main__":
    main()
