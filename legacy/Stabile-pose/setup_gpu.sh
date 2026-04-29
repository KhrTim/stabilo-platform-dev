#!/bin/bash
# GPU Setup Script for Multi-Camera Pose Estimation
set -e

echo "=== Installing CUDA 13 ==="
wget https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2404/x86_64/cuda-keyring_1.1-1_all.deb
sudo dpkg -i cuda-keyring_1.1-1_all.deb
sudo apt-get update
sudo apt-get install cuda-toolkit-13 -y

# Add to PATH
if ! grep -q "/usr/local/cuda/bin" ~/.bashrc; then
    echo 'export PATH=/usr/local/cuda/bin:$PATH' >> ~/.bashrc
    echo 'export LD_LIBRARY_PATH=/usr/local/cuda/lib64:$LD_LIBRARY_PATH' >> ~/.bashrc
fi

echo "=== Installing cuDNN ==="
sudo apt-get install libcudnn9 libcudnn9-dev -y

echo "=== Setting up ONNX Runtime 1.24.1 GPU ==="
wget https://github.com/microsoft/onnxruntime/releases/download/v1.24.1/onnxruntime-linux-x64-gpu-1.24.1.tgz
tar -xzf onnxruntime-linux-x64-gpu-1.24.1.tgz
mkdir -p vendor
mv onnxruntime-linux-x64-gpu-1.24.1 vendor/onnxruntime
rm onnxruntime-linux-x64-gpu-1.24.1.tgz

echo "=== Building C++ Application ==="
cd app
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ../..

echo ""
echo "=== Setup Complete! ==="
echo ""
echo "Source your bashrc:"
echo "  source ~/.bashrc"
echo ""
echo "Run C++ with GPU:"
echo "  ./app/build/pose3d_stub"
echo ""
echo "Run Python with GPU:"
echo "  python live_yolo_pose_3d_stub.py"
