#!/usr/bin/env python3
"""
Live Multi-Camera ArUco Pose Estimation + 3D Reconstruction

Classical computer-vision approach: no deep learning, no GPU required.
Attach ArUco markers (DICT_4X4_50) to four body landmarks and the system
triangulates their 3D positions from two (or more) calibrated cameras.

Marker IDs:
  0 – Left Shoulder
  1 – Right Shoulder
  2 – Throat  (below the throat / upper sternum)
  3 – Belly

Usage:
  aruco-pose-3d --cameras 0 1
  aruco-pose-3d --cameras 0 1 --width 640 --height 480
  aruco-pose-3d --cameras 0 1 --marker-size 60 --z-offset -1500

Keyboard controls (in the OpenCV windows):
  q     – quit
  3     – toggle 3D view
  a / d – rotate 3D view azimuth
  w / z – rotate 3D view elevation
"""

import argparse
import sys

from pose3d.live_aruco_pose import LiveArucoPose3D


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Live multi-camera ArUco marker 3D pose estimation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    parser.add_argument(
        "--cameras", type=int, nargs="+", required=True,
        help="Camera device IDs (e.g. --cameras 0 1)",
    )
    parser.add_argument(
        "--calibration-dir", default="calibration_data",
        help="Calibration data directory (default: calibration_data)",
    )
    parser.add_argument(
        "--width", type=int, default=640,
        help="Frame width in pixels (default: 640)",
    )
    parser.add_argument(
        "--height", type=int, default=480,
        help="Frame height in pixels (default: 480)",
    )
    parser.add_argument(
        "--z-offset", type=float, default=0.0,
        help="Z-axis offset in mm – use negative values for ceiling-mounted "
             "cameras, e.g. --z-offset -1500 (default: 0)",
    )
    parser.add_argument(
        "--marker-size", type=float, default=50.0,
        help="Physical ArUco marker side length in mm (default: 50)",
    )

    args = parser.parse_args()

    if len(args.cameras) < 2:
        parser.error("At least 2 cameras are required for 3D reconstruction.")

    print("=" * 60)
    print("ArUco Pose 3D  –  classical CV")
    print("=" * 60)
    print(f"  Cameras    : {args.cameras}")
    print(f"  Resolution : {args.width} × {args.height}")
    print(f"  Marker size: {args.marker_size} mm")
    if args.z_offset:
        print(f"  Z offset   : {args.z_offset} mm")
    print("=" * 60)
    print()

    tracker = LiveArucoPose3D(
        camera_ids=args.cameras,
        calib_dir=args.calibration_dir,
        width=args.width,
        height=args.height,
        z_offset=args.z_offset,
        marker_size_mm=args.marker_size,
    )

    try:
        tracker.run()
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
    finally:
        tracker.cleanup()


if __name__ == "__main__":
    main()
