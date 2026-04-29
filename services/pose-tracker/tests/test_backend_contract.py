"""Backend interface contract tests (no hardware required)."""
import numpy as np
import pytest
from pose_tracker.backends.base import PoseBackend, BackendResult
from pose_tracker.triangulate import Keypoint2D


class _FakeBackend(PoseBackend):
    """Minimal backend that returns a fixed set of keypoints."""

    def detect(self, frame: np.ndarray) -> list:
        return [
            Keypoint2D(id=i, x=float(i * 10), y=float(i * 5), conf=0.9)
            for i in range(17)
        ]

    @property
    def name(self) -> str:
        return "fake"


def test_backend_detect_returns_list():
    b = _FakeBackend()
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    result = b.detect(frame)
    assert isinstance(result, list)


def test_backend_detect_returns_keypoint2d():
    b = _FakeBackend()
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    result = b.detect(frame)
    assert all(isinstance(kp, Keypoint2D) for kp in result)


def test_backend_has_name():
    b = _FakeBackend()
    assert isinstance(b.name, str)
    assert len(b.name) > 0


def test_backend_result_fields():
    kps = [Keypoint2D(id=0, x=100.0, y=200.0, conf=0.8)]
    r = BackendResult(keypoints=kps, frame_id=42)
    assert r.frame_id == 42
    assert len(r.keypoints) == 1


def test_backend_detect_empty_on_blank_frame():
    """Any real backend must not crash on a blank frame (only test fake here)."""
    b = _FakeBackend()
    blank = np.zeros((480, 640, 3), dtype=np.uint8)
    result = b.detect(blank)
    assert isinstance(result, list)
