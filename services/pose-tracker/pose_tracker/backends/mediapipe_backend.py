"""MediaPipe Pose backend (markerless, lighter than YOLO)."""
from __future__ import annotations

from typing import List

import numpy as np

from .base import PoseBackend
from ..triangulate import Keypoint2D

# MediaPipe Pose → COCO-17 keypoint mapping
# MediaPipe has 33 landmarks; we map the 17 COCO ones.
_MP_TO_COCO = {
    0:  0,   # nose
    2:  1,   # left eye
    5:  2,   # right eye
    7:  3,   # left ear
    8:  4,   # right ear
    11: 5,   # left shoulder
    12: 6,   # right shoulder
    13: 7,   # left elbow
    14: 8,   # right elbow
    15: 9,   # left wrist
    16: 10,  # right wrist
    23: 11,  # left hip
    24: 12,  # right hip
    25: 13,  # left knee
    26: 14,  # right knee
    27: 15,  # left ankle
    28: 16,  # right ankle
}


class MediaPipeBackend(PoseBackend):
    """
    MediaPipe Pose — lighter CPU load than YOLO, good for single-person sessions.
    Requires: pip install mediapipe
    """

    def __init__(self, min_detection_confidence: float = 0.5,
                 min_tracking_confidence: float = 0.5):
        self._det_conf = min_detection_confidence
        self._trk_conf = min_tracking_confidence
        self._pose = None

    def warmup(self) -> None:
        import mediapipe as mp
        self._pose = mp.solutions.pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            min_detection_confidence=self._det_conf,
            min_tracking_confidence=self._trk_conf,
        )

    def detect(self, frame: np.ndarray) -> List[Keypoint2D]:
        if self._pose is None:
            self.warmup()
        import cv2
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self._pose.process(rgb)
        if not results.pose_landmarks:
            return []

        h, w = frame.shape[:2]
        lms = results.pose_landmarks.landmark
        out: List[Keypoint2D] = []
        for mp_idx, coco_idx in _MP_TO_COCO.items():
            lm = lms[mp_idx]
            out.append(Keypoint2D(
                id=coco_idx,
                x=float(lm.x * w),
                y=float(lm.y * h),
                conf=float(lm.visibility),
            ))
        return out

    @property
    def name(self) -> str:
        return "mediapipe"
