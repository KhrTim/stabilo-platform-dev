#!/bin/bash
# Quick Start Guide for Pose3D Multi-Camera System

echo "╔════════════════════════════════════════════════════════════╗"
echo "║        Pose3D Multi-Camera Quick Start Guide              ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "⚠️  Virtual environment not found!"
    echo "   Run './install.sh' first to set up the project."
    exit 1
fi

# Check if activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo "💡 Activating virtual environment..."
    source .venv/bin/activate
fi

echo "📋 Workflow:"
echo ""
echo "1️⃣  Detect Available Cameras"
echo "   ────────────────────────────────────────"
echo "   detect-cameras"
echo ""

echo "2️⃣  Calibration Workflow (example: cameras 0 and 2)"
echo "   ────────────────────────────────────────"
echo "   Step 1: Intrinsic calibration (per camera)"
echo "     calibrate-intrinsic 0"
echo "     calibrate-intrinsic 2"
echo ""
echo "   Step 2: Extrinsic calibration (camera pairs)"
echo "     calibrate-extrinsic 0 2"
echo ""
echo "   Step 3: Temporal calibration (sync timing)"
echo "     calibrate-temporal 0 2"
echo ""
echo "   Tip: Use --auto-delay 3 for automatic capture every 3 seconds"
echo ""

echo "3️⃣  Live Pose Estimation"
echo "   ────────────────────────────────────────"
echo "   Python (real cameras):"
echo "     live-yolo-pose-3d --cameras 0 2"
echo ""
echo "   Python (test with video files):"
echo "     live-yolo-pose-3d-stub"
echo ""
echo "   C++ (real cameras):"
echo "     ./app/build/pose3d --cameras 0 2"
echo ""
echo "   C++ (test mode):"
echo "     ./app/build/pose3d --stub --views 5 8"
echo ""

echo "4️⃣  Recording & Analysis"
echo "   ────────────────────────────────────────"
echo "   During live session: Press 'b' to begin, 'e' to end recording"
echo ""
echo "   Analyze recorded data:"
echo "     analyze-recording recording_YYYYMMDD_HHMMSS"
echo "     analyze-recording recording_YYYYMMDD_HHMMSS --play --fps 30"
echo ""
echo "   View 3D data:"
echo "     view-3d-data recording_3d.json --play"
echo ""

echo "📚 Documentation"
echo "   ────────────────────────────────────────"
echo "   README.md              - Overview and installation"
echo "   CLAUDE.md              - Developer guide and architecture"
echo "   REFACTORING_SUMMARY.md - Recent changes (v0.2.0)"
echo ""

echo "💡 Tips"
echo "   ────────────────────────────────────────"
echo "   • Always activate venv: source .venv/bin/activate"
echo "   • Use --help flag for any command details"
echo "   • Camera IDs may change between reboots"
echo "   • Calibration must be done in order: intrinsic → extrinsic → temporal"
echo ""

echo "🚀 Ready to start! Run 'detect-cameras' to begin."
echo ""
