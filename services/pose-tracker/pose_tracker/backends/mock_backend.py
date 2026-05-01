"""Synthetic pose backend — returns a swaying COCO-17 skeleton, no camera needed."""
from __future__ import annotations
import math
import time
from typing import List
import numpy as np
from .base import PoseBackend
from ..triangulate import Keypoint2D

# Camera geometry constants (must match mock_calib.json)
_F   = 600.0   # focal length px
_CX  = 320.0
_CY  = 240.0
_D   = 3000.0  # person depth in mm
_H   = 1100.0  # camera mounting height in mm

# COCO-17 rest pose: (x_lateral_mm, y_fwd_mm, z_height_mm)
_REST_MM = [
    (    0,  50, 1700),  # 0 nose
    (  -40,  50, 1720),  # 1 l_eye
    (   40,  50, 1720),  # 2 r_eye
    (  -80,  40, 1710),  # 3 l_ear
    (   80,  40, 1710),  # 4 r_ear
    ( -180,  20, 1450),  # 5 l_shoulder
    (  180,  20, 1450),  # 6 r_shoulder
    ( -220,   0, 1180),  # 7 l_elbow
    (  220,   0, 1180),  # 8 r_elbow
    ( -200,   0,  920),  # 9 l_wrist
    (  200,   0,  920),  # 10 r_wrist
    ( -100,   0,  950),  # 11 l_hip
    (  100,   0,  950),  # 12 r_hip
    ( -110,   0,  520),  # 13 l_knee
    (  110,   0,  520),  # 14 r_knee
    ( -110,   0,   50),  # 15 l_ankle
    (  110,   0,   50),  # 16 r_ankle
]


def _project(x_mm: float, z_mm: float, depth_mm: float, baseline_offset_mm: float = 0.0) -> tuple:
    """Project one 3D point (mm) to pixel coords for one camera."""
    # Camera X = world X − baseline offset
    cx = x_mm - baseline_offset_mm
    # Camera Y = camera_height − point_height (Y down)
    cy = _H - z_mm
    u = _F * cx / depth_mm + _CX
    v = _F * cy / depth_mm + _CY
    return u, v


class MockBackend(PoseBackend):
    """
    Returns a synthetic swaying skeleton in pixel coordinates.
    Sway: slow Lissajous on x, gentle lean on z.
    """

    @property
    def name(self) -> str:
        return "mock"

    def warmup(self) -> None:
        self._t0 = time.time()

    def detect(self, frame: np.ndarray) -> List[Keypoint2D]:
        t = time.time() - getattr(self, "_t0", time.time())

        sway_x_mm  = 30.0 * math.sin(2 * math.pi * 0.0016 * t)
        sway_z_mm  =  5.0 * math.sin(2 * math.pi * 0.0020 * t + 0.3)

        # Determine which camera based on frame shape hint (we can't tell — return cam0 always;
        # MockBackend is called twice, but both calls look identical so caller distinguishes
        # by call order: first = cam0, second = cam1.  We encode that via a toggle.
        self._call_count = getattr(self, "_call_count", 0) + 1
        baseline = 0.0 if self._call_count % 2 == 1 else 60.0  # cam0 / cam1

        kps: List[Keypoint2D] = []
        for i, (rx, ry, rz) in enumerate(_REST_MM):
            wx = rx + sway_x_mm
            wz = rz + sway_z_mm
            depth = _D + ry
            u, v = _project(wx, wz, depth, baseline_offset_mm=baseline)
            kps.append(Keypoint2D(id=i, x=u, y=v, conf=0.95))
        return kps
