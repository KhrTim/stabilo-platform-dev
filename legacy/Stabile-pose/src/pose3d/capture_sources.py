"""Capture source abstractions for camera and video inputs."""

import platform
import sys
from abc import ABC, abstractmethod
from typing import List
import cv2


class CaptureSource(ABC):
    """Abstract base class for camera capture sources."""

    @abstractmethod
    def open(self, camera_ids: List[int], width: int, height: int) -> List[cv2.VideoCapture]:
        """Open capture devices and return list of VideoCapture objects.

        Args:
            camera_ids: List of camera identifiers
            width: Frame width in pixels
            height: Frame height in pixels

        Returns:
            List of cv2.VideoCapture objects ready for reading
        """
        pass

    @abstractmethod
    def get_camera_ids(self) -> List[int]:
        """Return list of camera IDs for this capture source."""
        pass


def _open_camera(cam_id: int, width: int, height: int) -> cv2.VideoCapture:
    """Open a single camera with the appropriate backend for the current OS."""
    if platform.system() == "Windows":
        # DirectShow backend works best for USB cameras on Windows
        cap = cv2.VideoCapture(cam_id, cv2.CAP_DSHOW)
    else:
        # Try V4L2 first on Linux, fall back to any
        cap = cv2.VideoCapture(cam_id, cv2.CAP_V4L2)
        if not cap.isOpened():
            cap = cv2.VideoCapture(cam_id)

    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M', 'J', 'P', 'G'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    cap.set(cv2.CAP_PROP_FPS, 30)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap


class RealCameraSource(CaptureSource):
    """Real USB cameras via cv2.VideoCapture."""

    def __init__(self, camera_ids: List[int]):
        """Initialize with camera device IDs.

        Args:
            camera_ids: List of camera device IDs (e.g., [0, 2])
        """
        self.camera_ids = camera_ids

    def open(self, camera_ids: List[int], width: int, height: int) -> List[cv2.VideoCapture]:
        """Open real USB cameras.

        Args:
            camera_ids: List of camera device IDs
            width: Frame width
            height: Frame height

        Returns:
            List of configured VideoCapture objects
        """
        caps = []
        for cam_id in camera_ids:
            cap = _open_camera(cam_id, width, height)

            # Warm up camera
            for _ in range(5):
                cap.grab()

            if not cap.isOpened():
                raise RuntimeError(f"Failed to open camera {cam_id}")

            caps.append(cap)
        return caps

    def get_camera_ids(self) -> List[int]:
        """Get camera IDs."""
        return self.camera_ids


class VideoStubSource(CaptureSource):
    """Video files via VideoCameraStub."""

    def __init__(self, video_stub):
        """Initialize with video stub instance.

        Args:
            video_stub: Instance of VideoCameraStub with camera_video_map
        """
        self.video_stub = video_stub

    def open(self, camera_ids: List[int], width: int, height: int) -> List[cv2.VideoCapture]:
        """Open video file captures from stub.

        Args:
            camera_ids: List of logical camera IDs
            width: Frame width (applied to capture)
            height: Frame height (applied to capture)

        Returns:
            List of VideoCapture objects for video files
        """
        caps = []
        for cam_id in camera_ids:
            cap = self.video_stub.get_capture(cam_id)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            if not cap.isOpened():
                raise RuntimeError(f"Failed to open video stub for camera {cam_id}")

            caps.append(cap)
        return caps

    def get_camera_ids(self) -> List[int]:
        """Get camera IDs from video stub."""
        return sorted(self.video_stub.camera_video_map.keys())
