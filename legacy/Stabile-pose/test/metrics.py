"""3D pose estimation evaluation metrics."""

import numpy as np


def mpjpe(predicted, ground_truth):
    """Mean Per Joint Position Error (MPJPE).

    Measures the average Euclidean distance between predicted and ground truth
    joint positions.

    Args:
        predicted: Array of shape (N, 3) with predicted 3D positions
        ground_truth: Array of shape (N, 3) with ground truth positions

    Returns:
        MPJPE in mm (or same units as input)
    """
    valid = ~np.isnan(predicted).any(axis=1) & ~np.isnan(ground_truth).any(axis=1)
    if not valid.any():
        return np.nan
    return np.mean(np.linalg.norm(predicted[valid] - ground_truth[valid], axis=1))


def pa_mpjpe(predicted, ground_truth):
    """Procrustes-Aligned MPJPE (PA-MPJPE).

    Aligns predicted skeleton to ground truth using Procrustes analysis
    (rotation, translation, and scale) before computing MPJPE.

    This removes the effect of global position/orientation errors.

    Args:
        predicted: Array of shape (N, 3) with predicted 3D positions
        ground_truth: Array of shape (N, 3) with ground truth positions

    Returns:
        PA-MPJPE in mm
    """
    valid = ~np.isnan(predicted).any(axis=1) & ~np.isnan(ground_truth).any(axis=1)
    if valid.sum() < 3:
        return np.nan

    pred = predicted[valid]
    gt = ground_truth[valid]

    # Center both point clouds
    pred_centered = pred - pred.mean(axis=0)
    gt_centered = gt - gt.mean(axis=0)

    # Compute optimal rotation via SVD
    H = pred_centered.T @ gt_centered
    U, S, Vt = np.linalg.svd(H)
    R = Vt.T @ U.T

    # Handle reflection case
    if np.linalg.det(R) < 0:
        Vt[-1, :] *= -1
        R = Vt.T @ U.T

    # Apply rotation and compute optimal scale
    pred_aligned = pred_centered @ R
    scale = np.sum(gt_centered * pred_aligned) / np.sum(pred_aligned ** 2)
    pred_aligned *= scale

    return np.mean(np.linalg.norm(pred_aligned - gt_centered, axis=1))


def pck(predicted, ground_truth, threshold=150.0):
    """Percentage of Correct Keypoints (PCK).

    Measures the percentage of joints within a threshold distance of
    the ground truth.

    Args:
        predicted: Array of shape (N, 3) with predicted 3D positions
        ground_truth: Array of shape (N, 3) with ground truth positions
        threshold: Distance threshold in mm (default 150mm)

    Returns:
        PCK as percentage (0-100)
    """
    valid = ~np.isnan(predicted).any(axis=1) & ~np.isnan(ground_truth).any(axis=1)
    if not valid.any():
        return np.nan

    distances = np.linalg.norm(predicted[valid] - ground_truth[valid], axis=1)
    return np.mean(distances < threshold) * 100


def n_mpjpe(predicted, ground_truth):
    """N-MPJPE: Scale-normalized MPJPE.

    Normalizes the predicted skeleton to match the ground truth scale
    before computing MPJPE.

    Args:
        predicted: Array of shape (N, 3) with predicted 3D positions
        ground_truth: Array of shape (N, 3) with ground truth positions

    Returns:
        N-MPJPE in mm
    """
    valid = ~np.isnan(predicted).any(axis=1) & ~np.isnan(ground_truth).any(axis=1)
    if valid.sum() < 2:
        return np.nan

    pred = predicted[valid]
    gt = ground_truth[valid]

    # Compute scale factor
    pred_scale = np.sqrt(np.sum(pred ** 2))
    gt_scale = np.sqrt(np.sum(gt ** 2))

    if pred_scale < 1e-6:
        return np.nan

    scale = gt_scale / pred_scale
    pred_scaled = pred * scale

    return np.mean(np.linalg.norm(pred_scaled - gt, axis=1))
