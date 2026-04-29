"""ZMQ hot-path publisher for pose and orientation messages."""
from __future__ import annotations

import time
from typing import List, Optional

import msgpack
import zmq

from .calibration import CalibrationData, calibration_hash
from .orientation import OrientationResult
from .triangulate import Keypoint3D

_SRC = "pose-tracker"
_VERSION = 1


def _ts() -> int:
    return int(time.time() * 1_000_000)


def _envelope(src: str = _SRC) -> dict:
    return {"v": _VERSION, "ts": _ts(), "src": src}


class PosePublisher:
    """
    Publishes pose/skeleton and pose/orientation to the ZMQ XPUB/XSUB proxy.

    Connects as PUB to the telemetry XSUB endpoint (proxy ingress).
    """

    def __init__(self, endpoint: str = "tcp://127.0.0.1:5550"):
        self._ctx = zmq.Context.instance()
        self._sock = self._ctx.socket(zmq.PUB)
        self._sock.connect(endpoint)
        # Allow subscriptions to propagate
        time.sleep(0.05)

    def publish_skeleton(
        self,
        keypoints: List[Keypoint3D],
        calib: CalibrationData,
        frame_id: int,
        backend: str,
        cam_ts: Optional[int] = None,
    ) -> None:
        msg = _envelope()
        msg["backend"] = backend
        msg["calib_hash"] = calibration_hash(calib)
        msg["frame_id"] = frame_id
        msg["cam_ts"] = cam_ts or _ts()
        msg["kps"] = [
            [kp.id, kp.x, kp.y, kp.z, kp.conf]
            for kp in keypoints
        ]
        self._sock.send_multipart([b"pose", msgpack.packb(msg)])

    def publish_orientation(
        self,
        ori: OrientationResult,
        frame_id: int,
    ) -> None:
        msg = _envelope()
        msg["qw"] = ori.qw
        msg["qx"] = ori.qx
        msg["qy"] = ori.qy
        msg["qz"] = ori.qz
        msg["lean"] = ori.lean
        msg["twist"] = ori.twist
        msg["conf"] = ori.conf
        msg["frame_id"] = frame_id
        self._sock.send_multipart([b"orientation", msgpack.packb(msg)])

    def close(self) -> None:
        self._sock.close(linger=0)
