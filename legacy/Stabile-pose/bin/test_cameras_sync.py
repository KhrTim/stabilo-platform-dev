#!/usr/bin/env python3
"""
Test synchronized camera capture - Debug script
"""

import platform
import sys
import time

import cv2
import numpy as np


def main():
    """Main entry point for camera sync test."""

    # Get camera IDs from command line, or default to 0 and 2
    if len(sys.argv) > 2:
        camera_ids = [int(sys.argv[1]), int(sys.argv[2])]
    else:
        camera_ids = [0, 2]  # Your cameras

    print("Testing synchronized camera capture...")
    print(f"Camera IDs: {camera_ids}")
    print("="*60)

    # Open cameras
    caps = []
    for cam_id in camera_ids:
        print(f"\nOpening camera {cam_id}...")
        if platform.system() == "Windows":
            cap = cv2.VideoCapture(cam_id, cv2.CAP_DSHOW)
            backend_name = "DirectShow"
        else:
            cap = cv2.VideoCapture(cam_id, cv2.CAP_V4L2)
            backend_name = "V4L2"

        if not cap.isOpened():
            print(f"  FAILED to open camera {cam_id}")
            continue
        else:
            print(f"  Camera {cam_id} opened with {backend_name} backend")

        # Set MJPEG format for better compatibility
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M','J','P','G'))

        # Set resolution
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_FPS, 30)  # Set FPS

        # Important: Give camera time to initialize
        print(f"  Warming up camera {cam_id}...")
        time.sleep(1)

        # Flush buffer using grab (faster than read)
        for i in range(10):
            cap.grab()

        # Try reading a few test frames
        success_count = 0
        for i in range(5):
            ret, frame = cap.read()
            if ret:
                success_count += 1
            time.sleep(0.1)

        print(f"  Test reads: {success_count}/5 successful")

        if success_count == 0:
            print(f"  Camera {cam_id} cannot read frames!")
            cap.release()
            continue

        caps.append(cap)

    print("\n" + "="*60)
    print(f"Successfully opened {len(caps)}/{len(camera_ids)} cameras")

    if len(caps) != len(camera_ids):
        print("\nERROR: Not all cameras could be opened!")
        for cap in caps:
            cap.release()
        exit(1)

    print("\nTesting synchronized capture...")
    print("Press 'q' to quit, SPACE to test capture")

    frame_count = 0
    capture_test_count = 0

    try:
        while True:
            # Capture from all cameras
            frames = []
            all_valid = True

            for i, cap in enumerate(caps):
                ret, frame = cap.read()
                if not ret:
                    print(f"Frame {frame_count}: Camera {camera_ids[i]} read FAILED")
                    all_valid = False
                    break
                frames.append(frame)

            if not all_valid:
                print("Failed to grab from all cameras - retrying...")
                time.sleep(0.1)
                continue

            frame_count += 1

            # Display frames
            display_frames = []
            for i, frame in enumerate(frames):
                display = frame.copy()
                cv2.putText(display, f"Camera {camera_ids[i]}", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.putText(display, f"Frame: {frame_count}", (10, 70),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                display_frames.append(display)

            # Combine vertically
            combined = np.vstack(display_frames)

            # Resize to fit screen if too large (max 900px height)
            max_height = 900
            if combined.shape[0] > max_height:
                scale = max_height / combined.shape[0]
                new_width = int(combined.shape[1] * scale)
                combined = cv2.resize(combined, (new_width, max_height))

            cv2.putText(combined, f"Successful synced frames: {frame_count}",
                       (10, combined.shape[0] - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

            cv2.imshow('Camera Sync Test', combined)

            key = cv2.waitKey(1) & 0xFF

            if key == ord('q'):
                break
            elif key == ord(' '):
                capture_test_count += 1
                print(f"Test capture {capture_test_count}: SUCCESS")
                for i, frame in enumerate(frames):
                    filename = f"test_cam{camera_ids[i]}_capture{capture_test_count}.jpg"
                    cv2.imwrite(filename, frame)
                print(f"  Saved {len(frames)} images")

    finally:
        for cap in caps:
            cap.release()
        cv2.destroyAllWindows()

        print("\n" + "="*60)
        print("Test Summary:")
        print(f"  Total synchronized frames: {frame_count}")
        print(f"  Test captures: {capture_test_count}")
        print("="*60)


if __name__ == "__main__":
    main()
