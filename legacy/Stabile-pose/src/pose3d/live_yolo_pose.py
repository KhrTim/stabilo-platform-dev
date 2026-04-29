#!/usr/bin/env python3
"""
Live Multi-Camera YOLO Pose Estimation + 3D Skeleton Reconstruction

Runs YOLO pose estimation on multiple camera feeds and reconstructs 3D skeletons
using calibrated camera parameters.

Usage:
    # Run with 2 cameras (default model: yolov8n-pose.pt)
    python live_yolo_pose_3d.py --cameras 0 1

    # Use better model
    python live_yolo_pose_3d.py --cameras 0 1 --model yolov8s-pose.pt

    # Lower resolution for speed
    python live_yolo_pose_3d.py --cameras 0 1 --width 640 --height 480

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
    os.environ['QT_LOGGING_RULES'] = '*.debug=false;qt.qpa.*=false'  # Suppress Qt warnings

    # For Wayland compositors, use XWayland compatibility
    if 'WAYLAND_DISPLAY' in os.environ:
        os.environ['GDK_BACKEND'] = 'x11'

import cv2
import numpy as np
import argparse
import json
import pickle
from datetime import datetime
from pathlib import Path
import time
import threading

# Use non-interactive matplotlib backend to avoid Qt/GTK conflicts
# We'll render 3D plots to images and display in OpenCV window
import matplotlib
matplotlib.use('Agg')  # Non-interactive, renders to images
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import io
from PIL import Image

from pose3d.reconstruction import (
    load_intrinsic_calibration,
    load_extrinsic_calibration,
    get_camera_pose,
    match_poses_across_views,
    triangulate_keypoints,
    draw_skeleton_2d,
    COCO_KEYPOINT_NAMES,
    SKELETON_CONNECTIONS
)
from pose3d.capture_sources import CaptureSource

try:
    from ultralytics import YOLO
except ImportError:
    print("Error: ultralytics not installed")
    print("Install with: pip install ultralytics")
    sys.exit(1)


class LiveYOLOPose3D:
    """Live YOLO pose estimation with 3D skeleton reconstruction."""

    def __init__(self, capture_source: CaptureSource, camera_ids, yolo_model='yolov8n-pose.pt',
                 calib_dir='calibration_data', width=1280, height=720,
                 z_offset=0, z_min=None, z_max=None):
        """
        Initialize live YOLO pose 3D system.

        Args:
            capture_source: CaptureSource instance (RealCameraSource or VideoStubSource)
            camera_ids: List of camera device indices
            yolo_model: YOLO pose model path or name (e.g., yolov8n-pose.pt)
            calib_dir: Calibration data directory
            width: Camera frame width
            height: Camera frame height
            z_offset: Offset to add to Z coordinates (e.g., camera height above ground in mm)
            z_min: Minimum Z-axis limit for visualization (None = auto)
            z_max: Maximum Z-axis limit for visualization (None = auto)
        """
        self.capture_source = capture_source
        self.camera_ids = camera_ids
        self.num_cameras = len(camera_ids)
        self.width = width
        self.height = height
        self.z_offset = z_offset
        self.z_min = z_min
        self.z_max = z_max

        # Load YOLO pose model
        print(f"Loading YOLO pose model: {yolo_model}")
        self.model = YOLO(yolo_model)

        # Verify it's a pose model
        if 'pose' not in yolo_model.lower():
            print("Warning: Model name doesn't contain 'pose'. Make sure you're using a pose model!")
            print("Available pose models: yolov8n-pose.pt, yolov8s-pose.pt, yolov8m-pose.pt, etc.")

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

        # Open cameras using capture source
        print("\nOpening cameras...")
        self.caps = capture_source.open(camera_ids, width, height)
        print(f"  Opened {len(self.caps)} camera(s) via {capture_source.__class__.__name__}")

        # Statistics
        self.frame_count = 0
        self.total_poses = 0
        self.total_matches = 0

        # 3D visualization
        self.fig_3d = None
        self.ax_3d = None
        self.show_3d = False
        self.last_3d_img = None  # Cache last rendered 3D plot

        # Recording functionality
        self.recording = False
        self.recording_data = []
        self.recording_dir = None
        self.recording_start_time = None

        # Performance profiling
        self.profiling_enabled = False
        self.timing_stats = {
            'capture': [],
            'yolo_inference': [],
            'reconstruction': [],
            'drawing': [],
            '3d_rendering': [],
            'recording': [],
            'display': []
        }

        # Perfetto/Chrome trace events
        self.trace_events = []
        self.trace_enabled = False
        self.trace_process_id = os.getpid()
        self.trace_thread_id = 1  # Main thread
        self.trace_start_time = None

        print("\nInitialization complete!")
        print("="*60)

    def capture_frames(self, flush_buffers=False, use_threading=True):
        """
        Capture frames from all cameras simultaneously.

        Uses grab() then retrieve() pattern for better synchronization:
        - grab() is fast and non-blocking (just triggers capture)
        - retrieve() gets the frame data
        - This ensures frames are captured closer in time
        - With threading=True, grabs happen in parallel threads

        Args:
            flush_buffers: If True, flush camera buffers before reading (drops old frames)
            use_threading: If True, use threads to parallelize grab() calls

        Returns:
            List of frames or None if any camera fails
        """
        # Option 1: Flush buffers by grabbing multiple times (drops old frames)
        if flush_buffers:
            self.trace_begin('Flush Camera Buffers', 'capture')
            for cap in self.caps:
                # Grab and discard 3-5 frames to ensure fresh frame
                for _ in range(3):
                    cap.grab()
            self.trace_end('Flush Camera Buffers', 'capture')

        # Step 1: Trigger capture on ALL cameras
        if use_threading:
            # Parallel grab using threads for true simultaneity
            self.trace_begin('Threaded Grab All Cameras', 'capture')

            def grab_camera(cap, cam_id, results, index):
                """Thread worker to grab from a single camera"""
                self.trace_begin(f'Camera {cam_id} Grab', 'capture')
                success = cap.grab()
                self.trace_end(f'Camera {cam_id} Grab', 'capture')
                results[index] = success

            grab_results = [False] * len(self.caps)
            threads = []

            # Launch threads for all cameras
            for i, (cap, cam_id) in enumerate(zip(self.caps, self.camera_ids)):
                thread = threading.Thread(
                    target=grab_camera,
                    args=(cap, cam_id, grab_results, i)
                )
                thread.start()
                threads.append(thread)

            # Wait for all threads to complete
            for thread in threads:
                thread.join()

            self.trace_end('Threaded Grab All Cameras', 'capture')

            # Check if any grab failed
            if not all(grab_results):
                return None
        else:
            # Sequential grab (for comparison)
            for i, (cap, cam_id) in enumerate(zip(self.caps, self.camera_ids)):
                self.trace_begin(f'Camera {cam_id} Grab', 'capture')
                if not cap.grab():
                    return None
                self.trace_end(f'Camera {cam_id} Grab', 'capture')

        # Step 2: Retrieve frames from each camera
        frames = []
        for i, (cap, cam_id) in enumerate(zip(self.caps, self.camera_ids)):
            # Trace individual camera retrieval
            self.trace_begin(f'Camera {cam_id} Retrieve', 'capture')
            ret, frame = cap.retrieve()
            self.trace_end(f'Camera {cam_id} Retrieve', 'capture')

            if not ret:
                return None
            frames.append(frame)
        return frames

    def run_yolo_pose_batch(self, frames):
        """
        Run YOLO pose estimation on batch of frames.

        Args:
            frames: List of frames

        Returns:
            List of pose detections for each frame
            Each detection: {'bbox': (x1,y1,x2,y2,conf), 'keypoints': np.array(17,3), 'conf': float}
        """
        # Batch inference
        results = self.model(frames, verbose=False)

        # Extract pose detections
        poses_all = []
        for cam_idx, result in enumerate(results):
            # Trace per-camera post-processing
            cam_id = self.camera_ids[cam_idx]
            self.trace_begin(f'Camera {cam_id} Extract Poses', 'yolo')

            poses = []

            if result.keypoints is not None and len(result.keypoints) > 0:
                # Keypoints available
                keypoints_data = result.keypoints.data.cpu().numpy()  # Shape: (num_people, 17, 3)
                boxes = result.boxes.xyxy.cpu().numpy()  # Bounding boxes
                confs = result.boxes.conf.cpu().numpy()  # Detection confidence

                for i in range(len(keypoints_data)):
                    bbox = (*boxes[i], confs[i])  # (x1, y1, x2, y2, conf)
                    keypoints = keypoints_data[i]  # (17, 3) - x, y, confidence

                    poses.append({
                        'bbox': bbox,
                        'keypoints': keypoints,
                        'conf': confs[i]
                    })

            poses_all.append(poses)
            self.trace_end(f'Camera {cam_id} Extract Poses', 'yolo')

        return poses_all

    def reconstruct_3d_poses_stereo(self, poses1, poses2, cam_idx1, cam_idx2):
        """
        Reconstruct 3D skeletons for matched poses between two cameras.

        Args:
            poses1: Pose detections from camera 1
            poses2: Pose detections from camera 2
            cam_idx1: Index of camera 1 in camera_ids list
            cam_idx2: Index of camera 2 in camera_ids list

        Returns:
            List of (pose1, pose2, skeleton_3d) tuples
        """
        if not poses1 or not poses2:
            return []

        intrinsic1 = self.intrinsics[cam_idx1]
        intrinsic2 = self.intrinsics[cam_idx2]
        R2, T2 = self.camera_poses[cam_idx2]

        # Match poses
        matches = match_poses_across_views(
            poses1, poses2,
            intrinsic1, intrinsic2,
            R2, T2
        )

        # Reconstruct 3D for each match
        results = []
        for idx1, idx2 in matches:
            pose1 = poses1[idx1]
            pose2 = poses2[idx2]

            try:
                skeleton_3d = triangulate_keypoints(
                    pose1, pose2,
                    intrinsic1, intrinsic2,
                    R2, T2
                )
                results.append((pose1, pose2, skeleton_3d))
            except Exception as e:
                continue

        return results

    def visualize_3d_on_frame(self, frame, skeleton_3d, bbox, color=(0, 255, 0)):
        """Draw 3D skeleton info on frame."""
        x1, y1, x2, y2, conf = bbox

        # Count visible keypoints
        num_visible = np.sum(skeleton_3d['keypoints_conf'] > 0.3)

        # Calculate average 3D position (from visible keypoints)
        keypoints_3d = skeleton_3d['keypoints_3d']
        keypoints_conf = skeleton_3d['keypoints_conf']

        visible_points = keypoints_3d[keypoints_conf > 0.3]
        if len(visible_points) > 0:
            avg_pos = visible_points.mean(axis=0)

            # Draw 3D position
            text = f"3D: ({avg_pos[0]:.0f}, {avg_pos[1]:.0f}, {avg_pos[2]:.0f})mm"
            cv2.putText(frame, text, (int(x1), int(y2) + 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

            # Draw distance from camera
            distance = np.linalg.norm(avg_pos)
            text = f"Dist: {distance:.0f}mm | Keypoints: {num_visible}/17"
            cv2.putText(frame, text, (int(x1), int(y2) + 40),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

        return frame

    def setup_3d_plot(self):
        """Initialize 3D matplotlib plot for rendering to images."""
        try:
            # Create figure for rendering (smaller size and lower DPI for better FPS)
            self.fig_3d = plt.figure(figsize=(6, 5), dpi=80)
            self.ax_3d = self.fig_3d.add_subplot(111, projection='3d')
            self.show_3d = True
            self.view_azim = -90  # Initial azimuth angle (default view)
            self.view_elev = -80  # Initial elevation angle (default view)

            # Create initial empty 3D plot so window appears immediately
            self.last_3d_img = self.update_3d_plot([])

            print("\n" + "="*60)
            print("✓ 3D visualization enabled (renders in window)")
            if self.z_offset != 0:
                print(f"  - Z-offset: {self.z_offset}mm (camera height above ground)")
            if self.z_min is not None or self.z_max is not None:
                print(f"  - Z-limits: [{self.z_min}, {self.z_max}]")
            print("  - Press '3' to toggle on/off")
            print("  - Press 'a'/'d' to rotate left/right")
            print("  - Press 'w'/'z' to rotate up/down")
            print("="*60 + "\n")
        except Exception as e:
            print(f"Warning: Could not create 3D visualization: {e}")
            import traceback
            traceback.print_exc()
            self.show_3d = False

    def update_3d_plot(self, skeletons_3d):
        """
        Update 3D plot and render to image.

        Args:
            skeletons_3d: List of skeleton dictionaries with 'keypoints_3d' and 'keypoints_conf'

        Returns:
            numpy array of rendered 3D plot image (BGR format for OpenCV)
        """
        if not self.show_3d or self.ax_3d is None:
            return None

        try:
            # Clear previous plot
            self.ax_3d.clear()

            # Set labels and title
            self.ax_3d.set_xlabel('X (mm)')
            self.ax_3d.set_ylabel('Y (mm)')
            self.ax_3d.set_zlabel('Z (mm)')
            self.ax_3d.set_title(f'Live 3D Skeleton - Frame {self.frame_count}')

            colors = ['red', 'green', 'blue', 'cyan', 'magenta', 'yellow']

            # Plot each skeleton
            for person_idx, skeleton in enumerate(skeletons_3d):
                keypoints_3d = skeleton['keypoints_3d'].copy()  # Copy to avoid modifying original
                keypoints_conf = skeleton['keypoints_conf']
                color = colors[person_idx % len(colors)]

                # Apply Z-offset to all keypoints
                keypoints_3d[:, 2] += self.z_offset

                # Draw keypoints
                for k in range(17):
                    if keypoints_conf[k] > 0.3:
                        pt = keypoints_3d[k]
                        self.ax_3d.scatter(pt[0], pt[1], pt[2], c=color, marker='o', s=50)

                # Draw skeleton connections
                for start_idx, end_idx in SKELETON_CONNECTIONS:
                    if keypoints_conf[start_idx] > 0.3 and keypoints_conf[end_idx] > 0.3:
                        start_pt = keypoints_3d[start_idx]
                        end_pt = keypoints_3d[end_idx]
                        self.ax_3d.plot3D([start_pt[0], end_pt[0]],
                                         [start_pt[1], end_pt[1]],
                                         [start_pt[2], end_pt[2]],
                                         c=color, linewidth=2)

            # Plot cameras
            for i, (cam_id, (R, T)) in enumerate(zip(self.camera_ids, self.camera_poses)):
                cam_pos = -R.T @ T.ravel()
                cam_pos[2] += self.z_offset  # Apply Z-offset to camera position

                self.ax_3d.scatter(cam_pos[0], cam_pos[1], cam_pos[2],
                                  c='black', marker='^', s=200,
                                  label=f'Camera {cam_id}')

                # Camera coordinate axes
                axis_length = 200
                axes = np.array([[axis_length, 0, 0],
                                [0, axis_length, 0],
                                [0, 0, axis_length]])
                axes_world = (R.T @ axes.T).T

                self.ax_3d.plot([cam_pos[0], cam_pos[0] + axes_world[0, 0]],
                               [cam_pos[1], cam_pos[1] + axes_world[0, 1]],
                               [cam_pos[2], cam_pos[2] + axes_world[0, 2]], 'r-', linewidth=1)
                self.ax_3d.plot([cam_pos[0], cam_pos[0] + axes_world[1, 0]],
                               [cam_pos[1], cam_pos[1] + axes_world[1, 1]],
                               [cam_pos[2], cam_pos[2] + axes_world[1, 2]], 'g-', linewidth=1)
                self.ax_3d.plot([cam_pos[0], cam_pos[0] + axes_world[2, 0]],
                               [cam_pos[1], cam_pos[1] + axes_world[2, 1]],
                               [cam_pos[2], cam_pos[2] + axes_world[2, 2]], 'b-', linewidth=1)

            # Set axis limits and view
            max_range = 2000
            self.ax_3d.set_xlim([-max_range, max_range])
            self.ax_3d.set_ylim([-max_range, max_range])

            # Use configurable Z-limits or defaults
            if self.z_min is not None and self.z_max is not None:
                self.ax_3d.set_zlim([self.z_min, self.z_max])
            elif self.z_min is not None:
                self.ax_3d.set_zlim([self.z_min, max_range + self.z_offset])
            elif self.z_max is not None:
                self.ax_3d.set_zlim([0 + self.z_offset, self.z_max])
            else:
                # Default: ground at z_offset, extend upward
                self.ax_3d.set_zlim([self.z_offset, max_range + self.z_offset])

            self.ax_3d.view_init(elev=self.view_elev, azim=self.view_azim)
            self.ax_3d.legend()

            # Render to image buffer (optimized for speed)
            buf = io.BytesIO()
            self.fig_3d.savefig(buf, format='png', bbox_inches='tight', pad_inches=0.05)
            buf.seek(0)

            # Convert to numpy array
            img = Image.open(buf)
            img_array = np.array(img)
            buf.close()

            # Convert RGB to BGR for OpenCV
            if img_array.shape[2] == 4:  # RGBA
                img_array = cv2.cvtColor(img_array, cv2.COLOR_RGBA2BGR)
            else:  # RGB
                img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

            return img_array

        except Exception as e:
            print(f"Warning: Failed to render 3D plot: {e}")
            return None

    def start_recording(self):
        """Start recording frame data."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.recording_dir = Path(f"recording_{timestamp}")
        self.recording_dir.mkdir(exist_ok=True)

        # Create subdirectories
        (self.recording_dir / "frames").mkdir(exist_ok=True)
        (self.recording_dir / "3d_views").mkdir(exist_ok=True)

        self.recording_data = []
        self.recording_start_time = datetime.now()
        self.recording = True

        print(f"\n{'='*60}")
        print(f"🔴 RECORDING STARTED")
        print(f"Directory: {self.recording_dir}")
        print(f"{'='*60}\n")

    def stop_recording(self):
        """Stop recording and save all data."""
        if not self.recording:
            return

        self.recording = False

        print(f"\n{'='*60}")
        print(f"⏹️  RECORDING STOPPED")
        print(f"Saving data...")

        # Save metadata
        metadata = {
            'recording_start': self.recording_start_time.isoformat(),
            'recording_end': datetime.now().isoformat(),
            'camera_ids': self.camera_ids,
            'num_frames': len(self.recording_data),
            'width': self.width,
            'height': self.height,
            'z_offset': self.z_offset,
            'z_min': self.z_min,
            'z_max': self.z_max,
            'intrinsics': [
                {
                    'camera_id': intr['camera_id'],
                    'camera_matrix': intr['camera_matrix'].tolist(),
                    'dist_coeffs': intr['dist_coeffs'].tolist(),
                    'reprojection_error': intr['reprojection_error']
                }
                for intr in self.intrinsics
            ],
            'extrinsic_params': {
                key: {
                    'rotation_matrix': val['rotation_matrix'].tolist(),
                    'translation': val['translation'].tolist(),
                    'rms_error': val['rms_error']
                }
                for key, val in self.extrinsic['extrinsic_params'].items()
            }
        }

        # Save metadata as JSON
        with open(self.recording_dir / "metadata.json", 'w') as f:
            json.dump(metadata, f, indent=2)

        # Save frame data as pickle (contains numpy arrays)
        with open(self.recording_dir / "frame_data.pkl", 'wb') as f:
            pickle.dump(self.recording_data, f)

        # Save frame data as JSON (human-readable, but arrays as lists)
        json_data = []
        for frame_data in self.recording_data:
            json_frame = {
                'frame_number': frame_data['frame_number'],
                'timestamp': frame_data['timestamp'],
                'camera_poses': []
            }

            for cam_data in frame_data['camera_poses']:
                json_cam = {
                    'camera_id': cam_data['camera_id'],
                    'detections': []
                }

                for det in cam_data['detections']:
                    json_det = {
                        'bbox': [float(x) for x in det['bbox']],  # Convert numpy types to Python float
                        'keypoints_2d': det['keypoints'].tolist(),
                        'confidence': float(det['conf'])
                    }
                    json_cam['detections'].append(json_det)

                json_frame['camera_poses'].append(json_cam)

            # Add 3D reconstructions
            json_frame['reconstructions_3d'] = []
            for recon in frame_data.get('reconstructions_3d', []):
                json_recon = {
                    'keypoints_3d': recon['keypoints_3d'].tolist(),
                    'keypoints_conf': recon['keypoints_conf'].tolist(),
                    'camera_indices': recon['camera_indices']
                }
                json_frame['reconstructions_3d'].append(json_recon)

            json_data.append(json_frame)

        with open(self.recording_dir / "frame_data.json", 'w') as f:
            json.dump(json_data, f, indent=2)

        print(f"✓ Saved {len(self.recording_data)} frames")
        print(f"✓ Saved metadata")
        print(f"✓ Saved frame data (pickle and JSON)")
        print(f"Directory: {self.recording_dir}")
        print(f"{'='*60}\n")

    def record_frame(self, frames, poses_all, reconstructions):
        """Record current frame data."""
        if not self.recording:
            return

        frame_data = {
            'frame_number': self.frame_count,
            'timestamp': (datetime.now() - self.recording_start_time).total_seconds(),
            'camera_poses': [],
            'reconstructions_3d': []
        }

        # Save camera frames
        for i, (cam_id, frame) in enumerate(zip(self.camera_ids, frames)):
            frame_filename = f"frame_{self.frame_count:06d}_cam{cam_id}.jpg"
            cv2.imwrite(str(self.recording_dir / "frames" / frame_filename), frame)

            # Store 2D pose data
            cam_data = {
                'camera_id': cam_id,
                'frame_filename': frame_filename,
                'detections': []
            }

            for pose in poses_all[i]:
                cam_data['detections'].append({
                    'bbox': pose['bbox'],
                    'keypoints': pose['keypoints'],  # (17, 3) array
                    'conf': pose['conf']
                })

            frame_data['camera_poses'].append(cam_data)

        # Save 3D reconstructions
        for pose1, pose2, skeleton_3d in reconstructions:
            frame_data['reconstructions_3d'].append({
                'keypoints_3d': skeleton_3d['keypoints_3d'],  # (17, 3) array
                'keypoints_conf': skeleton_3d['keypoints_conf'],  # (17,) array
                'camera_indices': [0, 1]  # Which cameras were used
            })

        # Save 3D visualization if available
        if self.last_3d_img is not None:
            view_filename = f"3d_view_{self.frame_count:06d}.jpg"
            cv2.imwrite(str(self.recording_dir / "3d_views" / view_filename), self.last_3d_img)

        self.recording_data.append(frame_data)

    def trace_event(self, name, phase, timestamp=None, category='default', args=None):
        """
        Add a trace event in Chrome Trace Event Format.

        Args:
            name: Event name
            phase: Event phase ('B' for begin, 'E' for end, 'X' for complete, 'i' for instant)
            timestamp: Timestamp in microseconds (None = now)
            category: Event category
            args: Additional arguments dict
        """
        if not self.trace_enabled:
            return

        if timestamp is None:
            timestamp = int((time.perf_counter() - self.trace_start_time) * 1e6)  # Convert to microseconds (integer)

        event = {
            'name': name,
            'cat': category,
            'ph': phase,
            'ts': timestamp,
            'pid': self.trace_process_id,
            'tid': self.trace_thread_id
        }

        if args:
            event['args'] = args

        self.trace_events.append(event)

    def trace_begin(self, name, category='default'):
        """Start a trace event."""
        if not self.trace_enabled:
            return None
        ts = int((time.perf_counter() - self.trace_start_time) * 1e6)
        self.trace_event(name, 'B', ts, category)
        return ts

    def trace_end(self, name, category='default'):
        """End a trace event."""
        if not self.trace_enabled:
            return
        ts = int((time.perf_counter() - self.trace_start_time) * 1e6)
        self.trace_event(name, 'E', ts, category)

    def trace_instant(self, name, category='default', args=None):
        """Add an instant trace event."""
        if not self.trace_enabled:
            return
        ts = int((time.perf_counter() - self.trace_start_time) * 1e6)
        self.trace_event(name, 'i', ts, category, args)

    def save_trace(self, filename='trace.json'):
        """Save trace events to Chrome Trace Format JSON file."""
        if not self.trace_enabled or not self.trace_events:
            return

        trace_data = {
            'traceEvents': self.trace_events,
            'displayTimeUnit': 'ms',
            'metadata': {
                'camera_ids': self.camera_ids,
                'resolution': f'{self.width}x{self.height}',
                'total_frames': self.frame_count
            }
        }

        with open(filename, 'w') as f:
            json.dump(trace_data, f)

        print(f"\n✓ Saved performance trace to {filename}")
        print(f"  View at: https://ui.perfetto.dev")
        print(f"  Or: chrome://tracing")

    def get_timing_summary(self):
        """Get average timing for each operation."""
        summary = {}
        for key, times in self.timing_stats.items():
            if len(times) > 0:
                summary[key] = {
                    'avg_ms': np.mean(times) * 1000,
                    'max_ms': np.max(times) * 1000,
                    'count': len(times)
                }
        return summary

    def print_timing_report(self):
        """Print detailed timing report."""
        summary = self.get_timing_summary()
        print("\n" + "="*60)
        print("PERFORMANCE PROFILING REPORT")
        print("="*60)
        print(f"{'Operation':<20} {'Avg (ms)':<12} {'Max (ms)':<12} {'% of Total'}")
        print("-"*60)

        total_avg = sum(s['avg_ms'] for s in summary.values())

        for key in ['capture', 'yolo_inference', 'reconstruction', 'drawing', '3d_rendering', 'recording', 'display']:
            if key in summary:
                s = summary[key]
                pct = (s['avg_ms'] / total_avg * 100) if total_avg > 0 else 0
                print(f"{key:<20} {s['avg_ms']:>10.2f}  {s['max_ms']:>10.2f}  {pct:>6.1f}%")

        print("-"*60)
        print(f"{'TOTAL':<20} {total_avg:>10.2f}")
        print(f"Theoretical max FPS: {1000/total_avg:.1f}" if total_avg > 0 else "N/A")
        print("="*60)

    def run_live(self, show_unmatched=True, fps_display=True, show_3d_plot=True, enable_profiling=False, enable_trace=False, flush_buffers=False, use_threading=True):
        """
        Run live YOLO pose estimation + 3D reconstruction.

        Args:
            show_unmatched: Show unmatched detections in gray
            fps_display: Display FPS counter
            show_3d_plot: Show real-time 3D visualization
            enable_profiling: Enable performance profiling
            enable_trace: Enable Perfetto trace generation
            flush_buffers: Flush camera buffers before each capture
            use_threading: Use threaded grab for parallel camera capture
        """
        self.profiling_enabled = enable_profiling
        self.trace_enabled = enable_trace

        if self.trace_enabled:
            self.trace_start_time = time.perf_counter()
            print("\n🔍 Perfetto trace recording enabled")
            print("   Trace will be saved to 'trace.json' on exit")
            print("   Using perf_counter for high-precision timestamps")

        print("\nStarting live pose reconstruction...")
        print("Controls:")
        print("  'q' - Quit")
        print("  's' - Save current frame snapshot")
        print("  'r' - Reset statistics")
        print("  'b' - BEGIN recording (saves all frames + data)")
        print("  'e' - END recording and save to disk")
        if enable_profiling:
            print("  'p' - Toggle profiling display")
        if show_3d_plot:
            print("  '3' - Toggle 3D visualization")
            print("  'a'/'d' - Rotate 3D view left/right")
            print("  'w'/'z' - Rotate 3D view up/down")
        print("="*60)

        # Setup 3D plot if requested
        if show_3d_plot:
            self.setup_3d_plot()

        last_time = time.time()
        fps = 0
        update_3d_interval = 1  # Update 3D plot every frame for real-time visualization
        show_profiling = enable_profiling  # Show profiling stats on screen

        try:
            while True:
                frame_start = time.time()

                # Frame event
                self.trace_begin(f'Frame {self.frame_count}', 'frame')

                # Capture frames
                self.trace_begin('Capture Frames', 'capture')
                t0 = time.time()
                frames = self.capture_frames(flush_buffers=flush_buffers, use_threading=use_threading)
                if frames is None:
                    print("Failed to capture frames")
                    break
                if self.profiling_enabled:
                    self.timing_stats['capture'].append(time.time() - t0)
                self.trace_end('Capture Frames', 'capture')

                # Make copies for drawing
                display_frames = [frame.copy() for frame in frames]

                # YOLO pose inference (batched)
                self.trace_begin('YOLO Inference', 'yolo')
                t0 = time.time()
                poses_all = self.run_yolo_pose_batch(frames)
                if self.profiling_enabled:
                    self.timing_stats['yolo_inference'].append(time.time() - t0)
                self.trace_end('YOLO Inference', 'yolo')

                # Log detection count
                total_detections = sum(len(poses) for poses in poses_all)
                self.trace_instant('Detections', 'stats', {'count': total_detections})

                # For 2 cameras: do stereo reconstruction
                self.trace_begin('3D Reconstruction', 'reconstruction')
                t0 = time.time()
                if self.num_cameras == 2:
                    reconstructed = self.reconstruct_3d_poses_stereo(
                        poses_all[0], poses_all[1], 0, 1
                    )
                    if self.profiling_enabled:
                        self.timing_stats['reconstruction'].append(time.time() - t0)
                    self.trace_end('3D Reconstruction', 'reconstruction')

                    # Collect 3D skeletons for visualization
                    skeletons_3d = [skeleton_3d for _, _, skeleton_3d in reconstructed]

                    # Track which poses were matched
                    matched_indices = [set(), set()]

                    # Draw matched poses with 3D info
                    self.trace_begin('Draw Skeletons', 'drawing')
                    t0 = time.time()
                    for pose1, pose2, skeleton_3d in reconstructed:
                        # Find indices
                        idx1 = poses_all[0].index(pose1) if pose1 in poses_all[0] else -1
                        idx2 = poses_all[1].index(pose2) if pose2 in poses_all[1] else -1

                        if idx1 >= 0:
                            matched_indices[0].add(idx1)
                        if idx2 >= 0:
                            matched_indices[1].add(idx2)

                        # Draw on both frames
                        draw_skeleton_2d(display_frames[0], pose1['keypoints'], color=(0, 255, 0))
                        self.visualize_3d_on_frame(display_frames[0], skeleton_3d,
                                                   pose1['bbox'], (0, 255, 0))

                        draw_skeleton_2d(display_frames[1], pose2['keypoints'], color=(0, 255, 0))
                        cv2.putText(display_frames[1], "MATCHED",
                                   (int(pose2['bbox'][0]), int(pose2['bbox'][1]) - 10),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

                    if self.profiling_enabled:
                        self.timing_stats['drawing'].append(time.time() - t0)
                    self.trace_end('Draw Skeletons', 'drawing')

                    # Draw unmatched poses in gray
                    if show_unmatched:
                        for i, poses in enumerate(poses_all):
                            for j, pose in enumerate(poses):
                                if j not in matched_indices[i]:
                                    draw_skeleton_2d(display_frames[i], pose['keypoints'],
                                                    color=(128, 128, 128))
                                    cv2.putText(display_frames[i], "Unmatched",
                                              (int(pose['bbox'][0]), int(pose['bbox'][1]) - 10),
                                              cv2.FONT_HERSHEY_SIMPLEX, 0.4, (128, 128, 128), 1)

                    # Record frame data if recording
                    if self.recording:
                        self.trace_begin('Record Frame', 'recording')
                    t0 = time.time()
                    self.record_frame(frames, poses_all, reconstructed)
                    if self.profiling_enabled and self.recording:
                        self.timing_stats['recording'].append(time.time() - t0)
                    if self.recording:
                        self.trace_end('Record Frame', 'recording')

                    # Update statistics
                    self.total_matches += len(reconstructed)

                # For 3+ cameras: do pairwise reconstruction
                elif self.num_cameras >= 3:
                    all_reconstructed = []
                    for i in range(1, self.num_cameras):
                        reconstructed = self.reconstruct_3d_poses_stereo(
                            poses_all[0], poses_all[i], 0, i
                        )
                        all_reconstructed.extend(reconstructed)

                        # Draw on frames
                        for pose1, pose2, skeleton_3d in reconstructed:
                            draw_skeleton_2d(display_frames[0], pose1['keypoints'], (0, 255, 0))
                            self.visualize_3d_on_frame(display_frames[0], skeleton_3d, pose1['bbox'])
                            draw_skeleton_2d(display_frames[i], pose2['keypoints'], (0, 255, 0))

                    # Collect 3D skeletons for visualization
                    skeletons_3d = [skeleton_3d for _, _, skeleton_3d in all_reconstructed]

                    # Record frame data if recording
                    self.record_frame(frames, poses_all, all_reconstructed)

                    self.total_matches += len(all_reconstructed)
                else:
                    skeletons_3d = []
                    # Record frame even if no reconstructions
                    self.record_frame(frames, poses_all, [])

                # Update statistics
                self.total_poses += sum(len(p) for p in poses_all)

                # Update 3D plot every frame for real-time visualization
                if show_3d_plot and self.show_3d and self.frame_count % update_3d_interval == 0:
                    if skeletons_3d:
                        # Render new 3D plot and cache it
                        self.trace_begin('3D Rendering', '3d_viz')
                        t0 = time.time()
                        plot_3d_img = self.update_3d_plot(skeletons_3d)
                        if plot_3d_img is not None:
                            self.last_3d_img = plot_3d_img
                        if self.profiling_enabled:
                            self.timing_stats['3d_rendering'].append(time.time() - t0)
                        self.trace_end('3D Rendering', '3d_viz')

                # Display 3D plot in separate window (show last rendered image)
                if show_3d_plot and self.show_3d and self.last_3d_img is not None:
                    cv2.imshow('3D Skeleton Reconstruction', self.last_3d_img)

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
                    cv2.putText(frame, f"People: {len(poses_all[i])}", (10, 60),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

                    # FPS
                    if fps_display:
                        cv2.putText(frame, f"FPS: {fps:.1f}", (10, frame.shape[0] - 10),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

                    # Profiling stats (on first camera only)
                    if self.profiling_enabled and show_profiling and i == 0:
                        summary = self.get_timing_summary()
                        y_pos = 90
                        cv2.putText(frame, "PROFILING:", (10, y_pos),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
                        y_pos += 25
                        for key in ['capture', 'yolo_inference', 'reconstruction', 'drawing', '3d_rendering']:
                            if key in summary:
                                ms = summary[key]['avg_ms']
                                cv2.putText(frame, f"{key[:10]}: {ms:.1f}ms", (10, y_pos),
                                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                                y_pos += 20

                # Combine frames for display (vertical stacking)
                self.trace_begin('Display Update', 'display')
                t0 = time.time()
                combined = np.vstack(display_frames)

                # Resize to fit screen if too large (max 900px height)
                max_height = 900
                if combined.shape[0] > max_height:
                    scale = max_height / combined.shape[0]
                    new_width = int(combined.shape[1] * scale)
                    combined = cv2.resize(combined, (new_width, max_height))

                # Global stats
                status_text = f"Frame: {self.frame_count} | 3D Matches: {self.total_matches}"
                if self.recording:
                    status_text += f" | 🔴 REC [{len(self.recording_data)}]"
                cv2.putText(combined, status_text,
                           (10, combined.shape[0] - 40),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255) if not self.recording else (0, 0, 255), 2)

                # Show
                cv2.imshow('Live YOLO Pose 3D Reconstruction', combined)
                if self.profiling_enabled:
                    self.timing_stats['display'].append(time.time() - t0)
                self.trace_end('Display Update', 'display')

                # End frame event
                self.trace_end(f'Frame {self.frame_count}', 'frame')

                # Increment frame counter AFTER trace_end so begin/end names match
                self.frame_count += 1

                # Handle keys
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q') or cv2.getWindowProperty('Live YOLO Pose 3D Reconstruction', cv2.WND_PROP_VISIBLE) < 1:
                    break
                elif key == ord('s'):
                    filename = f"pose_snapshot_{self.frame_count}.jpg"
                    cv2.imwrite(filename, combined)
                    print(f"Saved {filename}")
                elif key == ord('r'):
                    self.frame_count = 0
                    self.total_poses = 0
                    self.total_matches = 0
                    print("Statistics reset")
                elif key == ord('3') and show_3d_plot:
                    self.show_3d = not self.show_3d
                    if self.show_3d:
                        if self.fig_3d is None:
                            self.setup_3d_plot()
                        print("3D visualization enabled")
                    else:
                        cv2.destroyWindow('3D Skeleton Reconstruction')
                        print("3D visualization disabled")
                elif key == ord('a') and show_3d_plot and self.show_3d:
                    self.view_azim -= 5
                    print(f"3D view: azim={self.view_azim}°, elev={self.view_elev}°")
                elif key == ord('d') and show_3d_plot and self.show_3d:
                    self.view_azim += 5
                    print(f"3D view: azim={self.view_azim}°, elev={self.view_elev}°")
                elif key == ord('w') and show_3d_plot and self.show_3d:
                    self.view_elev = min(90, self.view_elev + 5)
                    print(f"3D view: azim={self.view_azim}°, elev={self.view_elev}°")
                elif key == ord('z') and show_3d_plot and self.show_3d:
                    self.view_elev = max(-90, self.view_elev - 5)
                    print(f"3D view: azim={self.view_azim}°, elev={self.view_elev}°")
                elif key == ord('b'):
                    if not self.recording:
                        self.start_recording()
                    else:
                        print("Already recording! Press 'e' to stop.")
                elif key == ord('e'):
                    if self.recording:
                        self.stop_recording()
                    else:
                        print("Not recording. Press 'b' to start.")
                elif key == ord('p') and self.profiling_enabled:
                    show_profiling = not show_profiling
                    print(f"Profiling display: {'ON' if show_profiling else 'OFF'}")

        finally:
            # Save trace file if enabled
            if self.trace_enabled:
                self.save_trace('trace.json')

            # Print profiling report if enabled
            if self.profiling_enabled:
                self.print_timing_report()

            # Save recording if still active
            if self.recording:
                print("\nSaving recording before exit...")
                self.stop_recording()
            # Cleanup
            for cap in self.caps:
                cap.release()
            cv2.destroyAllWindows()

            # Close matplotlib figure
            if self.fig_3d is not None:
                plt.close(self.fig_3d)

            # Print final statistics
            print("\n" + "="*60)
            print("SESSION STATISTICS")
            print("="*60)
            print(f"Total frames processed: {self.frame_count}")
            print(f"Total pose detections: {self.total_poses}")
            print(f"Total 3D matches: {self.total_matches}")
            if self.frame_count > 0:
                print(f"Avg poses/frame: {self.total_poses/self.frame_count:.1f}")
                print(f"Avg matches/frame: {self.total_matches/self.frame_count:.1f}")
            print("="*60)


def main():
    parser = argparse.ArgumentParser(
        description="Live multi-camera YOLO pose estimation + 3D reconstruction"
    )
    parser.add_argument("--cameras", type=int, nargs='+', required=True,
                       help="Camera device indices (e.g., 0 1 2)")
    parser.add_argument("--model", type=str, default="yolov8n-pose.pt",
                       help="YOLO pose model (default: yolov8n-pose.pt)")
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
    parser.add_argument("--no-3d", action='store_true',
                       help="Don't show 3D visualization window")
    parser.add_argument("--z-offset", type=float, default=0,
                       help="Z-axis offset in mm (e.g., camera height above ground, use negative if cameras are below skeletons)")
    parser.add_argument("--z-min", type=float, default=None,
                       help="Minimum Z-axis limit for 3D visualization in mm")
    parser.add_argument("--z-max", type=float, default=None,
                       help="Maximum Z-axis limit for 3D visualization in mm")
    parser.add_argument("--profile", action='store_true',
                       help="Enable performance profiling (press 'p' to toggle display)")
    parser.add_argument("--trace", action='store_true',
                       help="Enable Perfetto trace generation (saves trace.json)")
    parser.add_argument("--flush-buffers", action='store_true',
                       help="Flush camera buffers before each capture (fixes stale frames, adds ~5-10ms overhead)")
    parser.add_argument("--no-threading", action='store_true',
                       help="Disable threaded camera grab (for debugging; sequential grab is slower)")

    args = parser.parse_args()

    if len(args.cameras) < 2:
        print("Error: Need at least 2 cameras for 3D reconstruction")
        sys.exit(1)

    print("="*60)
    print("LIVE YOLO POSE 3D RECONSTRUCTION")
    print("="*60)

    try:
        # Create system
        system = LiveYOLOPose3D(
            camera_ids=args.cameras,
            yolo_model=args.model,
            calib_dir=args.calib_dir,
            width=args.width,
            height=args.height,
            z_offset=args.z_offset,
            z_min=args.z_min,
            z_max=args.z_max
        )

        # Run live
        system.run_live(
            show_unmatched=not args.hide_unmatched,
            fps_display=not args.no_fps,
            show_3d_plot=not args.no_3d,
            enable_profiling=args.profile,
            enable_trace=args.trace,
            flush_buffers=args.flush_buffers,
            use_threading=not args.no_threading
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
