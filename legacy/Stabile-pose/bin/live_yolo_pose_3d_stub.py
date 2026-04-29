#!/usr/bin/env python3
"""
Live Multi-Camera YOLO Pose Estimation + 3D Skeleton Reconstruction (Video Stub)

This is the CLI wrapper for testing with video files instead of real cameras.
Uses VideoStubSource with MPI-INF-3DHP dataset videos.

Usage:
    live-yolo-pose-3d-stub
    live-yolo-pose-3d-stub --subject 1 --sequence 1 --views 5 8
    live-yolo-pose-3d-stub --subject 2 --sequence 2 --views 0 1 2

See Also:
    live-yolo-pose-3d - For real USB cameras
"""

import sys
import argparse
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from pose3d import LiveYOLOPose3D, VideoStubSource
from test.video_camera_stub import create_mpi_stub


def main():
    """Main entry point for live YOLO pose 3D with video stub."""
    parser = argparse.ArgumentParser(
        description='Live multi-camera YOLO pose estimation with video files (testing/demo)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s
  %(prog)s --subject 1 --sequence 1 --views 5 8
  %(prog)s --subject 2 --sequence 2 --views 0 1 2 3

Dataset:
  Uses MPI-INF-3DHP dataset videos. See test/datasets/README.md for setup.

Keyboard Controls:
  Same as live-yolo-pose-3d (q, s, b, e, r, p, 3, a/d, w/z)
        """
    )

    # MPI dataset options
    parser.add_argument('--subject', type=int, default=1,
                        help='MPI subject ID (1-8, default: 1)')
    parser.add_argument('--sequence', type=int, default=1,
                        help='MPI sequence ID (1-2, default: 1)')
    parser.add_argument('--views', type=int, nargs='+', default=[5, 8],
                        help='Camera view IDs (0-13, default: 5 8)')
    parser.add_argument('--dataset-dir', default='test/datasets/mpi_inf_3dhp',
                        help='Dataset root directory')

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
                        help='Z-axis offset in mm')
    parser.add_argument('--z-min', type=float, default=None,
                        help='Minimum Z-axis for visualization')
    parser.add_argument('--z-max', type=float, default=None,
                        help='Maximum Z-axis for visualization')

    # Performance profiling
    parser.add_argument('--profile', action='store_true',
                        help='Enable performance profiling')
    parser.add_argument('--trace', action='store_true',
                        help='Enable Perfetto tracing')

    args = parser.parse_args()

    # Validate
    if len(args.views) < 2:
        parser.error("At least 2 views required")

    print("="*60)
    print("Live YOLO Pose 3D - Video Stub (MPI-INF-3DHP)")
    print("="*60)
    print(f"Subject: {args.subject}")
    print(f"Sequence: {args.sequence}")
    print(f"Views: {args.views}")
    print(f"Model: {args.model}")
    print(f"Resolution: {args.width}x{args.height}")
    print("="*60)
    print()

    # Create video stub
    print("Loading MPI-INF-3DHP dataset...")
    video_stub = create_mpi_stub(
        subject=args.subject,
        sequence=args.sequence,
        views=tuple(args.views),
        dataset_dir=args.dataset_dir
    )

    # Create capture source
    capture_source = VideoStubSource(video_stub)

    # Camera IDs are 0, 1, 2, ... for each view
    camera_ids = list(range(len(args.views)))

    # Create tracker
    tracker = LiveYOLOPose3D(
        capture_source=capture_source,
        camera_ids=camera_ids,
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
