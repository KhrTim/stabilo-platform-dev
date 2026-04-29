"""Torso orientation extraction from 3D skeleton keypoints."""
import math
import numpy as np
import pytest
from pose_tracker.orientation import (
    compute_orientation,
    OrientationResult,
)
from pose_tracker.triangulate import Keypoint3D


# ── Helpers ──────────────────────────────────────────────────────────────────

def _upright_skeleton() -> list:
    """Person standing perfectly upright, facing +Z, symmetric about Y-axis."""
    # COCO-17 indices used: 5=L.shoulder, 6=R.shoulder, 11=L.hip, 12=R.hip
    return [
        Keypoint3D(id=5,  x=100.0,  y=-200.0, z=1500.0, conf=0.95),  # L.shoulder
        Keypoint3D(id=6,  x=-100.0, y=-200.0, z=1500.0, conf=0.95),  # R.shoulder
        Keypoint3D(id=11, x=100.0,  y=100.0,  z=1500.0, conf=0.95),  # L.hip
        Keypoint3D(id=12, x=-100.0, y=100.0,  z=1500.0, conf=0.95),  # R.hip
    ]


def _tilted_skeleton(lean_deg: float, axis: str = 'x') -> list:
    """Rotate upright skeleton by lean_deg around the given axis."""
    rad = math.radians(lean_deg)
    if axis == 'x':
        R = np.array([[1, 0, 0],
                      [0, math.cos(rad), -math.sin(rad)],
                      [0, math.sin(rad),  math.cos(rad)]])
    else:
        R = np.array([[ math.cos(rad), 0, math.sin(rad)],
                      [0, 1, 0],
                      [-math.sin(rad), 0, math.cos(rad)]])
    result = []
    for kp in _upright_skeleton():
        pt = R @ np.array([kp.x, kp.y, kp.z])
        result.append(Keypoint3D(id=kp.id, x=pt[0], y=pt[1], z=pt[2], conf=kp.conf))
    return result


# ── OrientationResult ────────────────────────────────────────────────────────

def test_orientation_result_has_fields():
    r = OrientationResult(qw=1.0, qx=0.0, qy=0.0, qz=0.0,
                          lean=0.0, twist=0.0, conf=0.9)
    assert r.qw == 1.0
    assert r.conf == 0.9


def test_quaternion_is_unit():
    kps = _upright_skeleton()
    r = compute_orientation(kps)
    norm = math.sqrt(r.qw**2 + r.qx**2 + r.qy**2 + r.qz**2)
    assert abs(norm - 1.0) < 1e-6


# ── Upright person ───────────────────────────────────────────────────────────

def test_upright_lean_near_zero():
    kps = _upright_skeleton()
    r = compute_orientation(kps)
    assert abs(r.lean) < math.radians(5)


def test_upright_confidence_high():
    kps = _upright_skeleton()
    r = compute_orientation(kps)
    assert r.conf > 0.8


# ── Leaning forward ──────────────────────────────────────────────────────────

def test_lean_forward_detected():
    """15° forward lean should produce lean ≈ 0.26 rad."""
    kps = _tilted_skeleton(15, axis='x')
    r = compute_orientation(kps)
    assert abs(r.lean - math.radians(15)) < math.radians(5)


def test_lean_backward_detected():
    kps = _tilted_skeleton(-15, axis='x')
    r = compute_orientation(kps)
    assert abs(r.lean - math.radians(-15)) < math.radians(5)


# ── Missing keypoints ────────────────────────────────────────────────────────

def test_missing_required_keypoints_returns_low_conf():
    """Only one shoulder + one hip → conf drops below 0.5."""
    kps = [
        Keypoint3D(id=5, x=100.0, y=-200.0, z=1500.0, conf=0.9),
        Keypoint3D(id=11, x=100.0, y=100.0, z=1500.0, conf=0.9),
    ]
    r = compute_orientation(kps)
    assert r.conf < 0.5


def test_no_keypoints_returns_identity_low_conf():
    r = compute_orientation([])
    assert r.qw == pytest.approx(1.0, abs=1e-6)
    assert r.conf == 0.0
