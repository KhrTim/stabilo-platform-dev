#!/usr/bin/env python3
"""
Multi-Camera Extrinsic Calibration
Determines relative positions and orientations of multiple cameras.
"""

import platform
import cv2
import numpy as np
import pickle
import os
import sys
import argparse
from datetime import datetime
import glob

# Ensure project root is in sys.path so `tools.*` imports work when
# the script is run directly (not via pip install -e .)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)


def load_intrinsic_calibration(camera_id, calib_dir="calibration_data"):
    """
    Load intrinsic calibration for a camera.

    Args:
        camera_id: Camera device index
        calib_dir: Directory containing calibration files

    Returns:
        Dictionary with calibration data
    """
    filepath = os.path.join(calib_dir, f"camera_{camera_id}_intrinsic_latest.pkl")

    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Intrinsic calibration not found for camera {camera_id}. "
                               f"Please run calibrate_intrinsic.py first.")

    with open(filepath, 'rb') as f:
        calib_data = pickle.load(f)

    print(f"Loaded intrinsic calibration for camera {camera_id}")
    print(f"  Reprojection error: {calib_data['reprojection_error']:.4f} pixels")

    return calib_data


def _detect_charuco(gray, board, aruco_dict, detector_params, charuco_detector):
    """
    Detect ChArUco corners. Compatible with OpenCV 4.6 (old API) and 4.7+ (new API).
    Returns (marker_corners, marker_ids, charuco_corners, charuco_ids).
    Any of these may be None if detection failed.
    """
    if charuco_detector is not None:
        charuco_corners, charuco_ids, marker_corners, marker_ids = charuco_detector.detectBoard(gray)
        return marker_corners, marker_ids, charuco_corners, charuco_ids
    else:
        corners, ids, _ = cv2.aruco.detectMarkers(gray, aruco_dict, parameters=detector_params)
        if ids is not None and len(ids) > 0:
            retval, charuco_corners, charuco_ids = cv2.aruco.interpolateCornersCharuco(
                corners, ids, gray, board
            )
            if retval and charuco_corners is not None:
                return corners, ids, charuco_corners, charuco_ids
        return None, None, None, None


