"""Camera capture — ported from legacy capture_sources.py, cleaned for Linux/macOS."""
from __future__ import annotations

import platform
from abc import ABC, abstractmethod
from typing import List, Optional, Tuple

import cv2
import numpy as np


class CaptureSource(ABC):
    @abstractmethod
    def open(self, camera_ids: List[int], width: int, height: int) -> List[cv2.VideoCapture]:
        """Open cameras, return configured VideoCapture list."""

    @abstractmethod
    def get_camera_ids(self) -> List[int]:
        ...


def _open_camera(cam_id: int, width: int, height: int) -> cv2.VideoCapture:
    if platform.system() == "Windows":
        cap = cv2.VideoCapture(cam_id, cv2.CAP_DSHOW)
    else:
        cap = cv2.VideoCapture(cam_id, cv2.CAP_V4L2)
        if not cap.isOpened():
            cap = cv2.VideoCapture(cam_id)

    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M', 'J', 'P', 'G'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    cap.set(cv2.CAP_PROP_FPS, 30)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap


class RealCameraSource(CaptureSource):
    def __init__(self, camera_ids: List[int]):
        self._ids = camera_ids

    def open(self, camera_ids: List[int], width: int, height: int) -> List[cv2.VideoCapture]:
        caps = []
        for cam_id in camera_ids:
            cap = _open_camera(cam_id, width, height)
            for _ in range(5):  # warmup
                cap.grab()
            if not cap.isOpened():
                raise RuntimeError(f"Failed to open camera {cam_id}")
            caps.append(cap)
        return caps

    def get_camera_ids(self) -> List[int]:
        return self._ids


def grab_sync(caps: List[cv2.VideoCapture]) -> Optional[List[np.ndarray]]:
    """
    Grab-then-retrieve pattern for synchronized multi-camera capture.
    Returns None if any camera fails; otherwise list of BGR frames.
    """
    for cap in caps:
        if not cap.grab():
            return None
    frames = []
    for cap in caps:
        ok, frame = cap.retrieve()
        if not ok:
            return None
        frames.append(frame)
    return frames
