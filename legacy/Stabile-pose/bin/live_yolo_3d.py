#!/usr/bin/env python3
"""
Live Multi-Camera YOLO + 3D Reconstruction

Runs YOLO object detection on multiple camera feeds and reconstructs 3D positions
using calibrated camera parameters.

Usage:
    # Run with 2 cameras
    python live_yolo_3d.py --cameras 0 1

    # Run with 3 cameras
    python live_yolo_3d.py --cameras 0 1 2

    # Use specific YOLO model
    python live_yolo_3d.py --cameras 0 1 --model yolov8s.pt

    # Lower resolution for speed
    python live_yolo_3d.py --cameras 0 1 --width 640 --height 480

Requirements:
    pip install ultralytics
"""

import os
import sys

# Fix Qt/Wayland conflicts on Arch Linux / Hyprland
# Must be set BEFORE importing cv2 or any Qt-related libraries
if sys.platform != "win32":
    os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = '/usr/lib/qt/plugins'  # System Qt plugins
    os.environ['QT_QPA_PLATFORM'] = 'xcb'  # Force X11 backend instead of Wayland
    os.environ['QT_STYLE_OVERRIDE'] = ''   # Disable style override (fixes kvantum error)

    # For Wayland compositors, use XWayland compatibility
    if 'WAYLAND_DISPLAY' in os.environ:
        os.environ['GDK_BACKEND'] = 'x11'

import cv2
import numpy as np
import argparse
from pose3d.reconstruction import (
    load_intrinsic_calibration,
    load_extrinsic_calibration,
    get_camera_pose,
    match_detections_across_views,
    create_3d_bbox_from_stereo,
    triangulate_point,
    bbox_center,
    bbox_bottom_center
)

try:
    from ultralytics import YOLO
except ImportError:
    print("Error: ultralytics not installed")
    print("Install with: pip install ultralytics")
    sys.exit(1)


