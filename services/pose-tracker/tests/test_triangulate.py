"""Triangulation math tests using synthetic camera rigs."""
import numpy as np
import pytest
from pose_tracker.triangulate import (
    triangulate_point,
    triangulate_keypoints,
    Keypoint2D,
    Keypoint3D,
    project_point,
)

# ── Synthetic stereo rig ────────────────────────────────────────────────────
# Camera 1 at origin. Camera 2 shifted 300 mm to the right.
# Both use a simple 640×480 intrinsic with f=600.

_W, _H = 640, 480
_F = 600.0

_K = np.array([[_F, 0, _W / 2],
               [0, _F, _H / 2],
               [0, 0, 1]], dtype=np.float64)
_D = np.zeros(5, dtype=np.float64)

# Camera 2: 300 mm right of camera 1
_T_BASELINE = 300.0  # mm
_R2 = np.eye(3, dtype=np.float64)
_T2 = np.array([[_T_BASELINE], [0.0], [0.0]], dtype=np.float64)

_INTRINSIC1 = {"camera_matrix": _K, "dist_coeffs": _D}
_INTRINSIC2 = {"camera_matrix": _K, "dist_coeffs": _D}


def _project(pt3d: np.ndarray, R: np.ndarray, T: np.ndarray) -> tuple:
    """Project a 3D world point into camera (R,T) image coords."""
    pc = R @ pt3d.reshape(3, 1) + T
    u = _F * pc[0, 0] / pc[2, 0] + _W / 2
    v = _F * pc[1, 0] / pc[2, 0] + _H / 2
    return float(u), float(v)


# ── Basic triangulation ──────────────────────────────────────────────────────

def test_triangulate_point_on_axis():
    """A point directly on the camera optical axis triangulates to known depth."""
    pt3d = np.array([0.0, 0.0, 1500.0])  # 1500 mm ahead of cam1
    p1 = _project(pt3d, np.eye(3), np.zeros((3, 1)))
    p2 = _project(pt3d, _R2, _T2)
    result = triangulate_point(p1, p2, _K, _D, _K, _D, _R2, _T2)
    assert result is not None
    assert abs(result[2] - 1500.0) < 5.0   # within 5 mm depth


def test_triangulate_point_off_axis():
    """Off-axis point round-trips within 10 mm."""
    pt3d = np.array([100.0, -80.0, 1200.0])
    p1 = _project(pt3d, np.eye(3), np.zeros((3, 1)))
    p2 = _project(pt3d, _R2, _T2)
    result = triangulate_point(p1, p2, _K, _D, _K, _D, _R2, _T2)
    assert np.linalg.norm(result - pt3d) < 10.0


def test_triangulate_point_returns_ndarray():
    pt3d = np.array([50.0, 30.0, 1000.0])
    p1 = _project(pt3d, np.eye(3), np.zeros((3, 1)))
    p2 = _project(pt3d, _R2, _T2)
    result = triangulate_point(p1, p2, _K, _D, _K, _D, _R2, _T2)
    assert isinstance(result, np.ndarray)
    assert result.shape == (3,)


# ── Keypoint2D / Keypoint3D dataclasses ─────────────────────────────────────

def test_keypoint2d_fields():
    kp = Keypoint2D(id=5, x=320.0, y=240.0, conf=0.9)
    assert kp.id == 5
    assert kp.conf == 0.9


def test_keypoint3d_fields():
    kp = Keypoint3D(id=11, x=10.0, y=20.0, z=1500.0, conf=0.75)
    assert kp.id == 11
    assert kp.z == 1500.0


# ── triangulate_keypoints ────────────────────────────────────────────────────

