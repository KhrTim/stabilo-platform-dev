"""Abstract backend interface for 2D pose estimation."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List

import numpy as np

from ..triangulate import Keypoint2D


@dataclass
class BackendResult:
    keypoints: List[Keypoint2D]
    frame_id: int = 0


class PoseBackend(ABC):
    """
    2D pose estimator interface.

    Each backend ingests a single BGR frame and returns a list of Keypoint2D
    for the most prominent person detected. Returns [] when no person found.
    """

    @abstractmethod
    def detect(self, frame: np.ndarray) -> List[Keypoint2D]:
        """Run inference on frame, return list of Keypoint2D."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Short identifier used in pose messages (e.g. 'yolo', 'mediapipe', 'aruco')."""

    def warmup(self) -> None:
        """Optional warmup (load model, JIT compile). Called once before the loop."""
