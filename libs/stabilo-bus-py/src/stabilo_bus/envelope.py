from __future__ import annotations
import time
from typing import Any

CURRENT_MAJOR_VERSION = 1
SUPPORTED_VERSIONS = frozenset({1})

VALID_SRCS = frozenset({
    "main-desktop",
    "doctor-mobile",
    "display-monitor",
    "vr-game",
    "pose-tracker",
    "mcu-bridge",
    "mock-cog",
    "mock-pose",
})


class EnvelopeError(ValueError):
    pass


def make_envelope(src: str) -> dict:
    if src not in VALID_SRCS:
        raise ValueError(f"Unknown service src {src!r}. Must be one of: {sorted(VALID_SRCS)}")
    return {
        "v": CURRENT_MAJOR_VERSION,
        "ts": int(time.time() * 1e6),
        "src": src,
    }


def validate_envelope(msg: dict) -> None:
    missing = [f for f in ("v", "ts", "src") if f not in msg]
    if missing:
        raise EnvelopeError(f"Message missing required envelope fields: {missing}")
    if msg["v"] not in SUPPORTED_VERSIONS:
        raise EnvelopeError(
            f"Unsupported schema version {msg['v']}. Supported: {sorted(SUPPORTED_VERSIONS)}"
        )
    if msg["src"] not in VALID_SRCS:
        raise EnvelopeError(
            f"Unknown src {msg['src']!r}. Must be one of: {sorted(VALID_SRCS)}"
        )
