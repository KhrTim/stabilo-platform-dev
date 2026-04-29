"""Stereo triangulation — ported and cleaned from legacy reconstruction.py."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

import cv2
import numpy as np

CONF_THRESHOLD = 0.3


@dataclass
class Keypoint2D:
    id: int
    x: float
    y: float
    conf: float


@dataclass
class Keypoint3D:
    id: int
    x: float
    y: float
    z: float
    conf: float


def project_point(
    pt3d: np.ndarray,
    K: np.ndarray,
    D: np.ndarray,
    R: np.ndarray,
    T: np.ndarray,
) -> tuple:
    """Project a 3D world point to 2D image coords via cv2.projectPoints."""
    pts, _ = cv2.projectPoints(
        pt3d.reshape(1, 1, 3).astype(np.float64),
        cv2.Rodrigues(R)[0],
        T.astype(np.float64),
        K,
        D,
    )
    u, v = pts[0][0]
    return float(u), float(v)


def triangulate_point(
    point1: tuple,
    point2: tuple,
    K1: np.ndarray,
    D1: np.ndarray,
    K2: np.ndarray,
    D2: np.ndarray,
    R2: np.ndarray,
    T2: np.ndarray,
) -> Optional[np.ndarray]:
    """
    Triangulate a 3D point from two corresponding 2D image points.

    Camera 1 is at world origin. Camera 2 has pose (R2, T2) relative to cam1.
    Returns (X, Y, Z) in mm, or None if behind a camera.
    """
    pts1 = np.array([[point1]], dtype=np.float32)
    pts2 = np.array([[point2]], dtype=np.float32)

    pts1u = cv2.undistortPoints(pts1, K1, D1, P=K1)[0][0]
    pts2u = cv2.undistortPoints(pts2, K2, D2, P=K2)[0][0]

    P1 = K1 @ np.hstack([np.eye(3), np.zeros((3, 1))])
    P2 = K2 @ np.hstack([R2, T2])

    pts_h = cv2.triangulatePoints(
        P1, P2,
        pts1u.reshape(2, 1),
        pts2u.reshape(2, 1),
    )
    w = pts_h[3, 0]
    if abs(w) < 1e-8:
        return None
    pt3d = (pts_h[:3, 0] / w).ravel()
    return pt3d


def triangulate_keypoints(
    kps1: List[Keypoint2D],
    kps2: List[Keypoint2D],
    intrinsic1: Dict,
    intrinsic2: Dict,
    R2: np.ndarray,
    T2: np.ndarray,
    conf_threshold: float = CONF_THRESHOLD,
) -> List[Keypoint3D]:
    """
    Triangulate matching keypoints from two camera views.

    Matching is by keypoint id. Skips any kp with conf < conf_threshold in
    either view. Returns list of Keypoint3D with conf = min(conf1, conf2).
    """
    K1 = intrinsic1["camera_matrix"]
    D1 = intrinsic1["dist_coeffs"]
    K2 = intrinsic2["camera_matrix"]
    D2 = intrinsic2["dist_coeffs"]

    kp2_by_id: Dict[int, Keypoint2D] = {kp.id: kp for kp in kps2}

    result: List[Keypoint3D] = []
    for kp1 in kps1:
        if kp1.conf < conf_threshold:
            continue
        kp2 = kp2_by_id.get(kp1.id)
        if kp2 is None or kp2.conf < conf_threshold:
            continue

        pt3d = triangulate_point(
            (kp1.x, kp1.y), (kp2.x, kp2.y),
            K1, D1, K2, D2, R2, T2,
        )
        if pt3d is None:
            continue

        result.append(Keypoint3D(
            id=kp1.id,
            x=float(pt3d[0]),
            y=float(pt3d[1]),
            z=float(pt3d[2]),
            conf=min(kp1.conf, kp2.conf),
        ))
    return result
