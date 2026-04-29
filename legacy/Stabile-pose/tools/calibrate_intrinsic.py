#!/usr/bin/env python3
"""
Intrinsic Camera Calibration using ChArUco Board
Calibrates individual camera parameters (focal length, principal point, distortion).
"""

import cv2
import numpy as np
import pickle
import os
import sys
import argparse
from datetime import datetime


def _detect_charuco(gray, board, aruco_dict, detector_params, charuco_detector):
    """
    Detect ChArUco corners. Compatible with OpenCV 4.6 (old API) and 4.7+ (new API).
    Returns (marker_corners, marker_ids, charuco_corners, charuco_ids).
    Any of these may be None if detection failed.
    """
    if charuco_detector is not None:
        # OpenCV 4.7+: CharucoDetector returns charuco corners directly
        charuco_corners, charuco_ids, marker_corners, marker_ids = charuco_detector.detectBoard(gray)
        return marker_corners, marker_ids, charuco_corners, charuco_ids
    else:
        # OpenCV 4.6 and earlier
        corners, ids, _ = cv2.aruco.detectMarkers(gray, aruco_dict, parameters=detector_params)
        if ids is not None and len(ids) > 0:
            retval, charuco_corners, charuco_ids = cv2.aruco.interpolateCornersCharuco(
                corners, ids, gray, board
            )
            if retval and charuco_corners is not None:
                return corners, ids, charuco_corners, charuco_ids
        return None, None, None, None


