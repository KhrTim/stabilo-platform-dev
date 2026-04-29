#!/usr/bin/env python3
"""
Camera Detection and Test Script
Detects all available USB cameras and displays their feeds simultaneously.
"""

import hashlib
import platform
import cv2
import numpy as np
import sys
import os

# Suppress OpenCV's verbose backend debug messages (DSHOW/V4L2 probing spam)
os.environ.setdefault("OPENCV_VIDEOIO_DEBUG", "0")
cv2.setLogLevel(0)


def get_camera_name_linux(index):
    """Get camera name from sysfs (Linux only)."""
    try:
        with open(f"/sys/class/video4linux/video{index}/name", "r") as f:
            return f.read().strip()
    except (FileNotFoundError, PermissionError):
        return None


def _open_camera_for_detection(index):
    """Open a camera with the best backend for the current OS."""
    if platform.system() == "Windows":
        return cv2.VideoCapture(index, cv2.CAP_DSHOW)
    else:
        cap = cv2.VideoCapture(index, cv2.CAP_V4L2)
        if not cap.isOpened():
            cap = cv2.VideoCapture(index)
        return cap


def find_cameras(max_cameras=10):
    """
    Find all available camera indices.

    Args:
        max_cameras: Maximum number of cameras to check

    Returns:
        List of tuples: (camera_index, width, height)
    """
    available_cameras = []
    seen_camera_names = set()
    seen_uids = set()
    seen_frame_hashes = set()

    is_linux = platform.system() == "Linux"

    if is_linux:
        # On Linux, enumerate /dev/video* devices first
        video_devices = []
        for i in range(max_cameras):
            dev_path = f"/dev/video{i}"
            if os.path.exists(dev_path):
                video_devices.append(i)

        if video_devices:
            print(f"Found video devices: {[f'/dev/video{i}' for i in video_devices]}")
        else:
            print("No /dev/video* devices found")
    else:
        # On Windows/macOS, probe indices sequentially
        video_devices = list(range(max_cameras))
        print(f"Probing camera indices 0-{max_cameras - 1}...")

    print("\nProbing cameras (this may take a moment)...")

    for i in video_devices:
        cam_name = get_camera_name_linux(i) if is_linux else None
        if cam_name and cam_name in seen_camera_names:
            continue

        cap = _open_camera_for_detection(i)
        if not cap.isOpened():
            cap.release()
            continue

        # On Windows, DirectShow can expose one physical camera at multiple indices.
        # Try CAP_PROP_UNIQUEID first; fall back to frame-content hashing.
        if not is_linux and hasattr(cv2, 'CAP_PROP_UNIQUEID'):
            uid = cap.get(cv2.CAP_PROP_UNIQUEID)
            if uid and uid in seen_uids:
                cap.release()
                continue

        ret, frame = cap.read()
        if ret and frame is not None:
            # Deduplicate by frame hash on Windows when CAP_PROP_UNIQUEID is unavailable
            if not is_linux and not hasattr(cv2, 'CAP_PROP_UNIQUEID'):
                frame_hash = hashlib.md5(frame.tobytes()).hexdigest()
                if frame_hash in seen_frame_hashes:
                    cap.release()
                    continue
                seen_frame_hashes.add(frame_hash)

            height, width = frame.shape[:2]
            fps = cap.get(cv2.CAP_PROP_FPS)
            # DSHOW often reports 0 fps before the pipeline warms up;
            # grab a few extra frames so the driver fills its buffer.
            if fps == 0:
                for _ in range(3):
                    cap.grab()
                fps = cap.get(cv2.CAP_PROP_FPS)
            fps_str = f"{fps:.0f} fps" if fps > 0 else "fps n/a"
            print(f"  Camera {i}: {width}x{height} @ {fps_str} ({cam_name or 'unknown'})")
            available_cameras.append((i, width, height))
            if cam_name:
                seen_camera_names.add(cam_name)
            if not is_linux and hasattr(cv2, 'CAP_PROP_UNIQUEID'):
                uid = cap.get(cv2.CAP_PROP_UNIQUEID)
                if uid:
                    seen_uids.add(uid)
        cap.release()

    return available_cameras


def test_cameras(camera_indices):
    """
    Open all cameras and display their feeds in a grid.

    Args:
        camera_indices: List of camera indices to open
    """
    if not camera_indices:
        print("No cameras found!")
        return

    # Open all cameras with the best backend for this OS
    caps = []
    for idx in camera_indices:
        cap = _open_camera_for_detection(idx)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        caps.append(cap)

    print(f"\nDisplaying {len(caps)} camera(s). Press 'q' to quit, 's' to save snapshot.")

    snapshot_count = 0

    try:
        while True:
            frames = []

            # Capture from all cameras
            for i, cap in enumerate(caps):
                ret, frame = cap.read()
                if ret:
                    # Add camera label
                    cv2.putText(frame, f"Camera {camera_indices[i]}",
                               (10, 30), cv2.FONT_HERSHEY_SIMPLEX,
                               1, (0, 255, 0), 2)
                    frames.append(frame)
                else:
                    # Create blank frame if capture failed
                    frames.append(np.zeros((480, 640, 3), dtype=np.uint8))

            # Arrange frames vertically
            if len(frames) == 1:
                display = frames[0]
            else:
                display = np.vstack(frames)

            # Resize to fit screen if too large (max 900px height)
            max_height = 900
            if display.shape[0] > max_height:
                scale = max_height / display.shape[0]
                new_width = int(display.shape[1] * scale)
                display = cv2.resize(display, (new_width, max_height))

            cv2.imshow('Multi-Camera Test', display)

            key = cv2.waitKey(1) & 0xFF
            if key == ord('q') or cv2.getWindowProperty('Multi-Camera Test', cv2.WND_PROP_VISIBLE) < 1:
                break
            elif key == ord('s'):
                # Save synchronized snapshots from all cameras
                for i, frame in enumerate(frames):
                    filename = f"camera_{camera_indices[i]}_snapshot_{snapshot_count}.jpg"
                    cv2.imwrite(filename, frame)
                    print(f"Saved {filename}")
                snapshot_count += 1
                print(f"Snapshot {snapshot_count} saved for all cameras")

    finally:
        # Release all cameras
        for cap in caps:
            cap.release()
        cv2.destroyAllWindows()


def main():
    print("Multi-Camera Detection Tool")
    print("=" * 50)
    print()

    # Find available cameras
    cameras = find_cameras()

    if not cameras:
        print("\nNo cameras detected!")
        print("Please check:")
        print("  1. Cameras are properly connected")
        if platform.system() == "Linux":
            print("  2. You have permission to access camera devices:")
            print("     sudo chmod 666 /dev/video*")
        elif platform.system() == "Windows":
            print("  2. Camera drivers are installed (Device Manager)")
            print("  3. No other application is using the camera")
        print("  3. Camera drivers are installed")
        sys.exit(1)

    camera_indices = [c[0] for c in cameras]
    print(f"\nFound {len(cameras)} working camera(s): {camera_indices}")

    # Ask user if they want to test
    print("\nPress Enter to test camera feeds (or 'q' to quit)...")
    try:
        response = input()
        if response.lower() == 'q':
            return
    except EOFError:
        # Non-interactive mode, skip test
        print("Non-interactive mode, skipping camera test")
        return

    # Test cameras
    test_cameras(camera_indices)


if __name__ == "__main__":
    main()
