#!/usr/bin/env python3
"""
Multi-View 3D Reconstruction from YOLO Detections

Combines 2D object detections from multiple calibrated cameras to reconstruct
3D object positions and bounding boxes.

Usage:
    # Basic triangulation
    python reconstruct_3d.py --demo triangulation

    # Ground plane projection
    python reconstruct_3d.py --demo ground_plane

    # Full 3D bbox reconstruction
    python reconstruct_3d.py --demo bbox_3d

    # Live reconstruction from cameras
    python reconstruct_3d.py --cameras 0 1 --live
"""

import cv2
import numpy as np
import pickle
import os
import argparse
from scipy.optimize import linear_sum_assignment
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


# ============================================================================
# POSE ESTIMATION CONSTANTS
# ============================================================================

# COCO keypoint names (17 keypoints)
COCO_KEYPOINT_NAMES = [
    'nose',           # 0
    'left_eye',       # 1
    'right_eye',      # 2
    'left_ear',       # 3
    'right_ear',      # 4
    'left_shoulder',  # 5
    'right_shoulder', # 6
    'left_elbow',     # 7
    'right_elbow',    # 8
    'left_wrist',     # 9
    'right_wrist',    # 10
    'left_hip',       # 11
    'right_hip',      # 12
    'left_knee',      # 13
    'right_knee',     # 14
    'left_ankle',     # 15
    'right_ankle',    # 16
]

# Skeleton connections (for visualization)
SKELETON_CONNECTIONS = [
    (0, 1), (0, 2),  # nose to eyes
    (1, 3), (2, 4),  # eyes to ears
    (0, 5), (0, 6),  # nose to shoulders
    (5, 7), (7, 9),  # left arm
    (6, 8), (8, 10), # right arm
    (5, 6),          # shoulders
    (5, 11), (6, 12), # shoulders to hips
    (11, 12),        # hips
    (11, 13), (13, 15), # left leg
    (12, 14), (14, 16), # right leg
]


# ============================================================================
# CALIBRATION DATA LOADING
# ============================================================================

def load_intrinsic_calibration(camera_id, calib_dir="calibration_data"):
    """
    Load intrinsic calibration for a camera.

    Args:
        camera_id: Camera device index
        calib_dir: Directory containing calibration files

    Returns:
        Dictionary with camera_matrix, dist_coeffs, etc.
    """
    filepath = os.path.join(calib_dir, f"camera_{camera_id}_intrinsic_latest.pkl")

    if not os.path.exists(filepath):
        raise FileNotFoundError(
            f"Intrinsic calibration not found for camera {camera_id}. "
            f"Run: python calibrate_intrinsic.py {camera_id}"
        )

    with open(filepath, 'rb') as f:
        return pickle.load(f)


def load_extrinsic_calibration(camera_ids, calib_dir="calibration_data"):
    """
    Load extrinsic calibration for multiple cameras.

    Args:
        camera_ids: List of camera device indices
        calib_dir: Directory containing calibration files

    Returns:
        Dictionary with extrinsic parameters between camera pairs
    """
    camera_ids_str = "_".join(map(str, camera_ids))
    filepath = os.path.join(calib_dir, f"multicam_{camera_ids_str}_extrinsic_latest.pkl")

    if not os.path.exists(filepath):
        raise FileNotFoundError(
            f"Extrinsic calibration not found. "
            f"Run: python calibrate_extrinsic.py {' '.join(map(str, camera_ids))}"
        )

    with open(filepath, 'rb') as f:
        return pickle.load(f)


def get_camera_pose(camera_id, camera_ids, extrinsic_data):
    """
    Get camera pose (R, T) in world coordinates.
    Camera 0 (first in list) is at origin.

    Args:
        camera_id: Target camera ID
        camera_ids: List of all camera IDs
        extrinsic_data: Extrinsic calibration dictionary

    Returns:
        (R, T) rotation matrix and translation vector
    """
    if camera_id == camera_ids[0]:
        # First camera is world origin
        return np.eye(3), np.zeros((3, 1))

    # Find extrinsic parameters
    ref_id = camera_ids[0]
    pair_key = f"cam{ref_id}_to_cam{camera_id}"

    if pair_key in extrinsic_data['extrinsic_params']:
        params = extrinsic_data['extrinsic_params'][pair_key]
        return params['rotation_matrix'], params['translation']
    else:
        raise ValueError(f"No extrinsic calibration found for camera {camera_id}")


# ============================================================================
# 3D RECONSTRUCTION METHODS
# ============================================================================

