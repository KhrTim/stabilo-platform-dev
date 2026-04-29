#!/usr/bin/env python3
"""
Convert MPI-INF-3DHP calibration to our calibration format.

The MPI dataset includes camera.calibration files with intrinsic and extrinsic
parameters for all 14 cameras. This script converts them to the pickle/JSON
format used by our system.

Usage:
    python tools/convert_mpi_calibration.py \
        --input test/datasets/mpi_inf_3dhp/S1/Seq1/camera.calibration \
        --output-dir calibration_data \
        --cameras 0 1

This creates:
    - calibration_data/camera_0_intrinsic_latest.pkl
    - calibration_data/camera_1_intrinsic_latest.pkl
    - calibration_data/multicam_0_1_extrinsic_latest.pkl
    - calibration.json (for C++)
"""

import argparse
import numpy as np
import pickle
import json
from pathlib import Path
from datetime import datetime


def parse_mpi_calibration(filepath):
    """
    Parse MPI-INF-3DHP camera.calibration file.

    Returns:
        dict: {camera_id: {'intrinsic': 4x4, 'extrinsic': 4x4, 'size': (w, h)}}
    """
    cameras = {}
    current_camera = None

    with open(filepath, 'r') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            parts = line.split()
            if not parts:
                continue

            key = parts[0]

            if key == 'name':
                current_camera = int(parts[1])
                cameras[current_camera] = {}

            elif key == 'size' and current_camera is not None:
                width, height = int(parts[1]), int(parts[2])
                cameras[current_camera]['size'] = (width, height)

            elif key == 'intrinsic' and current_camera is not None:
                values = [float(x) for x in parts[1:]]
                intrinsic = np.array(values).reshape(4, 4)
                cameras[current_camera]['intrinsic'] = intrinsic

            elif key == 'extrinsic' and current_camera is not None:
                values = [float(x) for x in parts[1:]]
                extrinsic = np.array(values).reshape(4, 4)
                cameras[current_camera]['extrinsic'] = extrinsic

    return cameras


def mpi_intrinsic_to_opencv(intrinsic_4x4, image_size):
    """
    Convert MPI 4x4 intrinsic matrix to OpenCV 3x3 camera matrix.

    MPI format (4x4):
        [fx  0  cx  0]
        [0  fy  cy  0]
        [0   0   1  0]
        [0   0   0  1]

    OpenCV format (3x3):
        [fx  0  cx]
        [0  fy  cy]
        [0   0   1]
    """
    K = np.array([
        [intrinsic_4x4[0, 0], 0, intrinsic_4x4[0, 2]],
        [0, intrinsic_4x4[1, 1], intrinsic_4x4[1, 2]],
        [0, 0, 1]
    ], dtype=np.float64)

    # No distortion in MPI dataset
    dist_coeffs = np.zeros(5, dtype=np.float64)

    return K, dist_coeffs


def compute_relative_extrinsic(extrinsic_ref, extrinsic_cam):
    """
    Compute relative extrinsic between two cameras.

    Args:
        extrinsic_ref: 4x4 world-to-camera transform for reference camera
        extrinsic_cam: 4x4 world-to-camera transform for target camera

    Returns:
        R: 3x3 rotation matrix
        T: 3x1 translation vector (in mm)
    """
    # Invert reference camera to get camera-to-world
    ref_inv = np.linalg.inv(extrinsic_ref)

    # Compose: world -> ref_camera -> world -> target_camera
    relative = extrinsic_cam @ ref_inv

    # Extract rotation and translation
    R = relative[:3, :3]
    T = relative[:3, 3:4]

    return R, T


def create_intrinsic_calibration(camera_id, K, dist_coeffs, image_size, timestamp):
    """Create intrinsic calibration dict in our format."""
    return {
        'camera_id': camera_id,
        'camera_matrix': K,
        'dist_coeffs': dist_coeffs,
        'image_size': image_size,
        'reprojection_error': 0.0,  # MPI data is ground truth
        'squares_x': 0,
        'squares_y': 0,
        'square_length': 0.0,
        'marker_length': 0.0,
        'timestamp': timestamp
    }


def create_extrinsic_calibration(camera_ids, mpi_cameras, timestamp):
    """Create extrinsic calibration dict in our format."""
    extrinsic_params = {}

    # Use first camera as reference (world origin)
    ref_id = camera_ids[0]
    ref_extrinsic = mpi_cameras[ref_id]['extrinsic']

    for i in range(len(camera_ids)):
        for j in range(i + 1, len(camera_ids)):
            cam_id1 = camera_ids[i]
            cam_id2 = camera_ids[j]

            cam_extrinsic = mpi_cameras[cam_id2]['extrinsic']
            R, T = compute_relative_extrinsic(ref_extrinsic, cam_extrinsic)

            # Convert to Rodrigues vector
            R_vec, _ = cv2.Rodrigues(R)

            key = f'cam{cam_id1}_to_cam{cam_id2}'
            extrinsic_params[key] = {
                'rotation_matrix': R,
                'rotation_vector': R_vec,
                'translation': T,
                'essential_matrix': np.eye(3),  # Placeholder
                'fundamental_matrix': np.eye(3),  # Placeholder
                'rms_error': 0.0,  # Ground truth
                'camera1_id': cam_id1,
                'camera2_id': cam_id2
            }

    return {
        'camera_ids': camera_ids,
        'extrinsic_params': extrinsic_params,
        'num_captures': 0,
        'timestamp': timestamp
    }


