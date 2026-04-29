"""ZMQ hot-path publisher for platform/cog and platform/state."""
from __future__ import annotations

import time

import msgpack
import zmq

_SRC = "mcu-bridge"
_VERSION = 1


def _ts() -> int:
    return int(time.time() * 1_000_000)


class McuPublisher:
    """Publishes cog and state messages to the ZMQ XPUB/XSUB proxy."""

    def __init__(self, endpoint: str = "tcp://127.0.0.1:5550") -> None:
        self._ctx = zmq.Context.instance()
        self._sock = self._ctx.socket(zmq.PUB)
        self._sock.connect(endpoint)
        time.sleep(0.05)

    def publish_cog(self, cog_x_m: float, cog_y_m: float, weight_kg: float,
                    sensors: tuple, tared: bool) -> None:
        msg = {
            "v": _VERSION, "ts": _ts(), "src": _SRC,
            "x": cog_x_m, "y": cog_y_m, "z": 0.0,
            "weight_kg": weight_kg,
            "sensors": list(sensors),
            "tared": tared,
        }
        self._sock.send_multipart([b"cog", msgpack.packb(msg)])

    def publish_state(self, status: str, fps: float,
                      errors: list, metrics: dict) -> None:
        msg = {
            "v": _VERSION, "ts": _ts(), "src": _SRC,
            "status": status, "fps": fps,
            "errors": errors, "metrics": metrics,
        }
        self._sock.send_multipart([b"state", msgpack.packb(msg)])

    def close(self) -> None:
        self._sock.close(linger=0)
