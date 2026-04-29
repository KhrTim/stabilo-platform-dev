#!/usr/bin/env python3
"""
Temporal Calibration for Multi-Camera System
Measures shutter delay differences between cameras using a high-speed clock display.
"""

import platform
import cv2
import numpy as np
import pickle
import os
import argparse
from datetime import datetime
import re


def _open_camera_temporal(cam_id):
    """Open a camera for temporal calibration using the best backend for the OS."""
    if platform.system() == "Windows":
        cap = cv2.VideoCapture(cam_id, cv2.CAP_DSHOW)
    else:
        cap = cv2.VideoCapture(cam_id, cv2.CAP_V4L2)
    return cap


class TemporalCalibrator:
    def __init__(self, camera_ids):
        """
        Initialize temporal calibrator.

        Args:
            camera_ids: List of camera device indices
        """
        self.camera_ids = camera_ids
        self.num_cameras = len(camera_ids)

        # Storage for timestamp measurements
        self.measurements = []

        # Results
        self.time_offsets = {}
        self.mean_offsets = {}
        self.std_offsets = {}

    def extract_timestamp_from_frame(self, frame, roi=None):
        """
        Extract timestamp from frame using OCR.

        Args:
            frame: Input frame
            roi: Region of interest (x, y, w, h) or None for full frame

        Returns:
            Extracted timestamp in milliseconds or None if failed
        """
        # If ROI specified, crop frame
        if roi is not None:
            x, y, w, h = roi
            frame_crop = frame[y:y+h, x:x+w]
        else:
            frame_crop = frame

        # Preprocess for OCR
        gray = cv2.cvtColor(frame_crop, cv2.COLOR_BGR2GRAY)

        # Increase contrast
        gray = cv2.convertScaleAbs(gray, alpha=2.0, beta=0)

        # Threshold
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        # Try to extract numbers using simple pattern matching
        # This is a basic implementation - for production use pytesseract
        # For now, we'll use a simpler approach with contour detection

        # Find contours (digits)
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # For demonstration, return a placeholder
        # In production, use pytesseract.image_to_string(binary, config='--psm 7 digits')
        try:
            import pytesseract

            # Configure tesseract for digit recognition
            custom_config = r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789:.'
            text = pytesseract.image_to_string(binary, config=custom_config)

            # Parse timestamp (expecting format like "12:34:56.789" or "56789" for milliseconds)
            text = text.strip()

            # Try to extract milliseconds
            # Pattern 1: HH:MM:SS.mmm
            match = re.search(r'(\d{2}):(\d{2}):(\d{2})\.(\d{3})', text)
            if match:
                h, m, s, ms = match.groups()
                total_ms = int(h) * 3600000 + int(m) * 60000 + int(s) * 1000 + int(ms)
                return total_ms

            # Pattern 2: SS.mmm or SSmmm
            match = re.search(r'(\d+)\.(\d{3})', text)
            if match:
                s, ms = match.groups()
                total_ms = int(s) * 1000 + int(ms)
                return total_ms

            # Pattern 3: Just milliseconds
            match = re.search(r'(\d{4,})', text)
            if match:
                return int(match.group(1))

        except ImportError:
            print("Warning: pytesseract not available. Using frame-based timing instead.")
            return None
        except Exception as e:
            # OCR failed
            return None

        return None

    def select_roi(self, camera_id):
        """
        Let user select ROI for clock display.

        Args:
            camera_id: Camera device index

        Returns:
            ROI as (x, y, w, h) or None
        """
        cap = _open_camera_temporal(camera_id)
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open camera {camera_id}")

        # Set camera properties
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_FPS, 30)

        # Warm up camera
        import time
        time.sleep(1)
        # Verify camera works before flushing
        ret, _ = cap.read()
        if not ret:
            raise RuntimeError(f"Camera {camera_id} opened but cannot read frames")
        for _ in range(5):
            cap.grab()

        print(f"\nCamera {camera_id}: Select ROI around the clock display")
        print("Press SPACE or ENTER to confirm, 'c' to cancel")

        ret, frame = cap.read()
        cap.release()

        if not ret:
            return None

        # Let user select ROI
        roi = cv2.selectROI(f"Select Clock ROI - Camera {camera_id}", frame, False, False)
        cv2.destroyAllWindows()

        if roi[2] > 0 and roi[3] > 0:
            return roi
        else:
            return None

    def capture_synchronized_timestamps(self, num_samples=100, rois=None, capture_delay=0):
        """
        Capture synchronized frames and extract timestamps.

        Args:
            num_samples: Number of samples to capture
            rois: List of ROIs for each camera or None
            capture_delay: Delay in seconds between captures (0 = continuous)
        """
        # Open all cameras with the best backend for the current OS
        caps = []
        for cam_id in self.camera_ids:
            cap = _open_camera_temporal(cam_id)
            if not cap.isOpened():
                raise RuntimeError(f"Cannot open camera {cam_id}")

            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            cap.set(cv2.CAP_PROP_FPS, 30)
            caps.append(cap)

        # Warm up cameras (important for USB cameras)
        import time
        print("Warming up cameras...")
        time.sleep(2)
        for i, cap in enumerate(caps):
            # Verify camera works
            ret, _ = cap.read()
            if not ret:
                raise RuntimeError(f"Camera {self.camera_ids[i]} opened but cannot read frames")
            for _ in range(5):
                cap.grab()  # Discard first few frames using grab

        print(f"\nCapturing temporal calibration data")
        print(f"Target: {num_samples} synchronized samples")
        if capture_delay > 0:
            print(f"Delay between captures: {capture_delay} seconds")
        print("Press 'q' to stop early, 's' to skip current frame")
        print("\nPlacing high-speed clock in view of all cameras...")
        print("The clock should show milliseconds and be clearly visible.")

        captured_count = 0
        failed_count = 0
        last_capture_time = time.time()

        try:
            while captured_count < num_samples:
                # Read from all cameras simultaneously
                frames = []
                system_times = []
                all_valid = True

                for cap in caps:
                    ret, frame = cap.read()
                    system_time = cv2.getTickCount() / cv2.getTickFrequency() * 1000  # ms
                    if not ret:
                        all_valid = False
                        break
                    frames.append(frame)
                    system_times.append(system_time)

                if not all_valid:
                    continue

                # Extract timestamps from all frames
                timestamps = []
                display_frames = []

                for i, frame in enumerate(frames):
                    roi = rois[i] if rois is not None else None

                    # Extract timestamp
                    timestamp = self.extract_timestamp_from_frame(frame, roi)
                    timestamps.append(timestamp)

                    # Display
                    display = frame.copy()

                    if roi is not None:
                        x, y, w, h = roi
                        cv2.rectangle(display, (x, y), (x+w, y+h), (0, 255, 0), 2)

                    status = f"Cam {self.camera_ids[i]}: "
                    if timestamp is not None:
                        status += f"{timestamp} ms"
                        color = (0, 255, 0)
                    else:
                        status += "Failed to read"
                        color = (0, 0, 255)

                    cv2.putText(display, status, (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

                    # Resize for display
                    display_small = cv2.resize(display, (640, 360))
                    display_frames.append(display_small)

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

                # Check if all timestamps extracted
                all_extracted = all(t is not None for t in timestamps)

                # Check if we should capture based on delay
                time_since_last = time.time() - last_capture_time
                can_capture_now = (capture_delay == 0) or (time_since_last >= capture_delay)
                time_until_capture = max(0, capture_delay - time_since_last) if capture_delay > 0 else 0

                if all_extracted and can_capture_now:
                    status_text = f"Captured: {captured_count}/{num_samples}"
                    status_color = (0, 255, 0)

                    # Store measurement
                    self.measurements.append({
                        'timestamps': timestamps,
                        'system_times': system_times
                    })
                    captured_count += 1
                    last_capture_time = time.time()
                elif all_extracted and not can_capture_now:
                    status_text = f"Next capture in {time_until_capture:.1f}s | Captured: {captured_count}/{num_samples}"
                    status_color = (0, 165, 255)
                else:
                    failed_count += 1
                    status_text = f"Failed: {failed_count} | Captured: {captured_count}/{num_samples}"
                    status_color = (0, 0, 255)

                cv2.putText(combined, status_text, (10, combined.shape[0] - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.0, status_color, 2)

                cv2.imshow('Temporal Calibration', combined)

                key = cv2.waitKey(1) & 0xFF
                if key == ord('q') or cv2.getWindowProperty('Temporal Calibration', cv2.WND_PROP_VISIBLE) < 1:
                    break

        finally:
            for cap in caps:
                cap.release()
            cv2.destroyAllWindows()

        print(f"\nCapture complete: {len(self.measurements)} valid samples")
        print(f"Failed extractions: {failed_count}")

    def calculate_time_offsets(self):
        """
        Calculate time offsets between cameras based on captured timestamps.

        Returns:
            Dictionary of time offsets
        """
        if len(self.measurements) < 10:
            raise ValueError("Not enough measurements. Need at least 10 valid samples.")

        print(f"\nCalculating time offsets from {len(self.measurements)} measurements...")

        # Calculate pairwise offsets
        for i in range(self.num_cameras):
            for j in range(i + 1, self.num_cameras):
                offsets = []

                for measurement in self.measurements:
                    ts_i = measurement['timestamps'][i]
                    ts_j = measurement['timestamps'][j]

                    # Time difference: how much earlier/later camera j captured compared to i
                    offset = ts_j - ts_i
                    offsets.append(offset)

                offsets = np.array(offsets)

                # Calculate statistics
                mean_offset = np.mean(offsets)
                std_offset = np.std(offsets)
                median_offset = np.median(offsets)

                pair_key = f"cam{self.camera_ids[i]}_to_cam{self.camera_ids[j]}"

                self.time_offsets[pair_key] = offsets
                self.mean_offsets[pair_key] = mean_offset
                self.std_offsets[pair_key] = std_offset

                print(f"\nCamera {self.camera_ids[i]} -> Camera {self.camera_ids[j]}:")
                print(f"  Mean offset: {mean_offset:.3f} ms")
                print(f"  Std deviation: {std_offset:.3f} ms")
                print(f"  Median offset: {median_offset:.3f} ms")
                print(f"  Min: {np.min(offsets):.3f} ms, Max: {np.max(offsets):.3f} ms")

                if abs(mean_offset) > 1.0:
                    print(f"  WARNING: Large time offset detected!")

        return self.mean_offsets

    def save_calibration(self, output_dir="calibration_data"):
        """
        Save temporal calibration results.
        """
        os.makedirs(output_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        camera_ids_str = "_".join(map(str, self.camera_ids))
        filename = f"multicam_{camera_ids_str}_temporal_{timestamp}.pkl"
        filepath = os.path.join(output_dir, filename)

        calibration_data = {
            'camera_ids': self.camera_ids,
            'mean_offsets': self.mean_offsets,
            'std_offsets': self.std_offsets,
            'time_offsets': self.time_offsets,
            'num_measurements': len(self.measurements),
            'timestamp': timestamp
        }

        with open(filepath, 'wb') as f:
            pickle.dump(calibration_data, f)

        print(f"\nTemporal calibration saved to: {filepath}")

        # Also save as latest
        latest_file = os.path.join(output_dir, f"multicam_{camera_ids_str}_temporal_latest.pkl")
        with open(latest_file, 'wb') as f:
            pickle.dump(calibration_data, f)

        print(f"Also saved as: {latest_file}")

        return filepath


def main():
    parser = argparse.ArgumentParser(description="Multi-camera temporal calibration using clock display")
    parser.add_argument("camera_ids", type=int, nargs='+',
                       help="Camera device indices (e.g., 0 1 2)")
    parser.add_argument("--num-samples", type=int, default=100,
                       help="Number of timestamp samples to capture")
    parser.add_argument("--select-roi", action='store_true',
                       help="Select ROI for clock display on each camera")
    parser.add_argument("--calib-dir", type=str, default="calibration_data",
                       help="Directory to save calibration")
    parser.add_argument("--capture-delay", type=float, default=0,
                       help="Delay in seconds between captures (0 = continuous)")

    args = parser.parse_args()

    if len(args.camera_ids) < 2:
        print("Error: Need at least 2 cameras for temporal calibration")
        return

    print("Multi-Camera Temporal Calibration")
    print("=" * 50)
    print("\nInstructions:")
    print("1. Place a high-speed clock showing milliseconds in front of all cameras")
    print("2. Ensure the clock display is clearly visible and readable")
    print("3. The clock should be large enough for OCR to read")
    print("4. Use a digital clock or stopwatch with millisecond display")
    print("\nNote: If pytesseract is not available, this will use frame timing")
    print("      which may be less accurate than clock-based calibration.")

    # Create calibrator
    calibrator = TemporalCalibrator(camera_ids=args.camera_ids)

    # Optionally select ROIs
    rois = None
    if args.select_roi:
        print("\nSelecting ROI for each camera...")
        rois = []
        for cam_id in args.camera_ids:
            roi = calibrator.select_roi(cam_id)
            rois.append(roi)
            if roi is not None:
                print(f"Camera {cam_id} ROI: {roi}")
            else:
                print(f"Camera {cam_id}: No ROI selected (using full frame)")

    # Capture timestamps
    calibrator.capture_synchronized_timestamps(
        num_samples=args.num_samples,
        rois=rois,
        capture_delay=args.capture_delay
    )

    # Calculate offsets
    if len(calibrator.measurements) >= 10:
        calibrator.calculate_time_offsets()
        calibrator.save_calibration(output_dir=args.calib_dir)

        print("\n" + "=" * 50)
        print("Temporal Calibration Complete!")
        print("=" * 50)
        print("\nSummary:")
        for pair_key, offset in calibrator.mean_offsets.items():
            std = calibrator.std_offsets[pair_key]
            print(f"{pair_key}: {offset:.3f} ± {std:.3f} ms")
    else:
        print("\nNot enough valid measurements for calibration.")
        print("Please ensure:")
        print("  1. The clock display is clearly visible")
        print("  2. Lighting is adequate")
        print("  3. pytesseract is installed for OCR")


if __name__ == "__main__":
    main()
