"""Pose3D - Multi-camera 3D pose estimation toolkit."""

__version__ = "0.3.1"

from .live_yolo_pose import LiveYOLOPose3D
from .live_aruco_pose import LiveArucoPose3D
from .reconstruction import (
    load_intrinsic_calibration,
    load_extrinsic_calibration,
    triangulate_keypoints,
    match_poses_across_views,
    get_camera_pose,
    draw_skeleton_2d,
    COCO_KEYPOINT_NAMES,
    SKELETON_CONNECTIONS,
)
from .capture_sources import RealCameraSource, VideoStubSource, CaptureSource

__all__ = [
    'LiveYOLOPose3D',
    'LiveArucoPose3D',
    'CaptureSource',
    'RealCameraSource',
    'VideoStubSource',
    'load_intrinsic_calibration',
    'load_extrinsic_calibration',
    'triangulate_keypoints',
    'match_poses_across_views',
    'get_camera_pose',
    'draw_skeleton_2d',
    'COCO_KEYPOINT_NAMES',
    'SKELETON_CONNECTIONS',
]
