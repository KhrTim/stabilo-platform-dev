"""Torso orientation from 3D keypoints → quaternion + lean/twist."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np

from .triangulate import Keypoint3D

# COCO-17 ids for the four trunk landmarks
_L_SHOULDER = 5
_R_SHOULDER = 6
_L_HIP      = 11
_R_HIP      = 12


@dataclass
class OrientationResult:
    qw: float
    qx: float
    qy: float
    qz: float
    lean: float   # radians, positive = forward
    twist: float  # radians around vertical
    conf: float   # [0, 1]


def _rotation_to_quaternion(R: np.ndarray) -> tuple:
    """Convert 3×3 rotation matrix to (qw, qx, qy, qz)."""
    trace = R[0, 0] + R[1, 1] + R[2, 2]
    if trace > 0:
        s = 0.5 / math.sqrt(trace + 1.0)
        w = 0.25 / s
        x = (R[2, 1] - R[1, 2]) * s
        y = (R[0, 2] - R[2, 0]) * s
        z = (R[1, 0] - R[0, 1]) * s
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = 2.0 * math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2])
        w = (R[2, 1] - R[1, 2]) / s
        x = 0.25 * s
        y = (R[0, 1] + R[1, 0]) / s
        z = (R[0, 2] + R[2, 0]) / s
    elif R[1, 1] > R[2, 2]:
        s = 2.0 * math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2])
        w = (R[0, 2] - R[2, 0]) / s
        x = (R[0, 1] + R[1, 0]) / s
        y = 0.25 * s
        z = (R[1, 2] + R[2, 1]) / s
    else:
        s = 2.0 * math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1])
        w = (R[1, 0] - R[0, 1]) / s
        x = (R[0, 2] + R[2, 0]) / s
        y = (R[1, 2] + R[2, 1]) / s
        z = 0.25 * s
    return w, x, y, z


def compute_orientation(kps: List[Keypoint3D]) -> OrientationResult:
    """
    Estimate torso orientation from 3D skeleton keypoints.

    Uses shoulders (5,6) and hips (11,12) to define a body-fixed frame:
      - spine vector: mid-shoulder → mid-hip (defines +Y world up when upright)
      - lateral vector: R.shoulder → L.shoulder (defines +X)
      - forward vector: spine × lateral

    Returns identity quaternion with conf=0 when required keypoints are absent.
    """
    _identity = OrientationResult(qw=1.0, qx=0.0, qy=0.0, qz=0.0,
                                  lean=0.0, twist=0.0, conf=0.0)

    kp_by_id: Dict[int, Keypoint3D] = {kp.id: kp for kp in kps}

    ls = kp_by_id.get(_L_SHOULDER)
    rs = kp_by_id.get(_R_SHOULDER)
    lh = kp_by_id.get(_L_HIP)
    rh = kp_by_id.get(_R_HIP)

    have = sum(k is not None for k in [ls, rs, lh, rh])
    if have == 0:
        return _identity

    # Average confidence of available landmarks
    conf = sum(k.conf for k in [ls, rs, lh, rh] if k is not None) / have
    # Downgrade confidence when some landmarks missing
    conf *= (have / 4.0)

    def _pt(kp: Optional[Keypoint3D]) -> Optional[np.ndarray]:
        return np.array([kp.x, kp.y, kp.z]) if kp is not None else None

    shoulder_pts = [p for p in [_pt(ls), _pt(rs)] if p is not None]
    hip_pts      = [p for p in [_pt(lh), _pt(rh)] if p is not None]

    if not shoulder_pts or not hip_pts:
        return OrientationResult(qw=1.0, qx=0.0, qy=0.0, qz=0.0,
                                 lean=0.0, twist=0.0, conf=conf)

    mid_shoulder = np.mean(shoulder_pts, axis=0)
    mid_hip      = np.mean(hip_pts, axis=0)

    # Spine vector (hip to shoulder = "up" in body frame)
    spine = mid_shoulder - mid_hip
    spine_len = np.linalg.norm(spine)
    if spine_len < 1e-3:
        return _identity
    spine_hat = spine / spine_len

    # Camera convention: Y points DOWN, Z points FORWARD (depth).
    # Upright spine_hat ≈ (0, −1, 0).
    # lean = signed angle from vertical toward +Z ("toward patient's front").
    # atan2(−sz, −sy): for upright (sy=−1, sz=0) → atan2(0,1)=0 ✓
    #                  for 15° forward lean (sz<0) → positive ✓
    lean = math.atan2(-spine_hat[2], -spine_hat[1])

    # Lateral vector from R.shoulder to L.shoulder
    if len(shoulder_pts) == 2:
        lateral = shoulder_pts[0] - shoulder_pts[1]  # ls - rs
    else:
        lateral = np.array([1.0, 0.0, 0.0])
    lat_len = np.linalg.norm(lateral)
    if lat_len < 1e-3:
        lateral = np.array([1.0, 0.0, 0.0])
    else:
        lateral = lateral / lat_len

    # Forward vector (orthogonalised)
    forward = np.cross(spine_hat, lateral)
    fwd_len = np.linalg.norm(forward)
    if fwd_len < 1e-3:
        forward = np.array([0.0, 0.0, 1.0])
    else:
        forward = forward / fwd_len

    # Re-orthogonalise lateral
    lateral = np.cross(forward, spine_hat)

    # Build rotation matrix: columns = [lateral, -spine_hat, forward]
    R = np.column_stack([lateral, -spine_hat, forward])

    # Twist = rotation around vertical axis (Y)
    twist = math.atan2(R[0, 2], R[2, 2])

    qw, qx, qy, qz = _rotation_to_quaternion(R)

    return OrientationResult(
        qw=qw, qx=qx, qy=qy, qz=qz,
        lean=lean, twist=twist, conf=conf,
    )
