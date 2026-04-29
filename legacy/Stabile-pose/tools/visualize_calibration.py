#!/usr/bin/env python3
"""
Calibration Visualization Tool
Visualize calibration results including undistorted images and camera positions.
"""

import cv2
import numpy as np
import pickle
import os
import sys
import argparse
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D


def load_calibration_data(camera_ids, calib_dir="calibration_data"):
    """Load all calibration data for given cameras."""
    intrinsics = []
    extrinsic = None
    temporal = None

    # Load intrinsics
    for cam_id in camera_ids:
        filepath = os.path.join(calib_dir, f"camera_{cam_id}_intrinsic_latest.pkl")
        if os.path.exists(filepath):
            with open(filepath, 'rb') as f:
                intrinsics.append(pickle.load(f))
        else:
            print(f"Warning: No intrinsic calibration found for camera {cam_id}")
            intrinsics.append(None)

    # Load extrinsic
    camera_ids_str = "_".join(map(str, camera_ids))
    extrinsic_file = os.path.join(calib_dir, f"multicam_{camera_ids_str}_extrinsic_latest.pkl")
    if os.path.exists(extrinsic_file):
        with open(extrinsic_file, 'rb') as f:
            extrinsic = pickle.load(f)
    else:
        print(f"Warning: No extrinsic calibration found")

    # Load temporal
    temporal_file = os.path.join(calib_dir, f"multicam_{camera_ids_str}_temporal_latest.pkl")
    if os.path.exists(temporal_file):
        with open(temporal_file, 'rb') as f:
            temporal = pickle.load(f)
    else:
        print(f"Warning: No temporal calibration found")

    return intrinsics, extrinsic, temporal


