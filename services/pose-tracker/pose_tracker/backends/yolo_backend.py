"""YOLO pose estimation backend (markerless, default)."""
from __future__ import annotations

from typing import List

import numpy as np

from .base import PoseBackend
from ..triangulate import Keypoint2D

_CONF_THRESHOLD = 0.3
_N_KP = 17


class YoloBackend(PoseBackend):
    """
    Uses ultralytics YOLO pose model.
    Detects the highest-confidence person and returns their 17 COCO keypoints.
    """

    def __init__(self, model_path: str = "yolov8n-pose.pt"):
        self._model_path = model_path
        self._model = None

    def warmup(self) -> None:
        from ultralytics import YOLO
        self._model = YOLO(self._model_path)
        # Single blank-frame warmup to trigger JIT
        blank = np.zeros((480, 640, 3), dtype=np.uint8)
        self._model(blank, verbose=False)

    def detect(self, frame: np.ndarray) -> List[Keypoint2D]:
        if self._model is None:
            self.warmup()
        results = self._model(frame, verbose=False)
        if not results or results[0].keypoints is None:
            return []

        kps_all = results[0].keypoints.data  # (N, 17, 3) — x,y,conf
        boxes = results[0].boxes
        if kps_all is None or len(kps_all) == 0:
            return []

        # Pick highest-confidence person
        if boxes is not None and len(boxes) > 0:
            confs = boxes.conf.cpu().numpy()
            best = int(np.argmax(confs))
        else:
            best = 0

        kps = kps_all[best].cpu().numpy()  # (17, 3)
        out = []
        for i in range(_N_KP):
            x, y, c = float(kps[i, 0]), float(kps[i, 1]), float(kps[i, 2])
            out.append(Keypoint2D(id=i, x=x, y=y, conf=c))
        return out

    @property
    def name(self) -> str:
        return "yolo"