def triangulate_point(point1, point2, K1, D1, K2, D2, R, T):
    """
    Triangulate 3D point from corresponding 2D points in two cameras.

    Args:
        point1: (x, y) in camera 1
        point2: (x, y) in camera 2
        K1, D1: Camera 1 intrinsic matrix and distortion coefficients
        K2, D2: Camera 2 intrinsic matrix and distortion coefficients
        R, T: Rotation and translation from camera 1 to camera 2

    Returns:
        (X, Y, Z) 3D point in camera 1 coordinate system (mm)
    """
    # Undistort points
    pts1 = np.array([[point1]], dtype=np.float32)
    pts2 = np.array([[point2]], dtype=np.float32)

    pts1_undist = cv2.undistortPoints(pts1, K1, D1, P=K1)[0][0]
    pts2_undist = cv2.undistortPoints(pts2, K2, D2, P=K2)[0][0]

    # Projection matrices
    # Camera 1 at origin
    P1 = K1 @ np.hstack([np.eye(3), np.zeros((3, 1))])

    # Camera 2 with R, T
    P2 = K2 @ np.hstack([R, T])

    # Triangulate
    points_4d = cv2.triangulatePoints(
        P1, P2,
        pts1_undist.reshape(2, 1),
        pts2_undist.reshape(2, 1)
    )

    # Convert from homogeneous to 3D
    points_3d = points_4d[:3] / points_4d[3]

    return points_3d.ravel()


def project_point_to_ground_plane(image_point, K, D, R_cam, T_cam, ground_z=0):
    """
    Project 2D image point to 3D ground plane.
    Useful for top-down views or tracking objects on a floor.

    Args:
        image_point: (x, y) in image coordinates
        K: Camera matrix
        D: Distortion coefficients
        R_cam: Camera rotation matrix (world to camera)
        T_cam: Camera translation vector (world to camera)
        ground_z: Z-coordinate of ground plane in world coords (mm)

    Returns:
        (X, Y, Z) 3D point on ground plane
    """
    # Undistort point
    point = np.array([[image_point]], dtype=np.float32)
    point_undistorted = cv2.undistortPoints(point, K, D, P=K)[0][0]

    # Convert to normalized camera coordinates
    x_norm = (point_undistorted[0] - K[0, 2]) / K[0, 0]
    y_norm = (point_undistorted[1] - K[1, 2]) / K[1, 1]

    # Ray from camera in camera coordinates
    ray_camera = np.array([x_norm, y_norm, 1.0])

    # Transform ray to world coordinates
    ray_world = R_cam.T @ ray_camera

    # Camera position in world coordinates
    camera_pos = -R_cam.T @ T_cam.ravel()

    # Intersect ray with ground plane (Z = ground_z)
    # camera_pos + t * ray_world = (X, Y, ground_z)
    # Solve for t
    if abs(ray_world[2]) < 1e-6:
        raise ValueError("Ray is parallel to ground plane")

    t = (ground_z - camera_pos[2]) / ray_world[2]

    # 3D point
    point_3d = camera_pos + t * ray_world

    return point_3d


def project_3d_to_2d(point_3d, K, D, R, T):
    """
    Project 3D point to 2D image coordinates.

    Args:
        point_3d: (X, Y, Z) in world coordinates
        K: Camera matrix
        D: Distortion coefficients
        R: Rotation matrix (world to camera)
        T: Translation vector (world to camera)

    Returns:
        (x, y) in image coordinates
    """
    # Transform to camera coordinates
    point_cam = R @ point_3d.reshape(3, 1) + T

    # Project to image plane
    point_2d_hom = K @ point_cam

    if point_2d_hom[2] <= 0:
        return None  # Behind camera

    point_2d = point_2d_hom[:2] / point_2d_hom[2]

    # Apply distortion (simplified - for visualization)
    # For full accuracy, use cv2.projectPoints

    return point_2d.ravel()


# ============================================================================
# BOUNDING BOX UTILITIES
# ============================================================================

def bbox_bottom_center(bbox):
    """Get bottom-center point of bounding box (feet position for people)."""
    x1, y1, x2, y2 = bbox
    return ((x1 + x2) / 2, y2)


def bbox_center(bbox):
    """Get center point of bounding box."""
    x1, y1, x2, y2 = bbox
    return ((x1 + x2) / 2, (y1 + y2) / 2)


def bbox_corners(bbox):
    """Get 4 corners of 2D bounding box."""
    x1, y1, x2, y2 = bbox
    return [
        (x1, y1),  # top-left
        (x2, y1),  # top-right
        (x1, y2),  # bottom-left
        (x2, y2),  # bottom-right
    ]