def convert_to_json(intrinsics, extrinsic, output_path):
    """Convert calibration to JSON format for C++."""
    data = {
        'cameras': [],
        'extrinsic': []
    }

    # Add intrinsic parameters
    for intrinsic in intrinsics:
        cam_data = {
            'id': int(intrinsic['camera_id']),
            'camera_matrix': intrinsic['camera_matrix'].tolist(),
            'dist_coeffs': intrinsic['dist_coeffs'].tolist(),
            'image_size': list(intrinsic['image_size'])
        }
        data['cameras'].append(cam_data)

    # Add extrinsic parameters
    for key, params in extrinsic['extrinsic_params'].items():
        # Flatten translation from 3x1 to flat list [x, y, z]
        translation = params['translation'].flatten().tolist()

        ext_data = {
            'key': key,
            'rotation_matrix': params['rotation_matrix'].tolist(),
            'translation': translation,
            'camera1_id': int(params['camera1_id']),
            'camera2_id': int(params['camera2_id'])
        }
        data['extrinsic'].append(ext_data)

    with open(output_path, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"Saved JSON calibration to {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description='Convert MPI-INF-3DHP calibration to our format'
    )
    parser.add_argument('--input', required=True,
                       help='Path to MPI camera.calibration file')
    parser.add_argument('--output-dir', default='calibration_data',
                       help='Output directory for calibration files')
    parser.add_argument('--cameras', nargs='+', type=int, required=True,
                       help='Camera IDs to extract (e.g., 5 8 for views 5 and 8)')
    parser.add_argument('--remap', nargs='+', type=int, default=None,
                       help='Remap camera IDs (e.g., --cameras 5 8 --remap 0 1)')

    args = parser.parse_args()

    # Import cv2 here since it's only needed for Rodrigues
    import cv2
    globals()['cv2'] = cv2

    # Parse MPI calibration
    print(f"Parsing {args.input}...")
    mpi_cameras = parse_mpi_calibration(args.input)
    print(f"Found {len(mpi_cameras)} cameras in MPI file")

    # Validate camera IDs
    for cam_id in args.cameras:
        if cam_id not in mpi_cameras:
            print(f"Error: Camera {cam_id} not found in calibration file")
            return 1

    # Determine output camera IDs
    if args.remap:
        if len(args.remap) != len(args.cameras):
            print("Error: --remap must have same length as --cameras")
            return 1
        camera_map = dict(zip(args.cameras, args.remap))
        output_ids = args.remap
    else:
        camera_map = {cid: cid for cid in args.cameras}
        output_ids = args.cameras

    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    # Convert intrinsics
    intrinsics = []
    for src_id, dst_id in camera_map.items():
        K, dist_coeffs = mpi_intrinsic_to_opencv(
            mpi_cameras[src_id]['intrinsic'],
            mpi_cameras[src_id]['size']
        )

        intrinsic = create_intrinsic_calibration(
            dst_id, K, dist_coeffs,
            mpi_cameras[src_id]['size'],
            timestamp
        )

        # Save pickle
        pkl_path = output_dir / f'camera_{dst_id}_intrinsic_latest.pkl'
        with open(pkl_path, 'wb') as f:
            pickle.dump(intrinsic, f)
        print(f"Saved {pkl_path}")

        intrinsics.append(intrinsic)

    # Convert extrinsics (map source IDs but save with destination IDs)
    src_ids = list(args.cameras)
    dst_ids = list(output_ids)

    # Build extrinsic using source IDs from MPI, but label with destination IDs
    extrinsic_params = {}
    ref_extrinsic = mpi_cameras[src_ids[0]]['extrinsic']

    for i in range(len(src_ids)):
        for j in range(i + 1, len(src_ids)):
            src_id1, src_id2 = src_ids[i], src_ids[j]
            dst_id1, dst_id2 = dst_ids[i], dst_ids[j]

            cam_extrinsic = mpi_cameras[src_id2]['extrinsic']
            R, T = compute_relative_extrinsic(ref_extrinsic, cam_extrinsic)
            R_vec, _ = cv2.Rodrigues(R)

            key = f'cam{dst_id1}_to_cam{dst_id2}'
            extrinsic_params[key] = {
                'rotation_matrix': R,
                'rotation_vector': R_vec,
                'translation': T,
                'essential_matrix': np.eye(3),
                'fundamental_matrix': np.eye(3),
                'rms_error': 0.0,
                'camera1_id': dst_id1,
                'camera2_id': dst_id2
            }

    extrinsic = {
        'camera_ids': dst_ids,
        'extrinsic_params': extrinsic_params,
        'num_captures': 0,
        'timestamp': timestamp
    }

    # Save extrinsic pickle
    cam_str = '_'.join(map(str, sorted(dst_ids)))
    pkl_path = output_dir / f'multicam_{cam_str}_extrinsic_latest.pkl'
    with open(pkl_path, 'wb') as f:
        pickle.dump(extrinsic, f)
    print(f"Saved {pkl_path}")

    # Save JSON for C++
    json_path = Path('calibration.json')
    convert_to_json(intrinsics, extrinsic, json_path)

    print("\nCalibration conversion complete!")
    print(f"Use with: --cameras {' '.join(map(str, dst_ids))}")


if __name__ == '__main__':
    main()
