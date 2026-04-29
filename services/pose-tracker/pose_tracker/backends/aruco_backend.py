"""ArUco marker-based backend (deterministic fallback, no ML)."""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from .base import PoseBackend
from ..triangulate import Keypoint2D

# Four markers mapped to approximate COCO keypoint IDs.
# Marker IDs must match the physical markers attached to the patient.
_MARKER_TO_COCO = {
    0: 5,   # marker 0 → left shoulder
    1: 6,   # marker 1 → right shoulder
    2: 11,  # marker 2 → left hip
    3: 12,  # marker 3 → right hip
}

_DICT = cv2.aruco.DICT_4X4_50


class ArucoBackend(PoseBackend):
    """
    Detects ArUco markers (DICT_4X4_50) and returns their 2D centres
    as sparse Keypoint2D entries mapped to COCO-17 ids.

    Provides only the 4 trunk landmarks; confidence is fixed 1.0 when detected.
    """

    def __init__(self, marker_to_coco: Optional[Dict[int, int]] = None):
        self._marker_to_coco = marker_to_coco or _MARKER_TO_COCO
        self._detector = None

    def warmup(self) -> None:
        aruco_dict = cv2.aruco.getPredefinedDictionary(_DICT)
        params = cv2.aruco.DetectorParameters()
        self._detector = cv2.aruco.ArucoDetector(aruco_dict, params)

    def detect(self, frame: np.ndarray) -> List[Keypoint2D]:
        if self._detector is None:
            self.warmup()
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        corners, ids, _ = self._detector.detectMarkers(gray)
        if ids is None:
            return []

        out: List[Keypoint2D] = []
        for i, marker_id in enumerate(ids.ravel()):
            coco_id = self._marker_to_coco.get(int(marker_id))
            if coco_id is None:
                continue
            cx = float(np.mean(corners[i][0, :, 0]))
            cy = float(np.mean(corners[i][0, :, 1]))
            out.append(Keypoint2D(id=coco_id, x=cx, y=cy, conf=1.0))
        return out

    @property
    def name(self) -> str:
        return "aruco"