# ============================================================================
# MULTI-VIEW DETECTION MATCHING
# ============================================================================

def match_detections_across_views(detections1, detections2,
                                  intrinsic1, intrinsic2,
                                  R2, T2, threshold=500):
    """
    Match YOLO detections between two camera views based on 3D consistency.

    Args:
        detections1: List of (x1, y1, x2, y2, conf, class_id) from camera 1
        detections2: List of (x1, y1, x2, y2, conf, class_id) from camera 2
        intrinsic1: Camera 1 intrinsic calibration
        intrinsic2: Camera 2 intrinsic calibration
        R2, T2: Camera 2 pose relative to camera 1
        threshold: Maximum 3D distance inconsistency for matching (mm)

    Returns:
        List of matched pairs: [(det1_idx, det2_idx), ...]
    """
    if not detections1 or not detections2:
        return []

    K1 = intrinsic1['camera_matrix']
    D1 = intrinsic1['dist_coeffs']
    K2 = intrinsic2['camera_matrix']
    D2 = intrinsic2['dist_coeffs']

    # Build cost matrix based on 3D consistency
    n1 = len(detections1)
    n2 = len(detections2)
    cost_matrix = np.full((n1, n2), 1e9)

    for i, det1 in enumerate(detections1):
        class1 = int(det1[5]) if len(det1) > 5 else 0
        center1 = bbox_center(det1[:4])
        bottom1 = bbox_bottom_center(det1[:4])

        for j, det2 in enumerate(detections2):
            class2 = int(det2[5]) if len(det2) > 5 else 0

            # Only match same class
            if class1 != class2:
                continue

            center2 = bbox_center(det2[:4])
            bottom2 = bbox_bottom_center(det2[:4])

            try:
                # Triangulate centers
                center_3d = triangulate_point(center1, center2, K1, D1, K2, D2, R2, T2)

                # Triangulate bottom points
                bottom_3d = triangulate_point(bottom1, bottom2, K1, D1, K2, D2, R2, T2)

                # Cost is based on 3D consistency
                # For people: height should be reasonable (e.g., 1500-2000mm)
                height_3d = abs(center_3d[2] - bottom_3d[2])

                # Check if triangulated points are in front of cameras
                if center_3d[2] < 0 or bottom_3d[2] < 0:
                    continue

                # Cost is height inconsistency (should be positive and reasonable)
                # Lower cost = better match
                cost_matrix[i, j] = abs(height_3d - 1700)  # Assume ~1700mm person

            except Exception as e:
                continue

    # Hungarian algorithm for optimal matching
    row_ind, col_ind = linear_sum_assignment(cost_matrix)

    matches = []
    for i, j in zip(row_ind, col_ind):
        if cost_matrix[i, j] < threshold:
            matches.append((i, j))

    return matches


# ============================================================================
# POSE ESTIMATION - KEYPOINT MATCHING AND TRIANGULATION
# ============================================================================

def match_poses_across_views(poses1, poses2, intrinsic1, intrinsic2, R2, T2, threshold=200):
    """
    Match pose detections between two camera views based on keypoint similarity.

    Args:
        poses1: List of pose detections from camera 1
                Each: {'bbox': (x1,y1,x2,y2,conf), 'keypoints': np.array(17,3), 'conf': float}
        poses2: List of pose detections from camera 2
        intrinsic1, intrinsic2: Camera calibrations
        R2, T2: Camera 2 pose relative to camera 1
        threshold: Maximum average keypoint distance for matching (mm)

    Returns:
        List of matched pairs: [(pose1_idx, pose2_idx), ...]
    """
    if not poses1 or not poses2:
        return []

    K1 = intrinsic1['camera_matrix']
    D1 = intrinsic1['dist_coeffs']
    K2 = intrinsic2['camera_matrix']
    D2 = intrinsic2['dist_coeffs']

    # Build cost matrix based on keypoint consistency
    n1 = len(poses1)
    n2 = len(poses2)
    cost_matrix = np.full((n1, n2), 1e9)

    for i, pose1 in enumerate(poses1):
        kpts1 = pose1['keypoints']  # Shape: (17, 3) - x, y, confidence

        for j, pose2 in enumerate(poses2):
            kpts2 = pose2['keypoints']

            # Try to triangulate visible keypoints and measure consistency
            triangulated_points = []
            errors = []

            for k in range(17):  # 17 keypoints
                conf1 = kpts1[k, 2]
                conf2 = kpts2[k, 2]

                # Only use keypoints visible in both views
                if conf1 > 0.3 and conf2 > 0.3:
                    pt1 = (kpts1[k, 0], kpts1[k, 1])
                    pt2 = (kpts2[k, 0], kpts2[k, 1])

                    try:
                        pt3d = triangulate_point(pt1, pt2, K1, D1, K2, D2, R2, T2)

                        # Check if point is in front of cameras
                        if pt3d[2] > 0:
                            triangulated_points.append(pt3d)
                    except:
                        pass

            # Cost is based on number of successfully triangulated keypoints
            # More triangulated points = better match
            if len(triangulated_points) >= 3:
                # Calculate consistency metric (inverse of number of points)
                # We want MORE points to have LOWER cost
                cost_matrix[i, j] = 1000 - len(triangulated_points) * 50
            else:
                cost_matrix[i, j] = 1e9

    # Hungarian algorithm for optimal matching
    row_ind, col_ind = linear_sum_assignment(cost_matrix)

    matches = []
    for i, j in zip(row_ind, col_ind):
        if cost_matrix[i, j] < 1e8:  # Valid match
            matches.append((i, j))

    return matches


