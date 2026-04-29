#!/bin/bash
# Comprehensive test suite for v0.2.0 refactoring
# Run after: pip install -e .

set -e

echo "╔════════════════════════════════════════════════════════════╗"
echo "║     Pose3D v0.2.0 Refactoring Validation Test Suite       ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

success() { echo -e "${GREEN}✓${NC} $1"; }
fail() { echo -e "${RED}✗${NC} $1"; exit 1; }
warn() { echo -e "${YELLOW}!${NC} $1"; }
info() { echo "  $1"; }

# Test counter
TESTS_PASSED=0
TESTS_TOTAL=0

test_command() {
    TESTS_TOTAL=$((TESTS_TOTAL + 1))
    if eval "$1" > /dev/null 2>&1; then
        success "$2"
        TESTS_PASSED=$((TESTS_PASSED + 1))
    else
        fail "$2"
    fi
}

test_command_output() {
    TESTS_TOTAL=$((TESTS_TOTAL + 1))
    if eval "$1" | grep -q "$2"; then
        success "$3"
        TESTS_PASSED=$((TESTS_PASSED + 1))
    else
        fail "$3"
    fi
}

# ===================================================================
# 1. Package Installation
# ===================================================================
echo "1️⃣  Testing Package Installation"
echo "────────────────────────────────────────────────────────────"

# Check virtual environment
if [ -z "$VIRTUAL_ENV" ]; then
    warn "Virtual environment not activated"
    info "Run: source .venv/bin/activate"
    exit 1
else
    success "Virtual environment active: $VIRTUAL_ENV"
fi

# Check package installed
test_command "pip show pose3d" "Package 'pose3d' is installed"
test_command_output "pip show pose3d" "Version: 0.2.0" "Package version is 0.2.0"

echo ""

# ===================================================================
# 2. Python Entry Points
# ===================================================================
echo "2️⃣  Testing Python Entry Points"
echo "────────────────────────────────────────────────────────────"

# Calibration tools
test_command "which detect-cameras" "detect-cameras command available"
test_command "which generate-charuco" "generate-charuco command available"
test_command "which calibrate-intrinsic" "calibrate-intrinsic command available"
test_command "which calibrate-extrinsic" "calibrate-extrinsic command available"
test_command "which calibrate-temporal" "calibrate-temporal command available"
test_command "which visualize-calibration" "visualize-calibration command available"
test_command "which convert-to-json" "convert-to-json command available"

# Live pose estimation
test_command "which live-yolo-pose-3d" "live-yolo-pose-3d command available"
test_command "which live-yolo-pose-3d-stub" "live-yolo-pose-3d-stub command available"
test_command "which live-yolo-3d" "live-yolo-3d command available"

# Analysis utilities
test_command "which analyze-recording" "analyze-recording command available"
test_command "which view-3d-data" "view-3d-data command available"
test_command "which export-yolo-onnx" "export-yolo-onnx command available"
test_command "which test-cameras-sync" "test-cameras-sync command available"

echo ""

# ===================================================================
# 3. Help Messages
# ===================================================================
echo "3️⃣  Testing Help Messages"
echo "────────────────────────────────────────────────────────────"

test_command "detect-cameras --help" "detect-cameras --help works"
test_command "calibrate-intrinsic --help" "calibrate-intrinsic --help works"
test_command "live-yolo-pose-3d --help" "live-yolo-pose-3d --help works"
test_command "live-yolo-pose-3d-stub --help" "live-yolo-pose-3d-stub --help works"

echo ""

# ===================================================================
# 4. Python Imports
# ===================================================================
echo "4️⃣  Testing Python Imports"
echo "────────────────────────────────────────────────────────────"

test_command "python -c 'from pose3d import LiveYOLOPose3D'" "Import LiveYOLOPose3D"
test_command "python -c 'from pose3d import RealCameraSource, VideoStubSource'" "Import capture sources"
test_command "python -c 'from pose3d import load_intrinsic_calibration'" "Import calibration functions"
test_command "python -c 'from pose3d.reconstruction import triangulate_keypoints'" "Import reconstruction utils"

echo ""

# ===================================================================
# 5. File Structure
# ===================================================================
echo "5️⃣  Testing File Structure"
echo "────────────────────────────────────────────────────────────"

