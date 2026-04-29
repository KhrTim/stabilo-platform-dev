"""Mapping between MPI-INF-3DHP joints and COCO 17-keypoint format."""

# MPI-INF-3DHP has 28 joints, COCO has 17
# This maps MPI joint indices to COCO indices where possible
MPI_TO_COCO = {
    0: None,   # head_top -> (not in COCO)
    1: 0,      # neck -> nose (approximate)
    2: 6,      # right_shoulder
    3: 8,      # right_elbow
    4: 10,     # right_wrist
    5: 5,      # left_shoulder
    6: 7,      # left_elbow
    7: 9,      # left_wrist
    8: 12,     # right_hip
    9: 14,     # right_knee
    10: 16,    # right_ankle
    11: 11,    # left_hip
    12: 13,    # left_knee
    13: 15,    # left_ankle
    14: None,  # pelvis (not in COCO)
    15: None,  # spine (not in COCO)
    16: None,  # head (use neck instead)
}

COCO_KEYPOINT_NAMES = [
    "nose", "left_eye", "right_eye", "left_ear", "right_ear",
    "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
    "left_wrist", "right_wrist", "left_hip", "right_hip",
    "left_knee", "right_knee", "left_ankle", "right_ankle"
]


def mpi_to_coco_keypoints(mpi_keypoints):
    """Convert MPI-INF-3DHP keypoints to COCO 17-keypoint format.

    Args:
        mpi_keypoints: Array of shape (N, 3) with MPI joint positions

    Returns:
        List of 17 keypoints in COCO order, with None for missing joints
    """
    coco_keypoints = [None] * 17
    for mpi_idx, coco_idx in MPI_TO_COCO.items():
        if coco_idx is not None and mpi_idx < len(mpi_keypoints):
            coco_keypoints[coco_idx] = mpi_keypoints[mpi_idx]
    return coco_keypoints