def triangulate_keypoints(pose1, pose2, intrinsic1, intrinsic2, R2, T2):
    """
    Triangulate all keypoints from matched pose detections.

    Args:
        pose1, pose2: Pose detections with 'keypoints' field
        intrinsic1, intrinsic2: Camera calibrations
        R2, T2: Camera 2 pose relative to camera 1

    Returns:
        dict with:
            - 'keypoints_3d': np.array(17, 3) - 3D positions (X, Y, Z) in mm
            - 'keypoints_conf': np.array(17,) - confidence for each 3D keypoint
            - 'bbox': original bbox from pose1
    """
    K1 = intrinsic1['camera_matrix']
    D1 = intrinsic1['dist_coeffs']
    K2 = intrinsic2['camera_matrix']
    D2 = intrinsic2['dist_coeffs']

    kpts1 = pose1['keypoints']  # (17, 3)
    kpts2 = pose2['keypoints']

    keypoints_3d = np.zeros((17, 3))
    keypoints_conf = np.zeros(17)

    for k in range(17):
        conf1 = kpts1[k, 2]
        conf2 = kpts2[k, 2]

        # Only triangulate if visible in both views
        if conf1 > 0.3 and conf2 > 0.3:
            pt1 = (kpts1[k, 0], kpts1[k, 1])
            pt2 = (kpts2[k, 0], kpts2[k, 1])

            try:
                pt3d = triangulate_point(pt1, pt2, K1, D1, K2, D2, R2, T2)

                # Only accept if in front of cameras
                if pt3d[2] > 0:
                    keypoints_3d[k] = pt3d
                    keypoints_conf[k] = min(conf1, conf2)  # Use minimum confidence
            except:
                pass

    return {
        'keypoints_3d': keypoints_3d,
        'keypoints_conf': keypoints_conf,
        'bbox': pose1['bbox']
    }


def draw_skeleton_2d(frame, keypoints, conf_threshold=0.3, color=(0, 255, 0)):
    """
    Draw 2D skeleton on frame.

    Args:
        frame: Image frame
        keypoints: np.array(17, 3) - x, y, confidence
        conf_threshold: Minimum confidence to draw
        color: Line/point color
    """
    # Draw keypoints
    for i, (x, y, conf) in enumerate(keypoints):
        if conf > conf_threshold:
            cv2.circle(frame, (int(x), int(y)), 4, color, -1)

    # Draw skeleton connections
    for start_idx, end_idx in SKELETON_CONNECTIONS:
        if keypoints[start_idx, 2] > conf_threshold and keypoints[end_idx, 2] > conf_threshold:
            start_pt = (int(keypoints[start_idx, 0]), int(keypoints[start_idx, 1]))
            end_pt = (int(keypoints[end_idx, 0]), int(keypoints[end_idx, 1]))
            cv2.line(frame, start_pt, end_pt, color, 2)

    return frame