class LiveYOLO3D:
    """Live YOLO detection with 3D reconstruction from multiple cameras."""

    def __init__(self, camera_ids, yolo_model='yolov8n.pt',
                 calib_dir='calibration_data', width=1280, height=720):
        """
        Initialize live YOLO 3D system.

        Args:
            camera_ids: List of camera device indices
            yolo_model: YOLO model path or name
            calib_dir: Calibration data directory
            width: Camera frame width
            height: Camera frame height
        """
        self.camera_ids = camera_ids
        self.num_cameras = len(camera_ids)
        self.width = width
        self.height = height

        # Load YOLO model
        print(f"Loading YOLO model: {yolo_model}")
        self.model = YOLO(yolo_model)

        # Load calibrations
        print("Loading camera calibrations...")
        self.intrinsics = []
        for cam_id in camera_ids:
            intrinsic = load_intrinsic_calibration(cam_id, calib_dir)
            self.intrinsics.append(intrinsic)
            print(f"  Camera {cam_id}: Loaded (error: {intrinsic['reprojection_error']:.3f} px)")

        # Load extrinsic calibration
        self.extrinsic = load_extrinsic_calibration(camera_ids, calib_dir)

        # Get camera poses (all relative to first camera)
        self.camera_poses = []
        for cam_id in camera_ids:
            R, T = get_camera_pose(cam_id, camera_ids, self.extrinsic)
            self.camera_poses.append((R, T))
            if cam_id == camera_ids[0]:
                print(f"  Camera {cam_id}: World origin")
            else:
                distance = np.linalg.norm(T)
                print(f"  Camera {cam_id}: {distance:.1f}mm from camera {camera_ids[0]}")

        # Open cameras
        print("\nOpening cameras...")
        self.caps = []
        for cam_id in camera_ids:
            if sys.platform == "win32":
                cap = cv2.VideoCapture(cam_id, cv2.CAP_DSHOW)
            else:
                cap = cv2.VideoCapture(cam_id)
            if not cap.isOpened():
                raise RuntimeError(f"Cannot open camera {cam_id}")

            cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            self.caps.append(cap)
            print(f"  Camera {cam_id}: Opened")

        # Statistics
        self.frame_count = 0
        self.total_detections = 0
        self.total_matches = 0

        print("\nInitialization complete!")
        print("="*60)

    def capture_frames(self):
        """
        Capture frames from all cameras simultaneously.

        Returns:
            List of frames or None if any camera fails
        """
        frames = []
        for cap in self.caps:
            ret, frame = cap.read()
            if not ret:
                return None
            frames.append(frame)
        return frames

    def run_yolo_batch(self, frames):
        """
        Run YOLO on batch of frames (efficient single forward pass).

        Args:
            frames: List of frames

        Returns:
            List of detections for each frame
            Each detection: (x1, y1, x2, y2, conf, class_id)
        """
        # Batch inference
        results = self.model(frames, verbose=False)

        # Extract detections
        detections_all = []
        for result in results:
            detections = []
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                conf = float(box.conf[0].cpu().numpy())
                cls = int(box.cls[0].cpu().numpy())
                detections.append((x1, y1, x2, y2, conf, cls))
            detections_all.append(detections)

        return detections_all

    def reconstruct_3d_stereo(self, detections1, detections2, cam_idx1, cam_idx2):
        """
        Reconstruct 3D positions for matched detections between two cameras.

        Args:
            detections1: Detections from camera 1
            detections2: Detections from camera 2
            cam_idx1: Index of camera 1 in camera_ids list
            cam_idx2: Index of camera 2 in camera_ids list

        Returns:
            List of (detection1, detection2, point3d, bbox3d) tuples
        """
        if not detections1 or not detections2:
            return []

        intrinsic1 = self.intrinsics[cam_idx1]
        intrinsic2 = self.intrinsics[cam_idx2]
        R2, T2 = self.camera_poses[cam_idx2]

        # Match detections
        matches = match_detections_across_views(
            detections1, detections2,
            intrinsic1, intrinsic2,
            R2, T2,
            threshold=1000  # 1000mm = 1m threshold
        )

        # Reconstruct 3D for each match
        results = []
        for idx1, idx2 in matches:
            det1 = detections1[idx1]
            det2 = detections2[idx2]

            try:
                # Triangulate center point
                center1 = bbox_center(det1[:4])
                center2 = bbox_center(det2[:4])

                point3d = triangulate_point(
                    center1, center2,
                    intrinsic1['camera_matrix'], intrinsic1['dist_coeffs'],
                    intrinsic2['camera_matrix'], intrinsic2['dist_coeffs'],
                    R2, T2
                )

                # Try to create full 3D bbox
                try:
                    bbox3d = create_3d_bbox_from_stereo(
                        det1, det2, intrinsic1, intrinsic2, R2, T2
                    )
                except Exception:
                    bbox3d = None

                results.append((det1, det2, point3d, bbox3d))

            except Exception as e:
                # Triangulation failed for this match
                continue

        return results

    def draw_detection_2d(self, frame, detection, color=(0, 255, 0), label=None):
        """Draw 2D detection on frame."""
        x1, y1, x2, y2 = map(int, detection[:4])
        conf = detection[4]
        cls = int(detection[5])

        # Draw bbox
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        # Draw label
        if label is None:
            label = f"Class {cls}: {conf:.2f}"

        cv2.putText(frame, label, (x1, y1 - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        return frame

    def visualize_3d_on_frame(self, frame, point3d, detection, color=(0, 255, 0)):
        """Draw 3D position info on frame."""
        x1, y1, x2, y2 = map(int, detection[:4])

        # Draw 3D position
        text = f"3D: ({point3d[0]:.0f}, {point3d[1]:.0f}, {point3d[2]:.0f})mm"
        cv2.putText(frame, text, (x1, y2 + 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

        # Draw distance from camera
        distance = np.linalg.norm(point3d)
        text = f"Dist: {distance:.0f}mm"
        cv2.putText(frame, text, (x1, y2 + 40),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

        return frame

    def run_live(self, show_unmatched=True, fps_display=True):
        """
        Run live YOLO + 3D reconstruction.

        Args:
            show_unmatched: Show unmatched detections in gray
            fps_display: Display FPS counter
        """
        print("\nStarting live reconstruction...")
        print("Controls:")
        print("  'q' - Quit")
        print("  's' - Save current frame")
        print("  'r' - Reset statistics")
        print("="*60)

        import time
        last_time = time.time()
        fps = 0

        try:
            while True:
                # Capture frames
                frames = self.capture_frames()
                if frames is None:
                    print("Failed to capture frames")
                    break

                # Make copies for drawing
                display_frames = [frame.copy() for frame in frames]

                # YOLO inference (batched - single forward pass!)
                detections_all = self.run_yolo_batch(frames)

                # For 2 cameras: do stereo reconstruction
                if self.num_cameras == 2:
                    reconstructed = self.reconstruct_3d_stereo(
                        detections_all[0], detections_all[1], 0, 1
                    )

                    # Track which detections were matched
                    matched_indices = [set(), set()]

                    # Draw matched detections with 3D info
                    for det1, det2, point3d, bbox3d in reconstructed:
                        # Find indices
                        idx1 = detections_all[0].index(det1) if det1 in detections_all[0] else -1
                        idx2 = detections_all[1].index(det2) if det2 in detections_all[1] else -1

                        if idx1 >= 0:
                            matched_indices[0].add(idx1)
                        if idx2 >= 0:
                            matched_indices[1].add(idx2)

                        # Draw on both frames
                        self.draw_detection_2d(display_frames[0], det1, (0, 255, 0))
                        self.visualize_3d_on_frame(display_frames[0], point3d, det1, (0, 255, 0))

                        self.draw_detection_2d(display_frames[1], det2, (0, 255, 0))
                        cv2.putText(display_frames[1], "MATCHED",
                                   (int(det2[0]), int(det2[1]) - 10),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

                    # Draw unmatched detections in gray
                    if show_unmatched:
                        for i, detections in enumerate(detections_all):
                            for j, det in enumerate(detections):
                                if j not in matched_indices[i]:
                                    self.draw_detection_2d(display_frames[i], det,
                                                          (128, 128, 128), "Unmatched")

                    # Update statistics
                    self.total_matches += len(reconstructed)

                # For 3+ cameras: do pairwise reconstruction
                elif self.num_cameras >= 3:
                    # Reconstruct from camera 0 to each other camera
                    all_reconstructed = []
                    for i in range(1, self.num_cameras):
                        reconstructed = self.reconstruct_3d_stereo(
                            detections_all[0], detections_all[i], 0, i
                        )
                        all_reconstructed.extend(reconstructed)

                        # Draw on frames
                        for det1, det2, point3d, bbox3d in reconstructed:
                            self.draw_detection_2d(display_frames[0], det1, (0, 255, 0))
                            self.visualize_3d_on_frame(display_frames[0], point3d, det1)
                            self.draw_detection_2d(display_frames[i], det2, (0, 255, 0))

                    self.total_matches += len(all_reconstructed)

                # Update statistics
                self.frame_count += 1
                self.total_detections += sum(len(d) for d in detections_all)

                # Calculate FPS
                current_time = time.time()
                elapsed = current_time - last_time
                if elapsed > 0:
                    fps = 1.0 / elapsed
                last_time = current_time

                # Add info overlay
                for i, frame in enumerate(display_frames):
                    # Camera ID
                    cv2.putText(frame, f"Camera {self.camera_ids[i]}", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

                    # Detection count
                    cv2.putText(frame, f"Detections: {len(detections_all[i])}", (10, 60),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

                    # FPS
                    if fps_display:
                        cv2.putText(frame, f"FPS: {fps:.1f}", (10, frame.shape[0] - 10),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

                # Combine frames for display (vertical stacking)
                combined = np.vstack(display_frames)

                # Resize to fit screen if too large (max 900px height)
                max_height = 900
                if combined.shape[0] > max_height:
                    scale = max_height / combined.shape[0]
                    new_width = int(combined.shape[1] * scale)
                    combined = cv2.resize(combined, (new_width, max_height))

                # Global stats
                cv2.putText(combined,
                           f"Frame: {self.frame_count} | Matches: {self.total_matches}",
                           (10, combined.shape[0] - 40),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

                # Show
                cv2.imshow('Live YOLO 3D Reconstruction', combined)

                # Handle keys
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('s'):
                    filename = f"snapshot_{self.frame_count}.jpg"
                    cv2.imwrite(filename, combined)
                    print(f"Saved {filename}")
                elif key == ord('r'):
                    self.frame_count = 0
                    self.total_detections = 0
                    self.total_matches = 0
                    print("Statistics reset")

        finally:
            # Cleanup
            for cap in self.caps:
                cap.release()
            cv2.destroyAllWindows()

            # Print final statistics
            print("\n" + "="*60)
            print("SESSION STATISTICS")
            print("="*60)
            print(f"Total frames processed: {self.frame_count}")
            print(f"Total detections: {self.total_detections}")
            print(f"Total 3D matches: {self.total_matches}")
            if self.frame_count > 0:
                print(f"Avg detections/frame: {self.total_detections/self.frame_count:.1f}")
                print(f"Avg matches/frame: {self.total_matches/self.frame_count:.1f}")
            print("="*60)


def main():
    parser = argparse.ArgumentParser(
        description="Live multi-camera YOLO + 3D reconstruction"
    )
    parser.add_argument("--cameras", type=int, nargs='+', required=True,
                       help="Camera device indices (e.g., 0 1 2)")
    parser.add_argument("--model", type=str, default="yolov8n.pt",
                       help="YOLO model (default: yolov8n.pt)")
    parser.add_argument("--width", type=int, default=1280,
                       help="Camera frame width (default: 1280)")
    parser.add_argument("--height", type=int, default=720,
                       help="Camera frame height (default: 720)")
    parser.add_argument("--calib-dir", type=str, default="calibration_data",
                       help="Calibration data directory")
    parser.add_argument("--hide-unmatched", action='store_true',
                       help="Don't show unmatched detections")
    parser.add_argument("--no-fps", action='store_true',
                       help="Don't show FPS counter")

    args = parser.parse_args()

    if len(args.cameras) < 2:
        print("Error: Need at least 2 cameras for 3D reconstruction")
        sys.exit(1)

    print("="*60)
    print("LIVE YOLO 3D RECONSTRUCTION")
    print("="*60)

    try:
        # Create system
        system = LiveYOLO3D(
            camera_ids=args.cameras,
            yolo_model=args.model,
            calib_dir=args.calib_dir,
            width=args.width,
            height=args.height
        )

        # Run live
        system.run_live(
            show_unmatched=not args.hide_unmatched,
            fps_display=not args.no_fps
        )

    except FileNotFoundError as e:
        print(f"\nCalibration Error: {e}")
        print("\nPlease run calibration first:")
        for cam_id in args.cameras:
            print(f"  python calibrate_intrinsic.py {cam_id}")
        print(f"  python calibrate_extrinsic.py {' '.join(map(str, args.cameras))}")

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