test_command "[ -d src/pose3d ]" "src/pose3d/ directory exists"
test_command "[ -f src/pose3d/__init__.py ]" "src/pose3d/__init__.py exists"
test_command "[ -f src/pose3d/capture_sources.py ]" "capture_sources.py exists"
test_command "[ -f src/pose3d/live_yolo_pose.py ]" "live_yolo_pose.py exists"
test_command "[ -f src/pose3d/reconstruction.py ]" "reconstruction.py exists"

test_command "[ -d bin ]" "bin/ directory exists"
test_command "[ -f bin/live_yolo_pose_3d.py ]" "bin/live_yolo_pose_3d.py exists"
test_command "[ -f bin/live_yolo_pose_3d_stub.py ]" "bin/live_yolo_pose_3d_stub.py exists"

test_command "[ ! -f live_yolo_pose_3d.py ]" "Old live_yolo_pose_3d.py deleted"
test_command "[ ! -f live_yolo_pose_3d_stub.py ]" "Old live_yolo_pose_3d_stub.py deleted"
test_command "[ ! -f reconstruct_3d.py ]" "Old reconstruct_3d.py deleted"
test_command "[ ! -d st_pos ]" "st_pos/ directory deleted"

echo ""

# ===================================================================
# 6. C++ Build
# ===================================================================
echo "6️⃣  Testing C++ Build (if available)"
echo "────────────────────────────────────────────────────────────"

if [ -f app/build/pose3d ]; then
    test_command "[ -x app/build/pose3d ]" "C++ executable exists and is executable"
    test_command "[ ! -f app/build/pose3d_stub ]" "Old pose3d_stub executable removed"
    test_command "app/build/pose3d --help" "C++ executable --help works"
    test_command_output "app/build/pose3d --help" "--stub" "C++ executable has --stub flag"
else
    warn "C++ executable not built (skipping C++ tests)"
    info "Run: cd app/build && cmake .. && make"
fi

echo ""

# ===================================================================
# 7. Git Repository State
# ===================================================================
echo "7️⃣  Testing Git Repository State"
echo "────────────────────────────────────────────────────────────"

test_command "git log --oneline | grep -q 'refactor(python): create unified LiveYOLOPose3D'" "Python refactoring commit exists"
test_command "git log --oneline | grep -q 'refactor(cpp): unify main.cpp'" "C++ refactoring commit exists"
test_command "git log --oneline | grep -q 'feat: configure package for pip install'" "Package config commit exists"
test_command "git tag | grep -q 'pre-refactor'" "Backup tag exists"

echo ""

# ===================================================================
# 8. Documentation
# ===================================================================
echo "8️⃣  Testing Documentation"
echo "────────────────────────────────────────────────────────────"

test_command "[ -f REFACTORING_SUMMARY.md ]" "REFACTORING_SUMMARY.md exists"
test_command "[ -f docs/MIGRATION.md ]" "docs/MIGRATION.md exists"
test_command "[ -f CLAUDE.md ]" "CLAUDE.md exists"
test_command "grep -q 'pip install -e .' CLAUDE.md" "CLAUDE.md updated with new install"
test_command "grep -q 'detect-cameras' CLAUDE.md" "CLAUDE.md uses entry points"

echo ""

# ===================================================================
# Summary
# ===================================================================
echo "╔════════════════════════════════════════════════════════════╗"
echo "║                     Test Summary                           ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

if [ $TESTS_PASSED -eq $TESTS_TOTAL ]; then
    echo -e "${GREEN}All $TESTS_TOTAL tests passed! ✓${NC}"
    echo ""
    echo "Refactoring validation complete. The system is ready for use."
    echo ""
    echo "Next steps:"
    echo "  • Test with real cameras: live-yolo-pose-3d --cameras 0 2"
    echo "  • Test with video stub: live-yolo-pose-3d-stub"
    echo "  • Run calibration workflow: ./quick_start.sh"
    exit 0
else
    echo -e "${RED}$TESTS_PASSED / $TESTS_TOTAL tests passed${NC}"
    echo ""
    echo "Some tests failed. Please review the output above."
    exit 1
fi