def visualize_3d_skeleton(skeleton_3d, camera_poses=None, title="3D Skeleton"):
    """
    Visualize 3D skeleton.

    Args:
        skeleton_3d: dict or list of dicts with 'keypoints_3d' and 'keypoints_conf'
        camera_poses: List of (camera_id, R, T) tuples
        title: Plot title
    """
    if isinstance(skeleton_3d, dict):
        skeleton_3d = [skeleton_3d]

    fig = plt.figure(figsize=(14, 10))
    ax = fig.add_subplot(111, projection='3d')

    colors = ['red', 'green', 'blue', 'cyan', 'magenta', 'yellow']

    # Plot skeletons
    for person_idx, skeleton in enumerate(skeleton_3d):
        keypoints_3d = skeleton['keypoints_3d']
        keypoints_conf = skeleton['keypoints_conf']
        color = colors[person_idx % len(colors)]

        # Draw keypoints
        for k in range(17):
            if keypoints_conf[k] > 0.3:
                pt = keypoints_3d[k]
                ax.scatter(pt[0], pt[1], pt[2], c=color, marker='o', s=50)

        # Draw skeleton connections
        for start_idx, end_idx in SKELETON_CONNECTIONS:
            if keypoints_conf[start_idx] > 0.3 and keypoints_conf[end_idx] > 0.3:
                start_pt = keypoints_3d[start_idx]
                end_pt = keypoints_3d[end_idx]
                ax.plot3D([start_pt[0], end_pt[0]],
                         [start_pt[1], end_pt[1]],
                         [start_pt[2], end_pt[2]],
                         c=color, linewidth=2)

    # Plot cameras
    if camera_poses:
        for cam_id, R, T in camera_poses:
            cam_pos = -R.T @ T.ravel()
            ax.scatter(cam_pos[0], cam_pos[1], cam_pos[2],
                      c='black', marker='^', s=300,
                      label=f'Camera {cam_id}')

    ax.set_xlabel('X (mm)')
    ax.set_ylabel('Y (mm)')
    ax.set_zlabel('Z (mm)')
    ax.set_title(title)
    ax.legend()

    # Equal aspect ratio
    max_range = 2000
    ax.set_xlim([-max_range, max_range])
    ax.set_ylim([-max_range, max_range])
    ax.set_zlim([0, max_range])

    plt.tight_layout()
    plt.show()


# ============================================================================
# 3D BOUNDING BOX RECONSTRUCTION
# ============================================================================

def create_3d_bbox_from_stereo(detection1, detection2,
                               intrinsic1, intrinsic2,
                               R2, T2):
    """
    Create 3D bounding box from 2D detections in two views.

    Args:
        detection1: (x1, y1, x2, y2, conf, class_id) from camera 1
        detection2: (x1, y1, x2, y2, conf, class_id) from camera 2
        intrinsic1, intrinsic2: Camera calibrations
        R2, T2: Camera 2 pose

    Returns:
        dict with 'corners_3d' (8x3 array), 'center_3d' (3,), 'size_3d' (3,)
    """
    K1 = intrinsic1['camera_matrix']
    D1 = intrinsic1['dist_coeffs']
    K2 = intrinsic2['camera_matrix']
    D2 = intrinsic2['dist_coeffs']

    # Get 2D bbox corners
    corners1 = bbox_corners(detection1[:4])
    corners2 = bbox_corners(detection2[:4])

    # Also get center and bottom
    center1 = bbox_center(detection1[:4])
    center2 = bbox_center(detection2[:4])
    bottom1 = bbox_bottom_center(detection1[:4])
    bottom2 = bbox_bottom_center(detection2[:4])

    # Combine all correspondence points
    points_2d_1 = corners1 + [center1, bottom1]
    points_2d_2 = corners2 + [center2, bottom2]

    # Triangulate all points
    points_3d = []
    for p1, p2 in zip(points_2d_1, points_2d_2):
        try:
            point3d = triangulate_point(p1, p2, K1, D1, K2, D2, R2, T2)
            points_3d.append(point3d)
        except:
            pass

    if len(points_3d) < 4:
        raise ValueError("Not enough triangulated points for 3D bbox")

    points_3d = np.array(points_3d)

    # Estimate 3D bounding box from point cloud
    min_corner = points_3d.min(axis=0)
    max_corner = points_3d.max(axis=0)
    center_3d = (min_corner + max_corner) / 2
    size_3d = max_corner - min_corner

    # 8 corners of 3D bbox (axis-aligned)
    corners_3d = np.array([
        [min_corner[0], min_corner[1], min_corner[2]],
        [max_corner[0], min_corner[1], min_corner[2]],
        [max_corner[0], max_corner[1], min_corner[2]],
        [min_corner[0], max_corner[1], min_corner[2]],
        [min_corner[0], min_corner[1], max_corner[2]],
        [max_corner[0], min_corner[1], max_corner[2]],
        [max_corner[0], max_corner[1], max_corner[2]],
        [min_corner[0], max_corner[1], max_corner[2]],
    ])

    return {
        'corners_3d': corners_3d,
        'center_3d': center_3d,
        'size_3d': size_3d,
        'class_id': int(detection1[5]) if len(detection1) > 5 else 0
    }


# ============================================================================
# VISUALIZATION
# ============================================================================

