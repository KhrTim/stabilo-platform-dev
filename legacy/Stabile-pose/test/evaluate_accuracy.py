#!/usr/bin/env python3
"""Evaluate 3D pose estimation accuracy against MPI-INF-3DHP ground truth."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import zmq

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from test.adapters.mpi3dhp_loader import MPI3DHPLoader
from test.adapters.coco_mapping import mpi_to_coco_keypoints
from test.metrics import mpjpe, pa_mpjpe, pck


def main():
    parser = argparse.ArgumentParser(description="Evaluate 3D pose accuracy")
    parser.add_argument("--dataset", default="test/datasets/mpi_inf_3dhp",
                        help="Path to MPI-INF-3DHP dataset")
    parser.add_argument("--subject", default="S1",
                        help="Subject to evaluate (e.g., S1)")
    parser.add_argument("--sequence", default="Seq1",
                        help="Sequence to evaluate (e.g., Seq1)")
    parser.add_argument("--port", type=int, default=5555,
                        help="ZMQ port to connect to")
    parser.add_argument("--max-frames", type=int, default=100,
                        help="Maximum frames to evaluate")
    parser.add_argument("--timeout", type=int, default=1000,
                        help="ZMQ receive timeout in ms")
    args = parser.parse_args()

    # Check dataset exists
    dataset_path = Path(args.dataset)
    if not dataset_path.exists():
        print(f"Dataset not found at {dataset_path}")
        print("Please symlink: ln -s ~/Downloads/mpi_inf_3dhp test/datasets/mpi_inf_3dhp")
        sys.exit(1)

    # Load ground truth
    print(f"Loading ground truth for {args.subject}/{args.sequence}...")
    loader = MPI3DHPLoader(args.dataset)
    gt_frames = loader.load_sequence(args.subject, args.sequence)
    print(f"Loaded {len(gt_frames)} ground truth frames")

    # Connect to ZMQ
    print(f"Connecting to ZMQ on port {args.port}...")
    ctx = zmq.Context()
    sub = ctx.socket(zmq.SUB)
    sub.connect(f"tcp://localhost:{args.port}")
    sub.setsockopt_string(zmq.SUBSCRIBE, "skeleton")
    sub.setsockopt(zmq.RCVTIMEO, args.timeout)

    # Collect metrics
    mpjpe_values = []
    pa_mpjpe_values = []
    pck_values = []
    frames_processed = 0

    print(f"\nEvaluating up to {args.max_frames} frames...")
    print("(Make sure the pose estimation app is running and streaming to ZMQ)")

    for i in range(min(args.max_frames, len(gt_frames))):
        try:
            topic, data = sub.recv_multipart()
        except zmq.Again:
            print(f"  Timeout waiting for frame {i}")
            continue

        msg = json.loads(data)
        if not msg["skeletons"]:
            continue

        # Get predicted keypoints (first skeleton)
        pred_kps = np.array([
            [kp["x"], kp["y"], kp["z"]]
            for kp in msg["skeletons"][0]["keypoints"]
        ])

        # Get ground truth in COCO format
        gt_3d = gt_frames[i]["keypoints_3d"]
        gt_coco = mpi_to_coco_keypoints(gt_3d)
        gt_kps = np.array([kp if kp is not None else [np.nan] * 3 for kp in gt_coco])

        # Compute metrics
        m = mpjpe(pred_kps, gt_kps)
        pa = pa_mpjpe(pred_kps, gt_kps)
        p = pck(pred_kps, gt_kps)

        if not np.isnan(m):
            mpjpe_values.append(m)
        if not np.isnan(pa):
            pa_mpjpe_values.append(pa)
        if not np.isnan(p):
            pck_values.append(p)

        frames_processed += 1

        if (i + 1) % 10 == 0:
            print(f"  Processed {i + 1} frames...")

    # Print results
    print(f"\n{'=' * 40}")
    print(f"EVALUATION RESULTS")
    print(f"{'=' * 40}")
    print(f"Subject: {args.subject}")
    print(f"Sequence: {args.sequence}")
    print(f"Frames evaluated: {frames_processed}")
    print()

    if mpjpe_values:
        print(f"MPJPE:      {np.mean(mpjpe_values):7.2f} mm (std: {np.std(mpjpe_values):.2f})")
    else:
        print("MPJPE:      N/A (no valid frames)")

    if pa_mpjpe_values:
        print(f"PA-MPJPE:   {np.mean(pa_mpjpe_values):7.2f} mm (std: {np.std(pa_mpjpe_values):.2f})")
    else:
        print("PA-MPJPE:   N/A (no valid frames)")

    if pck_values:
        print(f"PCK@150mm:  {np.mean(pck_values):7.1f}% (std: {np.std(pck_values):.1f})")
    else:
        print("PCK@150mm:  N/A (no valid frames)")

    print(f"{'=' * 40}")

    # Clean up
    sub.close()
    ctx.term()


if __name__ == "__main__":
    main()