class IntrinsicCalibrator:
    def __init__(self, camera_id, squares_x=7, squares_y=5, square_length=40.0, marker_length=30.0):
        """
        Initialize calibrator for a single camera.

        Args:
            camera_id: Camera device index
            squares_x: Number of squares in X
            squares_y: Number of squares in Y
            square_length: Square length in mm
            marker_length: Marker length in mm
        """
        self.camera_id = camera_id
        self.squares_x = squares_x
        self.squares_y = squares_y
        self.square_length = square_length
        self.marker_length = marker_length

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

        # Storage for calibration data
        self.all_charuco_corners = []
        self.all_charuco_ids = []
        self.image_size = None

        # Calibration results
        self.camera_matrix = None
        self.dist_coeffs = None
        self.calibration_error = None

    def capture_calibration_images(self, num_images=30, delay_frames=30, auto_delay=0):
        """
        Capture images for calibration.

        Args:
            num_images: Target number of valid calibration images
            delay_frames: Frames to wait between captures (manual mode)
            auto_delay: Seconds between auto-captures (0 = manual mode)
        """
        if sys.platform == "win32":
            cap = cv2.VideoCapture(self.camera_id, cv2.CAP_DSHOW)
        else:
            cap = cv2.VideoCapture(self.camera_id)
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open camera {self.camera_id}")

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        print(f"\nCapturing calibration images for Camera {self.camera_id}")
        print(f"Target: {num_images} valid images")
        print("Instructions:")
        print("  - Show the ChArUco board to the camera")
        print("  - Move it to different positions and angles")
        if auto_delay > 0:
            print(f"  - AUTO MODE: Capturing every {auto_delay} seconds")
            print("  - Press SPACE to capture manually, 'q' to finish")
        else:
            print("  - Press SPACE to capture, 'q' to finish")
        print("  - Try to cover all areas of the frame")

        captured_count = 0
        frame_count = 0
        can_capture = True
        
        # Auto-capture timing
        import time
        last_capture_time = time.time()
        auto_mode = auto_delay > 0

        try:
            while captured_count < num_images:
                ret, frame = cap.read()
                if not ret:
                    print("Failed to grab frame")
                    break

                if self.image_size is None:
                    self.image_size = (frame.shape[1], frame.shape[0])

                # Detect ChArUco board
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                marker_corners, marker_ids, charuco_corners, charuco_ids = _detect_charuco(
                    gray, self.board, self.aruco_dict, self.detector_params, self.charuco_detector
                )

                display = frame.copy()

                # Check if auto-capture should trigger
                should_auto_capture = False
                time_until_capture = 0
                if auto_mode and can_capture:
                    time_since_last = time.time() - last_capture_time
                    time_until_capture = auto_delay - time_since_last
                    if time_until_capture <= 0:
                        should_auto_capture = True

                if marker_ids is not None and len(marker_ids) > 0:
                    cv2.aruco.drawDetectedMarkers(display, marker_corners, marker_ids)

                if charuco_corners is not None and len(charuco_corners) > 4:
                    cv2.aruco.drawDetectedCornersCharuco(display, charuco_corners, charuco_ids)

                    status = f"Detected: {len(charuco_corners)} corners - "
                    if can_capture:
                        if auto_mode:
                            status += f"Auto-capture in {time_until_capture:.1f}s"
                            color = (0, 255, 0)
                        else:
                            status += "Press SPACE to capture"
                            color = (0, 255, 0)
                    else:
                        status += f"Wait... ({delay_frames - frame_count})"
                        color = (0, 165, 255)

                    cv2.putText(display, status, (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
                else:
                    cv2.putText(display, "No board detected", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

                # Display progress
                cv2.putText(display, f"Captured: {captured_count}/{num_images}", (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

                cv2.imshow(f'Calibration - Camera {self.camera_id}', display)

                key = cv2.waitKey(1) & 0xFF

                if key == ord('q') or cv2.getWindowProperty(f'Calibration - Camera {self.camera_id}', cv2.WND_PROP_VISIBLE) < 1:
                    break
                elif (key == ord(' ') and can_capture) or should_auto_capture:
                    if charuco_corners is not None and len(charuco_corners) > 4:
                            self.all_charuco_corners.append(charuco_corners)
                            self.all_charuco_ids.append(charuco_ids)
                            captured_count += 1
                            capture_type = "AUTO" if should_auto_capture else "Manual"
                            print(f"[{capture_type}] Captured image {captured_count}/{num_images} ({len(charuco_corners)} corners)")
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
            cap.release()
            cv2.destroyAllWindows()

        print(f"\nCapture complete: {len(self.all_charuco_corners)} images collected")

    def calibrate(self):
        """
        Perform camera calibration using collected images.

        Returns:
            Tuple of (camera_matrix, dist_coeffs, reprojection_error)
        """
        if len(self.all_charuco_corners) < 10:
            raise ValueError("Not enough calibration images. Need at least 10.")

        print(f"\nCalibrating camera {self.camera_id}...")
        print(f"Using {len(self.all_charuco_corners)} images")

        # Calibrate camera
        if hasattr(cv2.aruco, 'calibrateCameraCharuco'):
            # OpenCV 4.6 and earlier
            ret, camera_matrix, dist_coeffs, rvecs, tvecs = cv2.aruco.calibrateCameraCharuco(
                self.all_charuco_corners,
                self.all_charuco_ids,
                self.board,
                self.image_size,
                None,
                None
            )
        else:
            # OpenCV 4.7+: match image points then use standard calibrateCamera
            all_obj_pts, all_img_pts = [], []
            for corners, ids in zip(self.all_charuco_corners, self.all_charuco_ids):
                obj_pts, img_pts = self.board.matchImagePoints(corners, ids)
                if obj_pts is not None and len(obj_pts) >= 4:
                    all_obj_pts.append(obj_pts)
                    all_img_pts.append(img_pts)
            ret, camera_matrix, dist_coeffs, rvecs, tvecs = cv2.calibrateCamera(
                all_obj_pts, all_img_pts, self.image_size, None, None
            )

        self.camera_matrix = camera_matrix
        self.dist_coeffs = dist_coeffs
        self.calibration_error = ret

        print(f"\nCalibration complete!")
        print(f"Reprojection error: {ret:.4f} pixels")
        print(f"\nCamera Matrix:")
        print(camera_matrix)
        print(f"\nDistortion Coefficients:")
        print(dist_coeffs.ravel())

        return camera_matrix, dist_coeffs, ret

    def save_calibration(self, output_dir="calibration_data"):
        """
        Save calibration results to file.

        Args:
            output_dir: Directory to save calibration data
        """
        os.makedirs(output_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"camera_{self.camera_id}_intrinsic_{timestamp}.pkl"
        filepath = os.path.join(output_dir, filename)

        calibration_data = {
            'camera_id': self.camera_id,
            'camera_matrix': self.camera_matrix,
            'dist_coeffs': self.dist_coeffs,
            'image_size': self.image_size,
            'reprojection_error': self.calibration_error,
            'squares_x': self.squares_x,
            'squares_y': self.squares_y,
            'square_length': self.square_length,
            'marker_length': self.marker_length,
            'timestamp': timestamp
        }

        with open(filepath, 'wb') as f:
            pickle.dump(calibration_data, f)

        print(f"\nCalibration saved to: {filepath}")

        # Also save as latest
        latest_file = os.path.join(output_dir, f"camera_{self.camera_id}_intrinsic_latest.pkl")
        with open(latest_file, 'wb') as f:
            pickle.dump(calibration_data, f)

        print(f"Also saved as: {latest_file}")

        return filepath


def main():
    parser = argparse.ArgumentParser(description="Calibrate intrinsic camera parameters")
    parser.add_argument("camera_id", type=int, help="Camera device index (e.g., 0, 1, 2)")
    parser.add_argument("--squares-x", type=int, default=7, help="ChArUco board squares in X")
    parser.add_argument("--squares-y", type=int, default=5, help="ChArUco board squares in Y")
    parser.add_argument("--square-length", type=float, default=40.0, help="Square length in mm")
    parser.add_argument("--marker-length", type=float, default=30.0, help="Marker length in mm")
    parser.add_argument("--num-images", type=int, default=30, help="Number of calibration images to capture")
    parser.add_argument("--output-dir", type=str, default="calibration_data", help="Output directory")
    parser.add_argument("--auto-delay", type=float, default=0, help="Auto-capture delay in seconds (0 = manual mode)")

    args = parser.parse_args()

    # Create calibrator
    calibrator = IntrinsicCalibrator(
        camera_id=args.camera_id,
        squares_x=args.squares_x,
        squares_y=args.squares_y,
        square_length=args.square_length,
        marker_length=args.marker_length
    )

    # Capture images
    calibrator.capture_calibration_images(num_images=args.num_images, auto_delay=args.auto_delay)

    # Calibrate
    if len(calibrator.all_charuco_corners) >= 10:
        calibrator.calibrate()
        calibrator.save_calibration(output_dir=args.output_dir)
    else:
        print("\nNot enough valid images captured for calibration.")
        print("Please run again and capture more images.")


if __name__ == "__main__":
    main()
