"""Calibration JSON load/save + hash tests."""
import json
import hashlib
import tempfile
import os
import numpy as np
import pytest
from pose_tracker.calibration import (
    CalibrationData,
    save_calibration,
    load_calibration,
    calibration_hash,
)

# ── Helpers ──────────────────────────────────────────────────────────────────

def _make_calib() -> CalibrationData:
    K = np.array([[600, 0, 320], [0, 600, 240], [0, 0, 1]], dtype=np.float64)
    D = np.zeros(5, dtype=np.float64)
    R = np.eye(3, dtype=np.float64)
    T = np.array([[300.0], [0.0], [0.0]], dtype=np.float64)
    return CalibrationData(
        cam0_K=K, cam0_D=D,
        cam1_K=K, cam1_D=D,
        R=R, T=T,
        image_width=640, image_height=480,
    )


# ── CalibrationData ──────────────────────────────────────────────────────────

def test_calibration_data_fields():
    c = _make_calib()
    assert c.image_width == 640
    assert c.image_height == 480
    assert c.cam0_K.shape == (3, 3)
    assert c.T.shape == (3, 1)


def test_calibration_data_has_hash():
    c = _make_calib()
    h = calibration_hash(c)
    assert isinstance(h, str)
    assert len(h) == 64  # SHA-256 hex


def test_hash_is_deterministic():
    c = _make_calib()
    assert calibration_hash(c) == calibration_hash(c)


def test_hash_changes_with_data():
    c1 = _make_calib()
    c2 = _make_calib()
    c2.T[0, 0] = 400.0  # different baseline
    assert calibration_hash(c1) != calibration_hash(c2)


# ── JSON round-trip ──────────────────────────────────────────────────────────

def test_save_load_roundtrip():
    c = _make_calib()
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        path = f.name
    try:
        save_calibration(c, path)
        loaded = load_calibration(path)
        assert np.allclose(c.cam0_K, loaded.cam0_K, atol=1e-6)
        assert np.allclose(c.cam1_K, loaded.cam1_K, atol=1e-6)
        assert np.allclose(c.R, loaded.R, atol=1e-6)
        assert np.allclose(c.T, loaded.T, atol=1e-6)
        assert loaded.image_width == 640
        assert loaded.image_height == 480
    finally:
        os.unlink(path)


def test_hash_preserved_across_save_load():
    c = _make_calib()
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        path = f.name
    try:
        save_calibration(c, path)
        loaded = load_calibration(path)
        assert calibration_hash(c) == calibration_hash(loaded)
    finally:
        os.unlink(path)


def test_load_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        load_calibration("/nonexistent/path/calibration.json")


def test_saved_json_is_human_readable():
    """JSON file must be parseable by standard json module."""
    c = _make_calib()
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode='w') as f:
        path = f.name
    try:
        save_calibration(c, path)
        with open(path) as fh:
            data = json.load(fh)
        assert "cam0_K" in data
        assert "R" in data
        assert "T" in data
    finally:
        os.unlink(path)
