"""MCU serial protocol: COBS-framed MessagePack messages."""
from __future__ import annotations

import time
from typing import Any, Dict, Optional

import msgpack

from .cobs import encode as cobs_encode, decode as cobs_decode, FrameError

_SRC_BRIDGE = "mcu-bridge"
_VERSION = 1


class ParseError(ValueError):
    """Raised when a frame cannot be decoded as a valid MCU message."""


def _ts() -> int:
    return int(time.time() * 1_000_000)


def build_frame(msg: Dict[str, Any]) -> bytes:
    """Serialize msg with MessagePack and wrap in COBS frame."""
    return cobs_encode(msgpack.packb(msg, use_bin_type=True))


def parse_frame(frame: bytes) -> Dict[str, Any]:
    """COBS-decode and MessagePack-unpack a frame. Raises ParseError on failure."""
    try:
        payload = cobs_decode(frame)
        msg = msgpack.unpackb(payload, raw=False)
        if not isinstance(msg, dict):
            raise ParseError("Decoded message is not a dict")
        return msg
    except (FrameError, msgpack.UnpackException, Exception) as e:
        raise ParseError(f"Frame parse failed: {e}") from e


# ── Host → MCU builders ──────────────────────────────────────────────────────

def _base(kind: str) -> Dict[str, Any]:
    return {"v": _VERSION, "ts": _ts(), "src": _SRC_BRIDGE, "kind": kind}


def build_hello() -> bytes:
    return build_frame(_base("hello"))


def build_ping(seq: int = 0) -> bytes:
    msg = _base("ping")
    msg["seq"] = seq
    return build_frame(msg)


def build_cmd(
    mode: str,
    target_x: float = 0.0,
    target_y: float = 0.0,
    pitch: float = 0.0,
    roll: float = 0.0,
    speed: float = 0.5,
    seq: int = 0,
) -> bytes:
    msg = _base("cmd")
    msg.update(mode=mode, target_x=target_x, target_y=target_y,
               pitch=pitch, roll=roll, speed=speed, seq=seq)
    return build_frame(msg)


def build_estop(reason: str = "software") -> bytes:
    msg = _base("estop")
    msg["reason"] = reason
    return build_frame(msg)


def build_tare() -> bytes:
    return build_frame(_base("tare"))


def build_set_limits(
    max_x: float, max_y: float,
    max_pitch: float, max_roll: float,
) -> bytes:
    msg = _base("set_limits")
    msg.update(max_x=max_x, max_y=max_y,
               max_pitch=max_pitch, max_roll=max_roll)
    return build_frame(msg)