class MultiCameraExtrinsicCalibrator:
    def __init__(self, camera_ids, intrinsic_calibrations,
                 squares_x=7, squares_y=5, square_length=40.0, marker_length=30.0):
        """
        Initialize multi-camera extrinsic calibrator.

        Args:
            camera_ids: List of camera device indices
            intrinsic_calibrations: List of intrinsic calibration dicts
            squares_x: ChArUco board squares in X
            squares_y: ChArUco board squares in Y
            square_length: Square length in mm
            marker_length: Marker length in mm
        """
        self.camera_ids = camera_ids
        self.intrinsic_calibrations = intrinsic_calibrations
        self.num_cameras = len(camera_ids)

        # Create ArUco dictionary and ChArUco board
        self.aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_6X6_250)
        self.board = cv2.aruco.CharucoBoard(
            (squares_x, squares_y),
            square_length,
            marker_length,
            self.aruco_dict
        )
        self.detector_params = cv2.aruco.DetectorParameters()
        # OpenCV 4.7+ uses CharucoDetector; keep None for 4.6 fallback
        if hasattr(cv2.aruco, 'CharucoDetector'):
            self.charuco_detector = cv2.aruco.CharucoDetector(self.board)
        else:
            self.charuco_detector = None

        # Storage for synchronized captures
        self.synchronized_captures = []

        # Results
        self.extrinsic_params = {}

    def capture_synchronized_images(self, num_images=30, delay_frames=30, auto_delay=0):
        """
        Capture synchronized images from all cameras.

        Args:
            num_images: Number of synchronized image sets to capture
            delay_frames: Frames to wait between captures (manual mode)
            auto_delay: Seconds between auto-captures (0 = manual mode)
        """
        # Open all cameras with the best backend for the current OS
        from tools.calibration.camera import open_camera
        caps = []
        is_windows = platform.system() == "Windows"
        for cam_id in self.camera_ids:
            if is_windows:
                cap = cv2.VideoCapture(cam_id, cv2.CAP_DSHOW)
                backend_name = "DirectShow"
            else:
                cap = cv2.VideoCapture(cam_id, cv2.CAP_V4L2)
                backend_name = "V4L2"
            if not cap.isOpened():
                raise RuntimeError(f"Cannot open camera {cam_id}")

            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            cap.set(cv2.CAP_PROP_FPS, 30)

            caps.append(cap)
            print(f"Opened camera {cam_id} with {backend_name} backend")

        # Warm up cameras (important for USB cameras)
        import time
        print("Warming up cameras...")
        time.sleep(2)

        # Discard first frames and verify cameras work
        print("Flushing camera buffers...")
        for i, cap in enumerate(caps):
            # First use read() to verify camera actually works
            ret, _ = cap.read()
            if not ret:
                hint = (f"Try: v4l2-ctl -d /dev/video{self.camera_ids[i]} --list-formats-ext"
                        if platform.system() != "Windows"
                        else "Check Device Manager for camera driver issues")
                raise RuntimeError(
                    f"Camera {self.camera_ids[i]} opened but cannot read frames. {hint}"
                )

            # Now flush remaining buffer with grab (faster)
            for j in range(5):
                cap.grab()
            print(f"  Camera {self.camera_ids[i]}: Ready")

        print(f"\nCapturing synchronized images from {self.num_cameras} cameras")
        print(f"Target: {num_images} synchronized sets")
        print("Instructions:")
        print("  - Show the ChArUco board to ALL cameras simultaneously")
        print("  - Move it to different positions and angles")
        if auto_delay > 0:
            print(f"  - AUTO MODE: Capturing every {auto_delay} seconds")
            print("  - Press SPACE to capture manually, 'q' to finish")
        else:
            print("  - Press SPACE to capture, 'q' to finish")
        print("  - Ensure the board is visible in ALL cameras")

        captured_count = 0
        frame_count = 0
        can_capture = True

        # Auto-capture timing
        last_capture_time = time.time()
        auto_mode = auto_delay > 0

        try:
            while captured_count < num_images:
                # Read from all cameras
                frames = []
                all_valid = True

                for i, cap in enumerate(caps):
                    ret, frame = cap.read()
                    if not ret:
                        print(f"ERROR: Camera {self.camera_ids[i]} failed to read frame!")
                        all_valid = False
                        break
                    frames.append(frame)

                if not all_valid:
                    print("Failed to grab frames from all cameras - exiting")
                    print("Try running: python test_cameras_sync.py to verify both cameras work")
                    break

                # Detect ChArUco board in all frames
                detections = []
                display_frames = []

                for i, frame in enumerate(frames):
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    marker_corners, marker_ids, charuco_corners, charuco_ids = _detect_charuco(
                        gray, self.board, self.aruco_dict, self.detector_params, self.charuco_detector
                    )

                    display = frame.copy()

                    if marker_ids is not None and len(marker_ids) > 0:
                        cv2.aruco.drawDetectedMarkers(display, marker_corners, marker_ids)

                    if charuco_corners is not None and len(charuco_corners) > 4:
                        cv2.aruco.drawDetectedCornersCharuco(display, charuco_corners, charuco_ids)
                        detections.append({
                            'corners': charuco_corners,
                            'ids': charuco_ids,
                            'frame': frame,
                            'gray': gray
                        })
                    else:
                        detections.append(None)

                    # Add camera label and detection status
                    status = f"Cam {self.camera_ids[i]}: "
                    if detections[i] is not None:
                        status += f"{len(detections[i]['corners'])} corners"
                        color = (0, 255, 0)
                    else:
                        status += "Not detected"
                        color = (0, 0, 255)

                    cv2.putText(display, status, (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

                    display_frames.append(display)

                # Check if all cameras detected the board
                all_detected = all(d is not None for d in detections)

                # Check if auto-capture should trigger
                should_auto_capture = False
                time_until_capture = 0
                if auto_mode and can_capture and all_detected:
                    time_since_last = time.time() - last_capture_time
                    time_until_capture = auto_delay - time_since_last
                    if time_until_capture <= 0:
                        should_auto_capture = True

                # Arrange display (vertical stacking)
                if len(display_frames) == 2:
                    combined = np.vstack(display_frames)
                else:  # 3 cameras
                    combined = np.vstack(display_frames)

                # Resize to fit screen if too large (max 900px height)
                max_height = 900
                if combined.shape[0] > max_height:
                    scale = max_height / combined.shape[0]
                    new_width = int(combined.shape[1] * scale)
                    combined = cv2.resize(combined, (new_width, max_height))

                # Add global status
                if all_detected:
                    if can_capture:
                        if auto_mode:
                            status_text = f"Auto-capture in {time_until_capture:.1f}s"
                            status_color = (0, 255, 0)
                        else:
                            status_text = "All cameras ready - Press SPACE"
                            status_color = (0, 255, 0)
                    else:
                        status_text = f"Wait... ({delay_frames - frame_count})"
                        status_color = (0, 165, 255)
                else:
                    status_text = "Board must be visible in ALL cameras"
                    status_color = (0, 0, 255)

                cv2.putText(combined, status_text, (10, combined.shape[0] - 50),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.0, status_color, 2)
                cv2.putText(combined, f"Captured: {captured_count}/{num_images}",
                           (10, combined.shape[0] - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)

                cv2.imshow('Multi-Camera Extrinsic Calibration', combined)

                key = cv2.waitKey(1) & 0xFF

                if key == ord('q') or cv2.getWindowProperty('Multi-Camera Extrinsic Calibration', cv2.WND_PROP_VISIBLE) < 1:
                    break
                elif (key == ord(' ') and can_capture and all_detected) or should_auto_capture:
                    self.synchronized_captures.append(detections)
                    captured_count += 1
                    capture_type = "AUTO" if should_auto_capture else "Manual"
                    print(f"[{capture_type}] Captured synchronized set {captured_count}/{num_images}")
                    can_capture = False
                    frame_count = 0
                    last_capture_time = time.time()

                # Delay counter
                if not can_capture:
                    frame_count += 1
                    if frame_count >= delay_frames:
                        can_capture = True
                        frame_count = 0

        finally:
            for cap in caps:
                cap.release()
            cv2.destroyAllWindows()

        print(f"\nCapture complete: {len(self.synchronized_captures)} synchronized sets collected")

    def calibrate_stereo_pair(self, cam_idx1, cam_idx2):
        """
        Calibrate stereo pair (relative pose between two cameras).

        Args:
            cam_idx1: Index of first camera in camera_ids list
            cam_idx2: Index of second camera in camera_ids list

        Returns:
            Dictionary with rotation, translation, and other stereo parameters
        """
        print(f"\nCalibrating stereo pair: Camera {self.camera_ids[cam_idx1]} <-> Camera {self.camera_ids[cam_idx2]}")

        # Prepare object points and image points
        obj_points = []
        img_points1 = []
        img_points2 = []

        for capture in self.synchronized_captures:
            if capture[cam_idx1] is None or capture[cam_idx2] is None:
                continue

            # Get ChArUco corner IDs from both cameras
            ids1 = capture[cam_idx1]['ids'].ravel()
            ids2 = capture[cam_idx2]['ids'].ravel()
            corners1 = capture[cam_idx1]['corners']
            corners2 = capture[cam_idx2]['corners']

            # Find common corner IDs visible in both cameras
            common_ids = np.intersect1d(ids1, ids2)

            if len(common_ids) < 4:
                # Need at least 4 common points for stereo calibration
                continue

            # Get indices of common corners in each camera's detection
            indices1 = np.array([np.where(ids1 == cid)[0][0] for cid in common_ids])
            indices2 = np.array([np.where(ids2 == cid)[0][0] for cid in common_ids])

            # Extract common corners and object points
            common_corners1 = corners1[indices1]
            common_corners2 = corners2[indices2]
            obj_pts = self.board.getChessboardCorners()[common_ids]

            obj_points.append(obj_pts)
            img_points1.append(common_corners1)
            img_points2.append(common_corners2)

        print(f"Using {len(obj_points)} synchronized captures with common corners")

        if len(obj_points) < 10:
            raise ValueError(
                f"Not enough valid captures with common corners ({len(obj_points)} found). "
                f"Need at least 10. Ensure the ChArUco board is fully visible in BOTH cameras."
            )

        if len(obj_points) < len(self.synchronized_captures) * 0.5:
            print(f"Warning: Only {len(obj_points)}/{len(self.synchronized_captures)} captures had sufficient common corners")
            print("Tip: Ensure the ChArUco board is fully visible in both cameras during capture")

        # Get intrinsic parameters
        K1 = self.intrinsic_calibrations[cam_idx1]['camera_matrix']
        D1 = self.intrinsic_calibrations[cam_idx1]['dist_coeffs']
        K2 = self.intrinsic_calibrations[cam_idx2]['camera_matrix']
        D2 = self.intrinsic_calibrations[cam_idx2]['dist_coeffs']
        image_size = self.intrinsic_calibrations[cam_idx1]['image_size']

        # Perform stereo calibration
        flags = cv2.CALIB_FIX_INTRINSIC

        ret, K1, D1, K2, D2, R, T, E, F = cv2.stereoCalibrate(
            obj_points, img_points1, img_points2,
            K1, D1, K2, D2,
            image_size,
            criteria=(cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 1e-5),
            flags=flags
        )

        print(f"Stereo calibration RMS error: {ret:.4f}")
        print(f"\nRotation matrix:")
        print(R)
        print(f"\nTranslation vector (mm):")
        print(T.ravel())
        print(f"Distance between cameras: {np.linalg.norm(T):.2f} mm")

        # Convert rotation matrix to Rodrigues (axis-angle)
        rvec, _ = cv2.Rodrigues(R)

        return {
            'rotation_matrix': R,
            'rotation_vector': rvec,
            'translation': T,
            'essential_matrix': E,
            'fundamental_matrix': F,
            'rms_error': ret,
            'camera1_id': self.camera_ids[cam_idx1],
            'camera2_id': self.camera_ids[cam_idx2]
        }

    def calibrate_all_pairs(self):
        """
        Calibrate all camera pairs.
        """
        if len(self.synchronized_captures) < 10:
            raise ValueError("Not enough synchronized captures. Need at least 10.")

        # Calibrate all pairs
        for i in range(self.num_cameras):
            for j in range(i + 1, self.num_cameras):
                pair_key = f"cam{self.camera_ids[i]}_to_cam{self.camera_ids[j]}"
                self.extrinsic_params[pair_key] = self.calibrate_stereo_pair(i, j)

        return self.extrinsic_params

    def save_calibration(self, output_dir="calibration_data"):
        """
        Save extrinsic calibration results.
        """
        os.makedirs(output_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        camera_ids_str = "_".join(map(str, self.camera_ids))
        filename = f"multicam_{camera_ids_str}_extrinsic_{timestamp}.pkl"
        filepath = os.path.join(output_dir, filename)

        calibration_data = {
            'camera_ids': self.camera_ids,
            'extrinsic_params': self.extrinsic_params,
            'num_captures': len(self.synchronized_captures),
            'timestamp': timestamp
        }

        with open(filepath, 'wb') as f:
            pickle.dump(calibration_data, f)

        print(f"\nExtrinsic calibration saved to: {filepath}")

        # Also save as latest
        latest_file = os.path.join(output_dir, f"multicam_{camera_ids_str}_extrinsic_latest.pkl")
        with open(latest_file, 'wb') as f:
            pickle.dump(calibration_data, f)

        print(f"Also saved as: {latest_file}")

        return filepath


def main():
    parser = argparse.ArgumentParser(description="Multi-camera extrinsic calibration")
    parser.add_argument("camera_ids", type=int, nargs='+',
                       help="Camera device indices (e.g., 0 1 2 for three cameras)")
    parser.add_argument("--squares-x", type=int, default=7, help="ChArUco board squares in X")
    parser.add_argument("--squares-y", type=int, default=5, help="ChArUco board squares in Y")
    parser.add_argument("--square-length", type=float, default=40.0, help="Square length in mm")
    parser.add_argument("--marker-length", type=float, default=30.0, help="Marker length in mm")
    parser.add_argument("--num-images", type=int, default=30, help="Number of synchronized captures")
    parser.add_argument("--calib-dir", type=str, default="calibration_data",
                       help="Directory with intrinsic calibrations")
    parser.add_argument("--auto-delay", type=float, default=0, help="Auto-capture delay in seconds (0 = manual mode)")

    args = parser.parse_args()

    if len(args.camera_ids) < 2:
        print("Error: Need at least 2 cameras for extrinsic calibration")
        return

    if len(args.camera_ids) > 3:
        print("Warning: More than 3 cameras specified. This script is optimized for 2-3 cameras.")

    # Load intrinsic calibrations
    print("Loading intrinsic calibrations...")
    intrinsic_calibrations = []
    for cam_id in args.camera_ids:
        try:
            calib = load_intrinsic_calibration(cam_id, args.calib_dir)
            intrinsic_calibrations.append(calib)
        except FileNotFoundError as e:
            print(f"\nError: {e}")
            print(f"Please run: python calibrate_intrinsic.py {cam_id}")
            return

    # Create calibrator
    calibrator = MultiCameraExtrinsicCalibrator(
        camera_ids=args.camera_ids,
        intrinsic_calibrations=intrinsic_calibrations,
        squares_x=args.squares_x,
        squares_y=args.squares_y,
        square_length=args.square_length,
        marker_length=args.marker_length
    )

    # Capture synchronized images
    calibrator.capture_synchronized_images(num_images=args.num_images, auto_delay=args.auto_delay)

    # Calibrate
    if len(calibrator.synchronized_captures) >= 10:
        calibrator.calibrate_all_pairs()
        calibrator.save_calibration(output_dir=args.calib_dir)
    else:
        print("\nNot enough synchronized captures for calibration.")
        print("Please run again and capture more images.")


if __name__ == "__main__":
    main()
