#!/bin/bash
# Installation script for Multi-Camera 3D Pose Estimation
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "========================================="
echo "Installing Multi-Camera 3D Pose Estimation"
echo "========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

success() { echo -e "${GREEN}✓${NC} $1"; }
warn() { echo -e "${YELLOW}!${NC} $1"; }
error() { echo -e "${RED}✗${NC} $1"; exit 1; }

# ===========================================
# Python Setup
# ===========================================
echo "─────────────────────────────────────────"
echo "Step 1: Python Environment"
echo "─────────────────────────────────────────"

# Install uv if not present
if ! command -v uv &> /dev/null; then
    if [ -f "$HOME/.local/bin/uv" ]; then
        export PATH="$HOME/.local/bin:$PATH"
    else
        echo "Installing uv package manager..."
        curl -LsSf https://astral.sh/uv/install.sh | sh
        export PATH="$HOME/.local/bin:$PATH"
    fi
fi
success "uv package manager available"

# Create virtual environment
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    uv venv .venv
fi
success "Virtual environment ready"

# Install Python package in editable mode
echo "Installing pose3d package (editable mode)..."
uv pip install -e .
success "pose3d package installed with entry points"

# ===========================================
# C++ Setup (optional)
# ===========================================
echo ""
echo "─────────────────────────────────────────"
echo "Step 2: C++ Dependencies (optional)"
echo "─────────────────────────────────────────"

read -p "Install C++ dependencies? (requires sudo) [y/N] " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
    # Check for sudo
    if ! command -v sudo &> /dev/null; then
        warn "sudo not available, skipping C++ setup"
    else
        echo "Installing system packages..."
        sudo apt update
        sudo apt install -y \
            cmake build-essential \
            libopencv-dev \
            libzmq3-dev \
            nlohmann-json3-dev \
            libgtest-dev

        # Install cppzmq headers
        if [ ! -f "/usr/local/include/zmq.hpp" ]; then
            echo "Installing cppzmq headers..."
            TMPDIR=$(mktemp -d)
            git clone --depth 1 https://github.com/zeromq/cppzmq.git "$TMPDIR/cppzmq"
            sudo cp "$TMPDIR/cppzmq/zmq.hpp" "$TMPDIR/cppzmq/zmq_addon.hpp" /usr/local/include/
            rm -rf "$TMPDIR"
            success "cppzmq installed"
        else
            success "cppzmq already installed"
        fi

        # Install ONNX Runtime
        if ! ldconfig -p | grep -q libonnxruntime; then
            echo "Installing ONNX Runtime..."
            ONNX_VERSION="1.17.0"
            TMPDIR=$(mktemp -d)
            wget -q --show-progress -O "$TMPDIR/onnxruntime.tgz" \
                "https://github.com/microsoft/onnxruntime/releases/download/v${ONNX_VERSION}/onnxruntime-linux-x64-${ONNX_VERSION}.tgz"
            tar -xzf "$TMPDIR/onnxruntime.tgz" -C "$TMPDIR"
            sudo cp -r "$TMPDIR/onnxruntime-linux-x64-${ONNX_VERSION}/include/"* /usr/local/include/
            sudo cp "$TMPDIR/onnxruntime-linux-x64-${ONNX_VERSION}/lib/"* /usr/local/lib/
            sudo ldconfig
            rm -rf "$TMPDIR"
            success "ONNX Runtime installed"
        else
            success "ONNX Runtime already installed"
        fi

        success "C++ dependencies installed"

        # Build C++ application
        echo ""
        echo "Building C++ application..."
        mkdir -p app/build
        cd app/build
        cmake .. -DCMAKE_BUILD_TYPE=Release
        make -j$(nproc)
        cd "$SCRIPT_DIR"
        success "C++ application built: app/build/pose3d"
    fi
else
    warn "Skipping C++ setup (Python-only installation)"
fi

# ===========================================
# Export YOLO model
# ===========================================
echo ""
echo "─────────────────────────────────────────"
echo "Step 3: YOLO Model"
echo "─────────────────────────────────────────"

if [ ! -f "yolov8n-pose.onnx" ]; then
    read -p "Export YOLO model to ONNX? [Y/n] " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Nn]$ ]]; then
        echo "Exporting YOLO model..."
        source .venv/bin/activate
        export-yolo-onnx  # Use entry point
        success "YOLO model exported: yolov8n-pose.onnx"
    fi
else
    success "YOLO model already exists"
fi

# ===========================================
# Done
# ===========================================
echo ""
echo "========================================="
echo -e "${GREEN}Installation Complete!${NC}"
echo "========================================="
echo ""
echo "Available commands (entry points):"
echo ""
echo "  Calibration:"
echo "    detect-cameras"
echo "    calibrate-intrinsic <camera_id>"
echo "    calibrate-extrinsic <cam1> <cam2> ..."
echo "    calibrate-temporal <cam1> <cam2> ..."
echo "    visualize-calibration <cam1> <cam2> ..."
echo ""
echo "  Live Pose Estimation:"
echo "    live-yolo-pose-3d --cameras 0 2"
echo "    live-yolo-pose-3d-stub  # Test with video files"
echo "    live-yolo-3d --cameras 0 2  # Object detection mode"
echo ""
echo "  C++ Application:"
echo "    ./app/build/pose3d --cameras 0 2"
echo "    ./app/build/pose3d --stub --views 5 8  # Test mode"
echo ""
echo "  Analysis:"
echo "    analyze-recording <recording_dir>"
echo "    view-3d-data <data.json>"
echo ""
echo "Quick start: source .venv/bin/activate && detect-cameras"
echo ""