def show_undistorted_live(camera_ids, intrinsics):
    """Show live undistorted camera feeds."""
    # Open cameras
    caps = []
    for cam_id in camera_ids:
        if sys.platform == "win32":
            cap = cv2.VideoCapture(cam_id, cv2.CAP_DSHOW)
        else:
            cap = cv2.VideoCapture(cam_id)
        if not cap.isOpened():
            print(f"Cannot open camera {cam_id}")
            return
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        caps.append(cap)

    print("Showing undistorted camera feeds. Press 'q' to quit.")

    try:
        while True:
            frames_original = []
            frames_undistorted = []

            for i, cap in enumerate(caps):
                ret, frame = cap.read()
                if not ret:
                    continue

                frames_original.append(frame)

                # Undistort if calibration available
                if intrinsics[i] is not None:
                    K = intrinsics[i]['camera_matrix']
                    D = intrinsics[i]['dist_coeffs']
                    h, w = frame.shape[:2]

                    # Get optimal new camera matrix
                    new_K, roi = cv2.getOptimalNewCameraMatrix(K, D, (w, h), 1, (w, h))

                    # Undistort
                    undistorted = cv2.undistort(frame, K, D, None, new_K)

                    # Draw comparison
                    cv2.putText(undistorted, f"Camera {camera_ids[i]} (Undistorted)",
                               (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

                    frames_undistorted.append(undistorted)
                else:
                    frames_undistorted.append(frame)

                cv2.putText(frames_original[i], f"Camera {camera_ids[i]} (Original)",
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

            # Arrange display
            if len(frames_original) == 1:
                top = frames_original[0]
                bottom = frames_undistorted[0]
            elif len(frames_original) == 2:
                top = np.hstack(frames_original)
                bottom = np.hstack(frames_undistorted)
            else:  # 3 cameras
                blank = np.zeros_like(frames_original[0])
                top = np.hstack([frames_original[0], frames_original[1]])
                bottom_row1 = np.hstack([frames_original[2], blank])
                top2 = np.hstack([frames_undistorted[0], frames_undistorted[1]])
                bottom_row2 = np.hstack([frames_undistorted[2], blank])

                top = np.vstack([top, bottom_row1])
                bottom = np.vstack([top2, bottom_row2])

            # Resize for display
            scale = 0.5
            top = cv2.resize(top, None, fx=scale, fy=scale)
            bottom = cv2.resize(bottom, None, fx=scale, fy=scale)

            display = np.vstack([top, bottom])

            cv2.imshow('Original vs Undistorted', display)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    finally:
        for cap in caps:
            cap.release()
        cv2.destroyAllWindows()


def visualize_camera_setup(camera_ids, extrinsic):
    """Visualize 3D camera positions and orientations."""
    if extrinsic is None:
        print("No extrinsic calibration data available")
        return

    fig = plt.figure(figsize=(12, 9))
    ax = fig.add_subplot(111, projection='3d')

    # Camera 0 is at origin
    positions = {camera_ids[0]: np.array([0, 0, 0])}
    orientations = {camera_ids[0]: np.eye(3)}

    # Calculate positions of other cameras relative to camera 0
    extrinsic_params = extrinsic['extrinsic_params']

    # For camera 1
    if len(camera_ids) >= 2:
        pair_key = f"cam{camera_ids[0]}_to_cam{camera_ids[1]}"
        if pair_key in extrinsic_params:
            R = extrinsic_params[pair_key]['rotation_matrix']
            T = extrinsic_params[pair_key]['translation'].ravel()
            positions[camera_ids[1]] = T
            orientations[camera_ids[1]] = R

    # For camera 2
    if len(camera_ids) >= 3:
        pair_key = f"cam{camera_ids[0]}_to_cam{camera_ids[2]}"
        if pair_key in extrinsic_params:
            R = extrinsic_params[pair_key]['rotation_matrix']
            T = extrinsic_params[pair_key]['translation'].ravel()
            positions[camera_ids[2]] = T
            orientations[camera_ids[2]] = R

    # Draw cameras
    colors = ['r', 'g', 'b']
    arrow_length = 50  # mm

    for i, cam_id in enumerate(camera_ids):
        if cam_id not in positions:
            continue

        pos = positions[cam_id]
        R = orientations[cam_id]

        # Draw camera position
        ax.scatter(pos[0], pos[1], pos[2], c=colors[i], marker='o', s=200,
                  label=f'Camera {cam_id}')

        # Draw camera orientation (coordinate axes)
        # X-axis (right)
        x_axis = R @ np.array([arrow_length, 0, 0])
        ax.plot([pos[0], pos[0] + x_axis[0]],
               [pos[1], pos[1] + x_axis[1]],
               [pos[2], pos[2] + x_axis[2]], 'r-', linewidth=2)

        # Y-axis (down)
        y_axis = R @ np.array([0, arrow_length, 0])
        ax.plot([pos[0], pos[0] + y_axis[0]],
               [pos[1], pos[1] + y_axis[1]],
               [pos[2], pos[2] + y_axis[2]], 'g-', linewidth=2)

        # Z-axis (forward - optical axis)
        z_axis = R @ np.array([0, 0, arrow_length])
        ax.plot([pos[0], pos[0] + z_axis[0]],
               [pos[1], pos[1] + z_axis[1]],
               [pos[2], pos[2] + z_axis[2]], 'b-', linewidth=2)

        # Label camera
        ax.text(pos[0], pos[1], pos[2] + 20, f'Cam {cam_id}',
               fontsize=12, fontweight='bold')

    # Draw lines between cameras
    for i in range(len(camera_ids)):
        for j in range(i + 1, len(camera_ids)):
            if camera_ids[i] in positions and camera_ids[j] in positions:
                pos1 = positions[camera_ids[i]]
                pos2 = positions[camera_ids[j]]
                ax.plot([pos1[0], pos2[0]],
                       [pos1[1], pos2[1]],
                       [pos1[2], pos2[2]], 'k--', linewidth=1, alpha=0.5)

                # Calculate distance
                distance = np.linalg.norm(pos2 - pos1)
                mid = (pos1 + pos2) / 2
                ax.text(mid[0], mid[1], mid[2], f'{distance:.1f}mm',
                       fontsize=9, ha='center')

    ax.set_xlabel('X (mm)')
    ax.set_ylabel('Y (mm)')
    ax.set_zlabel('Z (mm)')
    ax.set_title('Multi-Camera Setup Visualization')
    ax.legend()

    # Equal aspect ratio
    max_range = max([np.max(np.abs(list(positions.values())))] + [100])
    ax.set_xlim([-max_range, max_range])
    ax.set_ylim([-max_range, max_range])
    ax.set_zlim([-max_range, max_range])

    plt.tight_layout()
    plt.show()


def print_calibration_summary(camera_ids, intrinsics, extrinsic, temporal):
    """Print calibration summary."""
    print("\n" + "=" * 60)
    print("CALIBRATION SUMMARY")
    print("=" * 60)

    # Intrinsic summary
    print("\nINTRINSIC CALIBRATION:")
    for i, cam_id in enumerate(camera_ids):
        if intrinsics[i] is not None:
            error = intrinsics[i]['reprojection_error']
            quality = "Excellent" if error < 0.5 else "Good" if error < 1.0 else "Needs Improvement"
            print(f"\n  Camera {cam_id}:")
            print(f"    Reprojection Error: {error:.4f} pixels ({quality})")
            print(f"    Image Size: {intrinsics[i]['image_size']}")
            print(f"    Focal Length (fx, fy): ({intrinsics[i]['camera_matrix'][0, 0]:.2f}, "
                  f"{intrinsics[i]['camera_matrix'][1, 1]:.2f}) pixels")
        else:
            print(f"\n  Camera {cam_id}: Not calibrated")

    # Extrinsic summary
    if extrinsic is not None:
        print("\nEXTRINSIC CALIBRATION:")
        extrinsic_params = extrinsic['extrinsic_params']
        for pair_key, params in extrinsic_params.items():
            error = params['rms_error']
            quality = "Excellent" if error < 0.5 else "Good" if error < 1.0 else "Needs Improvement"
            distance = np.linalg.norm(params['translation'])
            print(f"\n  {pair_key}:")
            print(f"    RMS Error: {error:.4f} pixels ({quality})")
            print(f"    Distance: {distance:.2f} mm")
            print(f"    Translation: [{params['translation'][0, 0]:.2f}, "
                  f"{params['translation'][1, 0]:.2f}, {params['translation'][2, 0]:.2f}] mm")
    else:
        print("\nEXTRINSIC CALIBRATION: Not available")

    # Temporal summary
    if temporal is not None:
        print("\nTEMPORAL CALIBRATION:")
        for pair_key, offset in temporal['mean_offsets'].items():
            std = temporal['std_offsets'][pair_key]
            quality = "Excellent" if std < 1.0 else "Good" if std < 3.0 else "Needs Improvement"
            print(f"\n  {pair_key}:")
            print(f"    Mean Offset: {offset:.3f} ± {std:.3f} ms ({quality})")
            if abs(offset) > 1.0:
                print(f"    WARNING: Large offset detected!")
    else:
        print("\nTEMPORAL CALIBRATION: Not available")

    print("\n" + "=" * 60)


def main():
    parser = argparse.ArgumentParser(description="Visualize calibration results")
    parser.add_argument("camera_ids", type=int, nargs='+',
                       help="Camera device indices (e.g., 0 1 2)")
    parser.add_argument("--calib-dir", type=str, default="calibration_data",
                       help="Directory containing calibration files")
    parser.add_argument("--show-undistorted", action='store_true',
                       help="Show live undistorted camera feeds")
    parser.add_argument("--show-3d", action='store_true',
                       help="Show 3D visualization of camera setup")
    parser.add_argument("--summary", action='store_true',
                       help="Print calibration summary")

    args = parser.parse_args()

    # Load calibration data
    intrinsics, extrinsic, temporal = load_calibration_data(
        args.camera_ids, args.calib_dir
    )

    # If no options specified, show summary by default
    if not any([args.show_undistorted, args.show_3d, args.summary]):
        args.summary = True

    # Print summary
    if args.summary:
        print_calibration_summary(args.camera_ids, intrinsics, extrinsic, temporal)

    # Show undistorted feeds
    if args.show_undistorted:
        show_undistorted_live(args.camera_ids, intrinsics)

    # Show 3D visualization
    if args.show_3d:
        visualize_camera_setup(args.camera_ids, extrinsic)


if __name__ == "__main__":
    main()
