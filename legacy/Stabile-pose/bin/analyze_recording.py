#!/usr/bin/env python3
"""
Analyze Recorded Pose Data

Loads and analyzes recorded pose data from live_yolo_pose_3d.py sessions.

Usage:
    python analyze_recording.py recording_20231115_143022
"""

import pickle
import json
import numpy as np
from pathlib import Path
import argparse
import cv2


def load_recording(recording_dir):
    """Load recorded session data."""
    recording_dir = Path(recording_dir)

    # Load metadata
    with open(recording_dir / "metadata.json", 'r') as f:
        metadata = json.load(f)

    # Load frame data (pickle has numpy arrays)
    with open(recording_dir / "frame_data.pkl", 'rb') as f:
        frame_data = pickle.load(f)

    return metadata, frame_data


def print_session_summary(metadata, frame_data):
    """Print summary of recording session."""
    print("=" * 60)
    print("RECORDING SESSION SUMMARY")
    print("=" * 60)
    print(f"Recording: {metadata['recording_start']} to {metadata['recording_end']}")
    print(f"Cameras: {metadata['camera_ids']}")
    print(f"Resolution: {metadata['width']}x{metadata['height']}")
    print(f"Z-offset: {metadata['z_offset']}mm")
    print(f"Total frames: {len(frame_data)}")

    # Count detections
    total_2d_detections = 0
    total_3d_reconstructions = 0
    for frame in frame_data:
        for cam in frame['camera_poses']:
            total_2d_detections += len(cam['detections'])
        total_3d_reconstructions += len(frame['reconstructions_3d'])

    print(f"Total 2D detections: {total_2d_detections}")
    print(f"Total 3D reconstructions: {total_3d_reconstructions}")
    print(f"Avg 3D per frame: {total_3d_reconstructions / len(frame_data):.2f}")
    print("=" * 60)


def analyze_keypoint_statistics(frame_data):
    """Analyze 3D keypoint statistics across all frames."""
    print("\n" + "=" * 60)
    print("3D KEYPOINT STATISTICS")
    print("=" * 60)

    # Collect all 3D keypoints
    all_keypoints = []
    keypoint_names = [
        'nose', 'left_eye', 'right_eye', 'left_ear', 'right_ear',
        'left_shoulder', 'right_shoulder', 'left_elbow', 'right_elbow',
        'left_wrist', 'right_wrist', 'left_hip', 'right_hip',
        'left_knee', 'right_knee', 'left_ankle', 'right_ankle'
    ]

    keypoint_positions = {name: [] for name in keypoint_names}

    for frame in frame_data:
        for recon in frame['reconstructions_3d']:
            keypoints_3d = recon['keypoints_3d']  # (17, 3)
            keypoints_conf = recon['keypoints_conf']  # (17,)

            for i, (kp, conf) in enumerate(zip(keypoints_3d, keypoints_conf)):
                if conf > 0.3:  # Only use confident keypoints
                    keypoint_positions[keypoint_names[i]].append(kp)

    # Print statistics for each keypoint
    print(f"\n{'Keypoint':<20} {'Count':<10} {'Mean X':<12} {'Mean Y':<12} {'Mean Z':<12}")
    print("-" * 66)

    for name in keypoint_names:
        positions = keypoint_positions[name]
        if len(positions) > 0:
            positions = np.array(positions)
            mean_pos = positions.mean(axis=0)
            print(f"{name:<20} {len(positions):<10} "
                  f"{mean_pos[0]:>10.1f}mm {mean_pos[1]:>10.1f}mm {mean_pos[2]:>10.1f}mm")
        else:
            print(f"{name:<20} {'0':<10} {'N/A':<12} {'N/A':<12} {'N/A':<12}")

    print("=" * 60)


def export_3d_trajectory(frame_data, output_file='trajectory_3d.csv'):
    """Export 3D center-of-mass trajectory to CSV."""
    print(f"\nExporting 3D trajectory to {output_file}...")

    with open(output_file, 'w') as f:
        f.write("frame,timestamp,person_idx,x_mm,y_mm,z_mm,num_keypoints\n")

        for frame in frame_data:
            frame_num = frame['frame_number']
            timestamp = frame['timestamp']

            for person_idx, recon in enumerate(frame['reconstructions_3d']):
                keypoints_3d = recon['keypoints_3d']
                keypoints_conf = recon['keypoints_conf']

                # Calculate center of mass from visible keypoints
                visible = keypoints_conf > 0.3
                if visible.sum() > 0:
                    center = keypoints_3d[visible].mean(axis=0)
                    f.write(f"{frame_num},{timestamp},{person_idx},"
                           f"{center[0]:.2f},{center[1]:.2f},{center[2]:.2f},"
                           f"{visible.sum()}\n")

    print(f"✓ Exported trajectory data")


def play_recording(recording_dir, fps=30):
    """Play back recorded frames with overlays."""
    recording_dir = Path(recording_dir)
    metadata, frame_data = load_recording(recording_dir)

    print(f"\nPlaying back {len(frame_data)} frames...")
    print("Press 'q' to quit, SPACE to pause")

    paused = False
    frame_idx = 0

    while frame_idx < len(frame_data):
        frame = frame_data[frame_idx]

        # Load camera frames
        frames = []
        for cam_data in frame['camera_poses']:
            frame_path = recording_dir / "frames" / cam_data['frame_filename']
            img = cv2.imread(str(frame_path))
            if img is not None:
                frames.append(img)

        if len(frames) > 0:
            # Stack frames vertically
            combined = np.vstack(frames)

            # Add info overlay
            info_text = f"Frame {frame['frame_number']} | "
            info_text += f"Time: {frame['timestamp']:.2f}s | "
            info_text += f"3D: {len(frame['reconstructions_3d'])}"

            cv2.putText(combined, info_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

            # Resize if needed
            if combined.shape[0] > 900:
                scale = 900 / combined.shape[0]
                new_width = int(combined.shape[1] * scale)
                combined = cv2.resize(combined, (new_width, 900))

            cv2.imshow('Recording Playback', combined)

        # Handle keyboard
        wait_time = 1 if paused else int(1000 / fps)
        key = cv2.waitKey(wait_time) & 0xFF

        if key == ord('q'):
            break
        elif key == ord(' '):
            paused = not paused
            print("Paused" if paused else "Playing")

        if not paused:
            frame_idx += 1

    cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description="Analyze recorded pose data")
    parser.add_argument("recording_dir", type=str, help="Recording directory path")
    parser.add_argument("--play", action='store_true', help="Play back recorded frames")
    parser.add_argument("--fps", type=int, default=30, help="Playback FPS (default: 30)")
    parser.add_argument("--export", action='store_true', help="Export 3D trajectory to CSV")

    args = parser.parse_args()

    # Load data
    metadata, frame_data = load_recording(args.recording_dir)

    # Print summary
    print_session_summary(metadata, frame_data)

    # Analyze keypoints
    analyze_keypoint_statistics(frame_data)

    # Export trajectory
    if args.export:
        export_3d_trajectory(frame_data)

    # Play back
    if args.play:
        play_recording(args.recording_dir, fps=args.fps)


if __name__ == "__main__":
    main()
