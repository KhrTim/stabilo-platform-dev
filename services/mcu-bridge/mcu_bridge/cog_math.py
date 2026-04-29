"""Load-cell → CoG computation (ported from legacy LibraAppCsharp)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass
class CogResult:
    x: float           # meters, +right
    y: float           # meters, +front
    z: float           # reserved (0 for flat platform)
    weight_kg: float
    sensors: Tuple[float, float, float, float]  # (tl, tr, bl, br) after tare
    tared: bool


def tare(tl: float, tr: float, bl: float, br: float) -> Tuple[float, float, float, float]:
    """Capture current sensor readings as zero-weight offsets."""
    return (tl, tr, bl, br)


def compute_cog(
    tl: float,
    tr: float,
    bl: float,
    br: float,
    half_width: float = 200.0,   # mm
    half_length: float = 200.0,  # mm
    offsets: Optional[Tuple[float, float, float, float]] = None,
) -> CogResult:
    """
    Compute Center of Gravity from 4 corner load-cell readings (kg).

    Sensor layout (top-view):
        TL ─────── TR
        │     +Y    │
        │   +X →   │
        BL ─────── BR

    X positive = right, Y positive = front (top of platform).
    Returns CoG in mm (same units as half_width/half_length).
    """
    is_tared = offsets is not None
    if offsets is not None:
        tl = max(0.0, tl - offsets[0])
        tr = max(0.0, tr - offsets[1])
        bl = max(0.0, bl - offsets[2])
        br = max(0.0, br - offsets[3])

    total = tl + tr + bl + br
    if total <= 0.0:
        return CogResult(x=0.0, y=0.0, z=0.0, weight_kg=0.0,
                         sensors=(tl, tr, bl, br), tared=is_tared)

    # CoG X: right sensors (tr+br) pull +x, left sensors (tl+bl) pull -x
    cog_x = ((tr + br) - (tl + bl)) / total * half_width

    # CoG Y: front/top sensors (tl+tr) pull +y, back/bottom sensors (bl+br) pull -y
    cog_y = ((tl + tr) - (bl + br)) / total * half_length

    return CogResult(
        x=cog_x,   # mm — caller converts to meters before publishing
        y=cog_y,
        z=0.0,
        weight_kg=total,
        sensors=(tl, tr, bl, br),
        tared=is_tared,
    )
