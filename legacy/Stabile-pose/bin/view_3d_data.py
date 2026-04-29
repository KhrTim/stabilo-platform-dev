#!/usr/bin/env python3
"""
Simple 3D skeleton viewer for offline visualization of C++ recorded data.
Usage:
  python view_3d_data.py skeletons_3d.json           # View single frame
  python view_3d_data.py recording_3d.json --play    # Play animation
  python view_3d_data.py recording_3d.json --fps 30  # Custom playback speed
"""

import json
import sys
import argparse
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.animation import FuncAnimation
import numpy as np

# COCO 17-point skeleton connections
SKELETON_CONNECTIONS = [
    (0, 1), (0, 2), (1, 3), (2, 4),  # Head
    (5, 6), (5, 7), (7, 9), (6, 8), (8, 10),  # Arms
    (5, 11), (6, 12), (11, 12),  # Torso
    (11, 13), (13, 15), (12, 14), (14, 16)  # Legs
]

KEYPOINT_NAMES = [
    'nose', 'left_eye', 'right_eye', 'left_ear', 'right_ear',
    'left_shoulder', 'right_shoulder', 'left_elbow', 'right_elbow',
    'left_wrist', 'right_wrist', 'left_hip', 'right_hip',
    'left_knee', 'right_knee', 'left_ankle', 'right_ankle'
]

def load_data(filename):
    """Load 3D skeleton data from JSON file."""
    with open(filename, 'r') as f:
        return json.load(f)

def plot_skeletons_on_ax(ax, skeletons, cameras, frame_num=None):
    """Plot skeletons on a given 3D axes."""
    ax.clear()

    colors = ['red', 'green', 'blue', 'cyan', 'magenta', 'yellow']

    # Plot each skeleton
    for skel_idx, skeleton in enumerate(skeletons):
        color = colors[skel_idx % len(colors)]
        keypoints_3d = skeleton['keypoints_3d']
        confidences = skeleton['confidences']

        # Extract xyz coordinates
        points = []
        for i, (kpt, conf) in enumerate(zip(keypoints_3d, confidences)):
            if conf > 0.3:  # Only show confident keypoints
                points.append((i, kpt['x'], kpt['y'], kpt['z']))

        # Plot keypoints
        for idx, x, y, z in points:
            ax.scatter(x, y, z, c=color, marker='o', s=50)

        # Plot skeleton connections
        point_dict = {idx: (x, y, z) for idx, x, y, z in points}
        for start, end in SKELETON_CONNECTIONS:
            if start in point_dict and end in point_dict:
                xs = [point_dict[start][0], point_dict[end][0]]
                ys = [point_dict[start][1], point_dict[end][1]]
                zs = [point_dict[start][2], point_dict[end][2]]
                ax.plot(xs, ys, zs, c=color, linewidth=2)

    # Plot camera positions
    if cameras:
        for cam in cameras:
            ax.scatter(cam['x'], cam['y'], cam['z'],
                      c='black', marker='^', s=200, label=f"Camera {cam['id']}")

    # Set labels and limits
    ax.set_xlabel('X (mm)')
    ax.set_ylabel('Y (mm)')
    ax.set_zlabel('Z (mm)')

    title = "3D Skeleton Reconstruction"
    if frame_num is not None:
        title += f" (Frame {frame_num})"
    ax.set_title(title)

    # Set equal aspect ratio
    max_range = 1500
    if len(skeletons) > 0:
        all_points = []
        for skeleton in skeletons:
            for kpt, conf in zip(skeleton['keypoints_3d'], skeleton['confidences']):
                if conf > 0.3:
                    all_points.extend([kpt['x'], kpt['y'], kpt['z']])
        if all_points:
            max_range = max(abs(min(all_points)), abs(max(all_points))) * 1.2

    ax.set_xlim([-max_range, max_range])
    ax.set_ylim([-max_range, max_range])
    ax.set_zlim([0, 2 * max_range])

    # Set viewing angle
    ax.view_init(elev=-80, azim=-90)

    if cameras:
        ax.legend()

def plot_single_frame(data):
    """Plot a single frame (static view)."""
    fig = plt.figure(figsize=(12, 8))
    ax = fig.add_subplot(111, projection='3d')

    skeletons = data.get('skeletons', [])
    cameras = data.get('cameras', [])
    frame_num = data.get('frame', None)

    plot_skeletons_on_ax(ax, skeletons, cameras, frame_num)

    plt.tight_layout()
    plt.show()

def play_animation(data, fps=24):
    """Play back recorded frames as animation."""
    frames = data.get('frames', [])
    cameras = data.get('cameras', [])

    if not frames:
        print("No frames found in recording!")
        return

    print(f"Playing {len(frames)} frames at {fps} FPS...")

    fig = plt.figure(figsize=(12, 8))
    ax = fig.add_subplot(111, projection='3d')

    def update(frame_idx):
        frame_data = frames[frame_idx]
        skeletons = frame_data.get('skeletons', [])
        frame_num = frame_data.get('frame_number', frame_idx)

        plot_skeletons_on_ax(ax, skeletons, cameras, frame_num)
        return ax,

    anim = FuncAnimation(fig, update, frames=len(frames),
                        interval=1000//fps, blit=False, repeat=True)

    plt.tight_layout()
    plt.show()

def main():
    parser = argparse.ArgumentParser(description='View 3D skeleton data')
    parser.add_argument('filename', help='JSON file containing skeleton data')
    parser.add_argument('--play', action='store_true', help='Play animation (for multi-frame recordings)')
    parser.add_argument('--fps', type=int, default=15, help='Playback FPS (default: 15)')

    args = parser.parse_args()

    print(f"Loading 3D skeleton data from {args.filename}...")

    try:
        data = load_data(args.filename)

        # Detect if this is a single frame or recording
        if 'frames' in data:
            # Multi-frame recording
            num_frames = data.get('num_frames', len(data['frames']))
            print(f"Loaded recording with {num_frames} frames")

            if args.play:
                play_animation(data, args.fps)
            else:
                print("This is a multi-frame recording. Use --play to animate.")
                print(f"Example: python view_3d_data.py {args.filename} --play")
                # Show first frame
                if data['frames']:
                    first_frame = {
                        'skeletons': data['frames'][0].get('skeletons', []),
                        'cameras': data.get('cameras', []),
                        'frame': 0
                    }
                    plot_single_frame(first_frame)
        else:
            # Single frame
            skeletons = data.get('skeletons', [])
            print(f"Loaded single frame with {len(skeletons)} skeleton(s)")

            if len(skeletons) == 0:
                print("No skeletons found in data!")
                sys.exit(1)

            # Print summary
            print("\nSkeleton summary:")
            for i, skel in enumerate(skeletons):
                visible_kpts = sum(1 for conf in skel['confidences'] if conf > 0.3)
                print(f"  Skeleton {i}: {visible_kpts}/17 keypoints visible")

            print("\nVisualizing... (Close window to exit)")
            plot_single_frame(data)

    except FileNotFoundError:
        print(f"Error: File '{args.filename}' not found!")
        print("\nPress 's' in the C++ application to save a single frame.")
        print("Press 'b' then 'e' to record multiple frames.")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in '{args.filename}': {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
