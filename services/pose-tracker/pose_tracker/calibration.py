"""Calibration data — JSON format with SHA-256 hash."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Optional

import numpy as np


@dataclass
class CalibrationData:
    cam0_K: np.ndarray          # 3×3 camera matrix
    cam0_D: np.ndarray          # distortion coefficients (5,)
    cam1_K: np.ndarray
    cam1_D: np.ndarray
    R: np.ndarray               # rotation cam0→cam1 (3×3)
    T: np.ndarray               # translation cam0→cam1 (3×1) in mm
    image_width: int = 640
    image_height: int = 480


def _ndarray_to_list(a: np.ndarray) -> list:
    return a.tolist()


def _list_to_ndarray(lst: list) -> np.ndarray:
    return np.array(lst, dtype=np.float64)


def _calib_dict(c: CalibrationData) -> dict:
    return {
        "cam0_K": _ndarray_to_list(c.cam0_K),
        "cam0_D": _ndarray_to_list(c.cam0_D),
        "cam1_K": _ndarray_to_list(c.cam1_K),
        "cam1_D": _ndarray_to_list(c.cam1_D),
        "R":      _ndarray_to_list(c.R),
        "T":      _ndarray_to_list(c.T),
        "image_width":  c.image_width,
        "image_height": c.image_height,
    }


def calibration_hash(c: CalibrationData) -> str:
    """SHA-256 of the canonical JSON representation."""
    canonical = json.dumps(_calib_dict(c), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def save_calibration(c: CalibrationData, path: str) -> None:
    data = _calib_dict(c)
    data["hash"] = calibration_hash(c)
    with open(path, "w") as fh:
        json.dump(data, fh, indent=2)


def load_calibration(path: str) -> CalibrationData:
    try:
        with open(path) as fh:
            data = json.load(fh)
    except FileNotFoundError:
        raise FileNotFoundError(f"Calibration file not found: {path}")

    return CalibrationData(
        cam0_K=_list_to_ndarray(data["cam0_K"]),
        cam0_D=_list_to_ndarray(data["cam0_D"]),
        cam1_K=_list_to_ndarray(data["cam1_K"]),
        cam1_D=_list_to_ndarray(data["cam1_D"]),
        R=_list_to_ndarray(data["R"]),
        T=_list_to_ndarray(data["T"]),
        image_width=data.get("image_width", 640),
        image_height=data.get("image_height", 480),
    )
