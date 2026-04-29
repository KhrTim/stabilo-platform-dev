#!/usr/bin/env python3
"""
Live Multi-Camera YOLO Pose Estimation + 3D Skeleton Reconstruction (Real Cameras)

This is the CLI wrapper for real USB cameras. Uses RealCameraSource to open cv2.VideoCapture devices.

Usage:
    live-yolo-pose-3d --cameras 0 1
    live-yolo-pose-3d --cameras 0 1 --model yolov8s-pose.pt --width 640 --height 480

See Also:
    live-yolo-pose-3d-stub - For testing with video files instead of cameras
"""

import sys
import argparse

from pose3d import LiveYOLOPose3D, RealCameraSource


def main():
    """Main entry point for live YOLO pose 3D with real cameras."""
    parser = argparse.ArgumentParser(
        description='Live multi-camera YOLO pose estimation with 3D reconstruction',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --cameras 0 2
  %(prog)s --cameras 0 1 2 --model yolov8s-pose.pt
  %(prog)s --cameras 0 2 --width 640 --height 480 --z-offset -1500

Keyboard Controls:
  q: Quit
  s: Save snapshot
  b: BEGIN recording
  e: END recording
  r: Reset stats
  p: Toggle profiling display
  3: Toggle 3D view
  a/d: Rotate 3D view left/right
  w/z: Rotate 3D view up/down
        """
    )

    # Camera selection
    parser.add_argument('--cameras', type=int, nargs='+', required=True,
                        help='Camera device IDs (e.g., --cameras 0 2)')

    # Model and calibration
    parser.add_argument('--model', default='yolov8n-pose.pt',
                        help='YOLO pose model (default: yolov8n-pose.pt)')
    parser.add_argument('--calibration-dir', default='calibration_data',
                        help='Calibration data directory (default: calibration_data)')

    # Camera settings
    parser.add_argument('--width', type=int, default=1280,
                        help='Frame width (default: 1280)')
    parser.add_argument('--height', type=int, default=720,
                        help='Frame height (default: 720)')

    # Coordinate system
    parser.add_argument('--z-offset', type=float, default=0,
                        help='Z-axis offset in mm (e.g., -1500 for cameras 1500mm above ground)')
    parser.add_argument('--z-min', type=float, default=None,
                        help='Minimum Z-axis for visualization (default: auto)')
    parser.add_argument('--z-max', type=float, default=None,
                        help='Maximum Z-axis for visualization (default: auto)')

    # Performance profiling
    parser.add_argument('--profile', action='store_true',
                        help='Enable performance profiling (toggle with "p" key)')
    parser.add_argument('--trace', action='store_true',
                        help='Enable Perfetto tracing (saves trace.json on exit)')

    args = parser.parse_args()

    # Validate
    if len(args.cameras) < 2:
        parser.error("At least 2 cameras required")

    print("="*60)
    print("Live YOLO Pose 3D - Real Cameras")
    print("="*60)
    print(f"Cameras: {args.cameras}")
    print(f"Model: {args.model}")
    print(f"Resolution: {args.width}x{args.height}")
    if args.z_offset != 0:
        print(f"Z-offset: {args.z_offset}mm")
    print("="*60)
    print()

    # Create capture source
    capture_source = RealCameraSource(args.cameras)

    # Create tracker
    tracker = LiveYOLOPose3D(
        capture_source=capture_source,
        camera_ids=args.cameras,
        yolo_model=args.model,
        calib_dir=args.calibration_dir,
        width=args.width,
        height=args.height,
        z_offset=args.z_offset,
        z_min=args.z_min,
        z_max=args.z_max,
    )

    # Enable profiling if requested
    if args.profile:
        tracker.profiling_enabled = True
        print("Performance profiling enabled (press 'p' to toggle display)\n")

    if args.trace:
        tracker.trace_enabled = True
        print("Perfetto tracing enabled (saves trace.json on exit)\n")

    # Run
    try:
        tracker.run()
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    finally:
        tracker.cleanup()


if __name__ == '__main__':
    main()
