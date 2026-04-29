#!/usr/bin/env python3
"""
Video Camera Stub for Testing

Provides a drop-in replacement for cv2.VideoCapture that reads from video files
instead of live cameras. Used for testing multi-camera pipelines with dataset videos.

Usage:
    from test.video_camera_stub import VideoCameraStub

    # Map camera IDs to video files
    stub = VideoCameraStub({
        0: 'test/datasets/mpi_inf_3dhp/S1/Seq1/imageSequence/video_5.avi',
        1: 'test/datasets/mpi_inf_3dhp/S1/Seq1/imageSequence/video_8.avi'
    })

    # Use like normal cv2.VideoCapture
    cap = stub.get_capture(0)
    ret, frame = cap.read()
"""

import cv2
import os
from pathlib import Path


class VideoCaptureMock:
    """Mock cv2.VideoCapture that reads from a video file."""

    def __init__(self, video_path, loop=True):
        """
        Initialize video capture from file.

        Args:
            video_path: Path to video file
            loop: If True, loop video when it reaches the end
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")

        self.video_path = video_path
        self.loop = loop
        self.cap = cv2.VideoCapture(video_path)

        if not self.cap.isOpened():
            raise RuntimeError(f"Cannot open video file: {video_path}")

        # Get original video properties
        self.original_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.original_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))

        # Target resolution (can be changed with set())
        self.target_width = self.original_width
        self.target_height = self.original_height

        print(f"Loaded video: {video_path}")
        print(f"  Resolution: {self.original_width}x{self.original_height}")
        print(f"  FPS: {self.fps:.1f}")
        print(f"  Total frames: {self.total_frames}")

    def isOpened(self):
        """Check if video is opened."""
        return self.cap.isOpened()

    def read(self):
        """Read next frame from video."""
        ret, frame = self.cap.read()

        # Loop video if enabled and we reached the end
        if not ret and self.loop:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret, frame = self.cap.read()

        # Resize if target resolution is different
        if ret and frame is not None:
            if (frame.shape[1] != self.target_width or
                frame.shape[0] != self.target_height):
                frame = cv2.resize(frame, (self.target_width, self.target_height))

        return ret, frame

    def grab(self):
        """Grab next frame (for synchronization)."""
        return self.cap.grab()

    def retrieve(self):
        """Retrieve grabbed frame."""
        ret, frame = self.cap.retrieve()

        # Resize if target resolution is different
        if ret and frame is not None:
            if (frame.shape[1] != self.target_width or
                frame.shape[0] != self.target_height):
                frame = cv2.resize(frame, (self.target_width, self.target_height))

        return ret, frame

    def set(self, prop_id, value):
        """Set video property."""
        if prop_id == cv2.CAP_PROP_FRAME_WIDTH:
            self.target_width = int(value)
            return True
        elif prop_id == cv2.CAP_PROP_FRAME_HEIGHT:
            self.target_height = int(value)
            return True
        elif prop_id == cv2.CAP_PROP_BUFFERSIZE:
            # Ignore buffer size for video files
            return True
        else:
            return self.cap.set(prop_id, value)

    def get(self, prop_id):
        """Get video property."""
        if prop_id == cv2.CAP_PROP_FRAME_WIDTH:
            return self.target_width
        elif prop_id == cv2.CAP_PROP_FRAME_HEIGHT:
            return self.target_height
        else:
            return self.cap.get(prop_id)

    def release(self):
        """Release video capture."""
        self.cap.release()


class VideoCameraStub:
    """
    Camera stub that maps camera IDs to video files.

    Example:
        stub = VideoCameraStub({
            0: 'path/to/video_5.avi',
            1: 'path/to/video_8.avi'
        })

        cap0 = stub.get_capture(0)  # Returns VideoCaptureMock for video_5.avi
        cap1 = stub.get_capture(1)  # Returns VideoCaptureMock for video_8.avi
    """

    def __init__(self, camera_video_map, loop=True):
        """
        Initialize video camera stub.

        Args:
            camera_video_map: Dict mapping camera IDs to video file paths
            loop: If True, loop videos when they reach the end
        """
        self.camera_video_map = camera_video_map
        self.loop = loop
        self.captures = {}

        print("\n" + "="*60)
        print("VIDEO CAMERA STUB - Using dataset videos instead of cameras")
        print("="*60)
        for cam_id, video_path in camera_video_map.items():
            print(f"Camera {cam_id} -> {video_path}")
        print("="*60 + "\n")

    def get_capture(self, camera_id):
        """
        Get video capture for specified camera ID.

        Args:
            camera_id: Camera ID (maps to video file)

        Returns:
            VideoCaptureMock instance
        """
        if camera_id not in self.camera_video_map:
            raise ValueError(f"No video mapped for camera ID {camera_id}")

        if camera_id not in self.captures:
            video_path = self.camera_video_map[camera_id]
            self.captures[camera_id] = VideoCaptureMock(video_path, self.loop)

        return self.captures[camera_id]

    def release_all(self):
        """Release all video captures."""
        for cap in self.captures.values():
            cap.release()


def create_mpi_stub(subject=1, sequence=1, views=(5, 8),
                    dataset_dir='test/datasets/mpi_inf_3dhp'):
    """
    Create a video stub for MPI-INF-3DHP dataset.

    Args:
        subject: Subject ID (1-8)
        sequence: Sequence ID (1-2)
        views: Tuple of camera view IDs to use (0-13)
        dataset_dir: Root directory of MPI-INF-3DHP dataset

    Returns:
        VideoCameraStub with cameras 0, 1, 2, ... mapped to specified views
    """
    dataset_path = Path(dataset_dir)
    seq_path = dataset_path / f'S{subject}' / f'Seq{sequence}' / 'imageSequence'

    if not seq_path.exists():
        raise FileNotFoundError(f"Dataset sequence not found: {seq_path}")

    # Map camera IDs (0, 1, 2, ...) to specified views
    camera_video_map = {}
    for i, view_id in enumerate(views):
        video_file = seq_path / f'video_{view_id}.avi'
        if not video_file.exists():
            raise FileNotFoundError(f"Video file not found: {video_file}")
        camera_video_map[i] = str(video_file)

    return VideoCameraStub(camera_video_map)