def visualize_3d_scene(objects_3d, camera_poses=None, title="3D Scene Reconstruction"):
    """
    Visualize 3D objects and camera positions.

    Args:
        objects_3d: List of dicts with 'center_3d', 'corners_3d', 'class_id'
        camera_poses: List of (camera_id, R, T) tuples
        title: Plot title
    """
    fig = plt.figure(figsize=(14, 10))
    ax = fig.add_subplot(111, projection='3d')

    colors = ['red', 'green', 'blue', 'cyan', 'magenta', 'yellow', 'orange', 'purple']

    # Plot objects
    for idx, obj in enumerate(objects_3d):
        center = obj['center_3d']
        corners = obj.get('corners_3d')
        class_id = obj.get('class_id', 0)
        color = colors[idx % len(colors)]

        # Plot center
        ax.scatter(center[0], center[1], center[2],
                  c=color, marker='o', s=200,
                  label=f'Object {idx} (class {class_id})')

        # Plot 3D bbox if available
        if corners is not None:
            # Draw edges of bbox
            edges = [
                [0, 1], [1, 2], [2, 3], [3, 0],  # bottom face
                [4, 5], [5, 6], [6, 7], [7, 4],  # top face
                [0, 4], [1, 5], [2, 6], [3, 7]   # vertical edges
            ]

            for edge in edges:
                points = corners[edge]
                ax.plot3D(points[:, 0], points[:, 1], points[:, 2],
                         c=color, linewidth=2)

            # Draw faces (semi-transparent)
            faces = [
                [corners[0], corners[1], corners[2], corners[3]],  # bottom
                [corners[4], corners[5], corners[6], corners[7]],  # top
                [corners[0], corners[1], corners[5], corners[4]],  # front
                [corners[2], corners[3], corners[7], corners[6]],  # back
                [corners[0], corners[3], corners[7], corners[4]],  # left
                [corners[1], corners[2], corners[6], corners[5]],  # right
            ]

            face_collection = Poly3DCollection(faces, alpha=0.15,
                                              facecolor=color,
                                              edgecolor='none')
            ax.add_collection3d(face_collection)

    # Plot cameras
    if camera_poses:
        for cam_id, R, T in camera_poses:
            # Camera position
            cam_pos = -R.T @ T.ravel()
            ax.scatter(cam_pos[0], cam_pos[1], cam_pos[2],
                      c='black', marker='^', s=300,
                      label=f'Camera {cam_id}')

            # Camera coordinate axes
            axis_length = 300  # mm
            axes = np.array([[axis_length, 0, 0],
                            [0, axis_length, 0],
                            [0, 0, axis_length]])

            # Transform to world coords
            axes_world = (R.T @ axes.T).T

            # Draw axes
            ax.plot([cam_pos[0], cam_pos[0] + axes_world[0, 0]],
                   [cam_pos[1], cam_pos[1] + axes_world[0, 1]],
                   [cam_pos[2], cam_pos[2] + axes_world[0, 2]], 'r-', linewidth=2)
            ax.plot([cam_pos[0], cam_pos[0] + axes_world[1, 0]],
                   [cam_pos[1], cam_pos[1] + axes_world[1, 1]],
                   [cam_pos[2], cam_pos[2] + axes_world[1, 2]], 'g-', linewidth=2)
            ax.plot([cam_pos[0], cam_pos[0] + axes_world[2, 0]],
                   [cam_pos[1], cam_pos[1] + axes_world[2, 1]],
                   [cam_pos[2], cam_pos[2] + axes_world[2, 2]], 'b-', linewidth=2)

    ax.set_xlabel('X (mm)')
    ax.set_ylabel('Y (mm)')
    ax.set_zlabel('Z (mm)')
    ax.set_title(title)
    ax.legend()

    # Equal aspect ratio
    max_range = 2000  # mm
    ax.set_xlim([-max_range, max_range])
    ax.set_ylim([-max_range, max_range])
    ax.set_zlim([0, max_range])

    plt.tight_layout()
    plt.show()


