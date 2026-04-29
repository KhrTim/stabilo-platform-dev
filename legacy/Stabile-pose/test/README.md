# 3D Reconstruction Quality Testing

## Dataset: MPI-INF-3DHP

This directory contains evaluation tools for measuring 3D pose estimation accuracy.

### Setup

1. Download or symlink the dataset:
   ```bash
   ln -s ~/Downloads/mpi_inf_3dhp test/datasets/mpi_inf_3dhp
   ```

2. Run evaluation:
   ```bash
   python test/evaluate_accuracy.py --subject S1 --sequence Seq1
   ```

### Metrics

- **MPJPE**: Mean Per Joint Position Error (mm)
- **PA-MPJPE**: Procrustes-aligned MPJPE
- **PCK**: Percentage of Correct Keypoints
