#!/usr/bin/env python3
"""
ZMQ Skeleton Visualizer

Subscribes to the pose3d C++ app's ZeroMQ output and displays
a real-time 3D visualization of detected skeletons.

Usage:
    python tools/zmq_visualizer.py [--port 5555]
"""

import argparse
import json
import zmq
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D

# COCO skeleton connections
SKELETON_CONNECTIONS = [
    (0, 1), (0, 2), (1, 3), (2, 4),  # Head
    (5, 6), (5, 7), (7, 9), (6, 8), (8, 10),  # Arms
    (5, 11), (6, 12), (11, 12),  # Torso
    (11, 13), (13, 15), (12, 14), (14, 16),  # Legs
]


def main():
    parser = argparse.ArgumentParser(description="ZMQ Skeleton Visualizer")
    parser.add_argument("--port", type=int, default=5555, help="ZMQ port (default: 5555)")
    parser.add_argument("--host", default="localhost", help="Host (default: localhost)")
    args = parser.parse_args()

    endpoint = f"tcp://{args.host}:{args.port}"
    print(f"Connecting to {endpoint}...")

    context = zmq.Context()
    socket = context.socket(zmq.SUB)
    socket.connect(endpoint)
    socket.setsockopt_string(zmq.SUBSCRIBE, "skeleton")

    print("Connected! Waiting for skeleton data...")
    print("Press Ctrl+C to stop")

    # Setup matplotlib for interactive mode
    plt.ion()
    fig = plt.figure(figsize=(10, 8))
    ax = fig.add_subplot(111, projection='3d')

    colors = ['cyan', 'magenta', 'yellow', 'lime']

    try:
        while True:
            # Receive topic and message
            topic = socket.recv_string()
            message = socket.recv_string()
            data = json.loads(message)

            # Clear previous frame
            ax.clear()

            # Set axis properties
            ax.set_xlabel('X (mm)')
            ax.set_ylabel('Y (mm)')
            ax.set_zlabel('Z (mm)')
            ax.set_title(f"Frame {data['frame_id']} - {len(data['skeletons'])} skeleton(s)")

            # Set axis limits
            ax.set_xlim(-2000, 2000)
            ax.set_ylim(-2000, 2000)
            ax.set_zlim(0, 3000)

            # Draw coordinate axes
            ax.quiver(0, 0, 0, 500, 0, 0, color='r', arrow_length_ratio=0.1)
            ax.quiver(0, 0, 0, 0, 500, 0, color='g', arrow_length_ratio=0.1)
            ax.quiver(0, 0, 0, 0, 0, 500, color='b', arrow_length_ratio=0.1)

            # Draw cameras
            for cam in data['cameras']:
                ax.scatter(cam['x'], cam['y'], cam['z'], c='white', s=100, marker='o', edgecolors='black')
                ax.text(cam['x'], cam['y'], cam['z'] + 100, f"C{cam['id']}", fontsize=8)

            # Draw skeletons
            for i, skeleton in enumerate(data['skeletons']):
                color = colors[i % len(colors)]
                keypoints = skeleton['keypoints']

                # Extract 3D positions and confidences
                positions = np.array([[kp['x'], kp['y'], kp['z']] for kp in keypoints])
                confidences = np.array([kp['confidence'] for kp in keypoints])

                # Draw keypoints
                valid = confidences > 0.3
                if valid.any():
                    ax.scatter(positions[valid, 0], positions[valid, 1], positions[valid, 2],
                              c=color, s=50, marker='o')

                # Draw skeleton connections
                for j, k in SKELETON_CONNECTIONS:
                    if confidences[j] > 0.3 and confidences[k] > 0.3:
                        ax.plot([positions[j, 0], positions[k, 0]],
                               [positions[j, 1], positions[k, 1]],
                               [positions[j, 2], positions[k, 2]],
                               c=color, linewidth=2)

            plt.draw()
            plt.pause(0.001)

    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        socket.close()
        context.term()
        plt.close()


if __name__ == "__main__":
    main()