def draw_detection_2d(frame, detection, color=(0, 255, 0), label=None):
    """Draw 2D detection on frame."""
    x1, y1, x2, y2 = map(int, detection[:4])
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

    if label:
        cv2.putText(frame, label, (x1, y1 - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

    return frame


# ============================================================================
# DEMO AND EXAMPLES
# ============================================================================

def demo_triangulation():
    """Demo: Simple triangulation of a point between two cameras."""
    print("\n" + "="*60)
    print("DEMO: Basic Triangulation")
    print("="*60)

    # Load calibration for cameras 0 and 1
    try:
        intrinsic1 = load_intrinsic_calibration(0)
        intrinsic2 = load_intrinsic_calibration(1)
        extrinsic = load_extrinsic_calibration([0, 1])
    except FileNotFoundError as e:
        print(f"\nError: {e}")
        print("Please run calibration first!")
        return

    # Get camera 2 pose
    R2, T2 = get_camera_pose(1, [0, 1], extrinsic)

    # Example: Corresponding points in two views (manually specified for demo)
    # These would come from YOLO detections in practice
    point1 = (640, 480)  # Center of 1280x720 image
    point2 = (640, 480)  # Corresponding point in camera 2

    print(f"\n2D point in camera 0: {point1}")
    print(f"2D point in camera 1: {point2}")

    # Triangulate
    point3d = triangulate_point(
        point1, point2,
        intrinsic1['camera_matrix'], intrinsic1['dist_coeffs'],
        intrinsic2['camera_matrix'], intrinsic2['dist_coeffs'],
        R2, T2
    )

    print(f"\nTriangulated 3D position: {point3d}")
    print(f"Distance from camera 0: {np.linalg.norm(point3d):.2f} mm")

    # Visualize
    objects_3d = [{
        'center_3d': point3d,
        'corners_3d': None,
        'class_id': 0
    }]

    camera_poses = [
        (0, np.eye(3), np.zeros((3, 1))),
        (1, R2, T2)
    ]

    visualize_3d_scene(objects_3d, camera_poses,
                      title="Triangulation Demo")


def demo_ground_plane():
    """Demo: Project detections to ground plane."""
    print("\n" + "="*60)
    print("DEMO: Ground Plane Projection")
    print("="*60)

    try:
        intrinsic1 = load_intrinsic_calibration(0)
        intrinsic2 = load_intrinsic_calibration(1)
        extrinsic = load_extrinsic_calibration([0, 1])
    except FileNotFoundError as e:
        print(f"\nError: {e}")
        return

    R1, T1 = get_camera_pose(0, [0, 1], extrinsic)
    R2, T2 = get_camera_pose(1, [0, 1], extrinsic)

    # Example detections (feet positions)
    foot1 = (640, 700)  # Bottom center of bbox
    foot2 = (600, 680)

    # Project to ground plane (Z=0)
    try:
        pos3d_1 = project_point_to_ground_plane(
            foot1,
            intrinsic1['camera_matrix'],
            intrinsic1['dist_coeffs'],
            R1, T1,
            ground_z=0
        )

        pos3d_2 = project_point_to_ground_plane(
            foot2,
            intrinsic2['camera_matrix'],
            intrinsic2['dist_coeffs'],
            R2, T2,
            ground_z=0
        )

        print(f"\n3D position from camera 0: {pos3d_1}")
        print(f"3D position from camera 1: {pos3d_2}")
        print(f"Difference: {np.linalg.norm(pos3d_1 - pos3d_2):.2f} mm")

        # Average position
        avg_pos = (pos3d_1 + pos3d_2) / 2
        print(f"Average position: {avg_pos}")

        # Visualize
        objects_3d = [{
            'center_3d': avg_pos,
            'corners_3d': None,
            'class_id': 0
        }]

        camera_poses = [(0, R1, T1), (1, R2, T2)]
        visualize_3d_scene(objects_3d, camera_poses,
                          title="Ground Plane Projection Demo")

    except Exception as e:
        print(f"Error: {e}")


def demo_bbox_3d():
    """Demo: Full 3D bounding box reconstruction."""
    print("\n" + "="*60)
    print("DEMO: 3D Bounding Box Reconstruction")
    print("="*60)

    try:
        intrinsic1 = load_intrinsic_calibration(0)
        intrinsic2 = load_intrinsic_calibration(1)
        extrinsic = load_extrinsic_calibration([0, 1])
    except FileNotFoundError as e:
        print(f"\nError: {e}")
        return

    R2, T2 = get_camera_pose(1, [0, 1], extrinsic)

    # Example YOLO detections (x1, y1, x2, y2, conf, class_id)
    detection1 = (400, 200, 600, 600, 0.95, 0)  # Person in camera 0
    detection2 = (350, 180, 550, 580, 0.93, 0)  # Same person in camera 1

    print("\nCamera 0 detection:", detection1[:4])
    print("Camera 1 detection:", detection2[:4])

    # Create 3D bbox
    try:
        bbox_3d = create_3d_bbox_from_stereo(
            detection1, detection2,
            intrinsic1, intrinsic2,
            R2, T2
        )

        print(f"\n3D center: {bbox_3d['center_3d']}")
        print(f"3D size (WxHxD): {bbox_3d['size_3d']} mm")
        print(f"Class ID: {bbox_3d['class_id']}")

        # Visualize
        camera_poses = [
            (0, np.eye(3), np.zeros((3, 1))),
            (1, R2, T2)
        ]

        visualize_3d_scene([bbox_3d], camera_poses,
                          title="3D Bounding Box Demo")

    except Exception as e:
        print(f"Error creating 3D bbox: {e}")


def demo_multi_object():
    """Demo: Multiple objects with matching."""
    print("\n" + "="*60)
    print("DEMO: Multi-Object Matching and 3D Reconstruction")
    print("="*60)

    try:
        intrinsic1 = load_intrinsic_calibration(0)
        intrinsic2 = load_intrinsic_calibration(1)
        extrinsic = load_extrinsic_calibration([0, 1])
    except FileNotFoundError as e:
        print(f"\nError: {e}")
        return

    R2, T2 = get_camera_pose(1, [0, 1], extrinsic)

    # Example: Multiple YOLO detections
    detections_cam1 = [
        (300, 150, 450, 550, 0.95, 0),  # Person 1
        (700, 200, 850, 600, 0.88, 0),  # Person 2
    ]

    detections_cam2 = [
        (250, 140, 400, 530, 0.93, 0),  # Person 1
        (650, 190, 800, 580, 0.85, 0),  # Person 2
    ]

    print(f"\nCamera 0: {len(detections_cam1)} detections")
    print(f"Camera 1: {len(detections_cam2)} detections")

    # Match detections
    matches = match_detections_across_views(
        detections_cam1, detections_cam2,
        intrinsic1, intrinsic2,
        R2, T2
    )

    print(f"\nFound {len(matches)} matches")

    # Create 3D bboxes for matched objects
    objects_3d = []
    for i, j in matches:
        try:
            bbox_3d = create_3d_bbox_from_stereo(
                detections_cam1[i], detections_cam2[j],
                intrinsic1, intrinsic2,
                R2, T2
            )
            objects_3d.append(bbox_3d)
            print(f"\nMatch {len(objects_3d)}:")
            print(f"  Camera 0 detection {i} <-> Camera 1 detection {j}")
            print(f"  3D position: {bbox_3d['center_3d']}")
            print(f"  3D size: {bbox_3d['size_3d']} mm")
        except Exception as e:
            print(f"Failed to create 3D bbox for match {i}-{j}: {e}")

    # Visualize
    if objects_3d:
        camera_poses = [
            (0, np.eye(3), np.zeros((3, 1))),
            (1, R2, T2)
        ]
        visualize_3d_scene(objects_3d, camera_poses,
                          title="Multi-Object 3D Reconstruction")


# ============================================================================
# MAIN
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Multi-view 3D reconstruction from YOLO detections"
    )
    parser.add_argument("--demo", type=str,
                       choices=['triangulation', 'ground_plane', 'bbox_3d', 'multi_object'],
                       help="Run demonstration")
    parser.add_argument("--cameras", type=int, nargs='+',
                       help="Camera IDs for live reconstruction")
    parser.add_argument("--live", action='store_true',
                       help="Run live reconstruction (requires --cameras)")
    parser.add_argument("--calib-dir", type=str, default="calibration_data",
                       help="Calibration data directory")

    args = parser.parse_args()

    if args.demo:
        if args.demo == 'triangulation':
            demo_triangulation()
        elif args.demo == 'ground_plane':
            demo_ground_plane()
        elif args.demo == 'bbox_3d':
            demo_bbox_3d()
        elif args.demo == 'multi_object':
            demo_multi_object()
    elif args.live and args.cameras:
        print("Live reconstruction mode not yet implemented.")
        print("This would:")
        print("  1. Open camera streams")
        print("  2. Run YOLO inference on each frame")
        print("  3. Match detections across views")
        print("  4. Reconstruct 3D positions in real-time")
        print("\nFor now, use the demo modes to test the reconstruction pipeline.")
    else:
        parser.print_help()
        print("\n" + "="*60)
        print("QUICK START")
        print("="*60)
        print("\nTry these demos:")
        print("  python reconstruct_3d.py --demo triangulation")
        print("  python reconstruct_3d.py --demo bbox_3d")
        print("  python reconstruct_3d.py --demo multi_object")
        print("\nMake sure you have run calibration first:")
        print("  python calibrate_intrinsic.py 0")
        print("  python calibrate_intrinsic.py 1")
        print("  python calibrate_extrinsic.py 0 1")


if __name__ == "__main__":
    main()