def _make_kp2d_pair(kp_id: int, pt3d: np.ndarray, conf: float = 0.9):
    """Return (Keypoint2D in cam1, Keypoint2D in cam2) for a known 3D point."""
    p1 = _project(pt3d, np.eye(3), np.zeros((3, 1)))
    p2 = _project(pt3d, _R2, _T2)
    return (
        Keypoint2D(id=kp_id, x=p1[0], y=p1[1], conf=conf),
        Keypoint2D(id=kp_id, x=p2[0], y=p2[1], conf=conf),
    )


def test_triangulate_keypoints_basic():
    kps1, kps2 = [], []
    pts3d = {
        5: np.array([50.0, -100.0, 1400.0]),   # left shoulder
        6: np.array([-50.0, -100.0, 1400.0]),  # right shoulder
        11: np.array([50.0, 100.0, 1400.0]),   # left hip
        12: np.array([-50.0, 100.0, 1400.0]),  # right hip
    }
    for kid, pt in pts3d.items():
        a, b = _make_kp2d_pair(kid, pt)
        kps1.append(a)
        kps2.append(b)

    result = triangulate_keypoints(kps1, kps2, _INTRINSIC1, _INTRINSIC2, _R2, _T2)

    assert len(result) == 4
    for kp3d in result:
        original = pts3d[kp3d.id]
        assert np.linalg.norm(np.array([kp3d.x, kp3d.y, kp3d.z]) - original) < 10.0


def test_triangulate_keypoints_conf_is_min():
    """3D keypoint confidence = min of two 2D confidences."""
    pt3d = np.array([0.0, 0.0, 1500.0])
    p1 = _project(pt3d, np.eye(3), np.zeros((3, 1)))
    p2 = _project(pt3d, _R2, _T2)
    kps1 = [Keypoint2D(id=0, x=p1[0], y=p1[1], conf=0.8)]
    kps2 = [Keypoint2D(id=0, x=p2[0], y=p2[1], conf=0.6)]
    result = triangulate_keypoints(kps1, kps2, _INTRINSIC1, _INTRINSIC2, _R2, _T2)
    assert len(result) == 1
    assert abs(result[0].conf - 0.6) < 1e-6


def test_triangulate_keypoints_skips_low_conf():
    """Keypoints below conf_threshold=0.3 in either view are skipped."""
    pt3d = np.array([0.0, 0.0, 1500.0])
    p1 = _project(pt3d, np.eye(3), np.zeros((3, 1)))
    p2 = _project(pt3d, _R2, _T2)
    kps1 = [Keypoint2D(id=0, x=p1[0], y=p1[1], conf=0.1)]  # below threshold
    kps2 = [Keypoint2D(id=0, x=p2[0], y=p2[1], conf=0.9)]
    result = triangulate_keypoints(kps1, kps2, _INTRINSIC1, _INTRINSIC2, _R2, _T2)
    assert result == []


def test_triangulate_keypoints_unmatched_ids_skipped():
    """Keypoints with no matching ID in the other view are dropped."""
    pt3d = np.array([0.0, 0.0, 1500.0])
    p1 = _project(pt3d, np.eye(3), np.zeros((3, 1)))
    p2 = _project(pt3d, _R2, _T2)
    kps1 = [Keypoint2D(id=5, x=p1[0], y=p1[1], conf=0.9)]
    kps2 = [Keypoint2D(id=7, x=p2[0], y=p2[1], conf=0.9)]  # different id
    result = triangulate_keypoints(kps1, kps2, _INTRINSIC1, _INTRINSIC2, _R2, _T2)
    assert result == []


# ── project_point (inverse direction) ────────────────────────────────────────

def test_project_point_roundtrip():
    """project_point + triangulate_point round-trip within 5 mm."""
    pt3d = np.array([75.0, -60.0, 1300.0])
    p1 = project_point(pt3d, _K, _D, np.eye(3), np.zeros((3, 1)))
    p2 = project_point(pt3d, _K, _D, _R2, _T2)
    recovered = triangulate_point(p1, p2, _K, _D, _K, _D, _R2, _T2)
    assert np.linalg.norm(recovered - pt3d) < 5.0
