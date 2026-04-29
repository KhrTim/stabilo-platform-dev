"""Loader for MPI-INF-3DHP dataset."""

import json
from pathlib import Path

import cv2
import numpy as np

from .coco_mapping import mpi_to_coco_keypoints


class MPI3DHPLoader:
    """Loads MPI-INF-3DHP dataset for 3D pose evaluation."""

    def __init__(self, dataset_path):
        self.dataset_path = Path(dataset_path)
        if not self.dataset_path.exists():
            raise FileNotFoundError(
                f"Dataset not found at {dataset_path}\n"
                "Run: ln -s ~/Downloads/mpi_inf_3dhp test/datasets/mpi_inf_3dhp"
            )

    def get_subjects(self):
        """Get list of available subjects (S1, S2, etc.)."""
        return sorted([d.name for d in self.dataset_path.iterdir()
                      if d.is_dir() and d.name.startswith("S")])

    def get_sequences(self, subject):
        """Get list of sequences for a subject."""
        subject_path = self.dataset_path / subject
        return sorted([d.name for d in subject_path.iterdir()
                      if d.is_dir() and d.name.startswith("Seq")])

    def load_sequence(self, subject, sequence, camera_ids=None):
        """Load annotation data for a sequence.

        Args:
            subject: Subject ID (e.g., "S1")
            sequence: Sequence ID (e.g., "Seq1")
            camera_ids: Optional list of camera indices to load

        Returns:
            List of frame data dicts with keypoints_3d and keypoints_2d
        """
        seq_path = self.dataset_path / subject / sequence
        annot_path = seq_path / "annot.mat"

        if not annot_path.exists():
            raise FileNotFoundError(f"Annotations not found: {annot_path}")

        import scipy.io
        annot = scipy.io.loadmat(str(annot_path))

        frames = []
        num_frames = annot["annot3"].shape[1]

        for frame_idx in range(num_frames):
            frame_data = {
                "frame_idx": frame_idx,
                "keypoints_3d": annot["annot3"][0, frame_idx].reshape(-1, 3),
                "keypoints_2d": {},
            }

            for cam_idx in range(annot["annot2"].shape[0]):
                if camera_ids is None or cam_idx in camera_ids:
                    kps_2d = annot["annot2"][cam_idx, frame_idx].reshape(-1, 2)
                    frame_data["keypoints_2d"][cam_idx] = kps_2d

            frames.append(frame_data)

        return frames

    def get_frame_image(self, subject, sequence, camera_idx, frame_idx):
        """Extract a single frame from video.

        Args:
            subject: Subject ID
            sequence: Sequence ID
            camera_idx: Camera index
            frame_idx: Frame index

        Returns:
            Frame as numpy array, or None if not found
        """
        video_path = self.dataset_path / subject / sequence / f"video_{camera_idx}.avi"
        if not video_path.exists():
            return None

        cap = cv2.VideoCapture(str(video_path))
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        cap.release()

        return frame if ret else None


def load_ground_truth(dataset_path, subject, sequence, camera_ids=None):
    """Convenience function to load ground truth data.

    Args:
        dataset_path: Path to MPI-INF-3DHP dataset
        subject: Subject ID
        sequence: Sequence ID
        camera_ids: Optional camera indices

    Returns:
        List of frame data with ground truth keypoints
    """
    loader = MPI3DHPLoader(dataset_path)
    return loader.load_sequence(subject, sequence, camera_ids)
