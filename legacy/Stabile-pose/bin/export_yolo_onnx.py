#!/usr/bin/env python3
"""
Export YOLOv8 pose model to ONNX format for C++ inference.

Usage:
    python export_yolo_onnx.py --model yolov8n-pose.pt --output yolov8n-pose.onnx
"""

import argparse
import sys
from pathlib import Path

try:
    from ultralytics import YOLO
except ImportError:
    print("Error: ultralytics not installed")
    print("Install with: pip install ultralytics")
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Export YOLOv8 pose model to ONNX format"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="yolov8n-pose.pt",
        help="Input YOLOv8 pose model (.pt file)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output ONNX model path (default: same name with .onnx extension)"
    )
    parser.add_argument(
        "--imgsz",
        type=int,
        default=640,
        help="Model input size (default: 640)"
    )
    parser.add_argument(
        "--opset",
        type=int,
        default=12,
        help="ONNX opset version (default: 12)"
    )
    parser.add_argument(
        "--simplify",
        action="store_true",
        help="Simplify ONNX model using onnx-simplifier"
    )

    args = parser.parse_args()

    # Determine output path
    if args.output is None:
        args.output = Path(args.model).with_suffix('.onnx')

    print("="*60)
    print("YOLOv8 Pose Model → ONNX Export")
    print("="*60)
    print(f"Input model: {args.model}")
    print(f"Output model: {args.output}")
    print(f"Image size: {args.imgsz}")
    print(f"ONNX opset: {args.opset}")
    print(f"Simplify: {args.simplify}")
    print("="*60)
    print()

    try:
        # Load model (ultralytics auto-downloads if not present locally)
        if not Path(args.model).exists():
            print(f"Model '{args.model}' not found locally — downloading...")
        else:
            print("Loading model...")
        model = YOLO(args.model)

        # Export to ONNX
        print("Exporting to ONNX...")
        export_path = model.export(
            format='onnx',
            imgsz=args.imgsz,
            opset=args.opset,
            simplify=args.simplify
        )

        print()
        print("="*60)
        print("✓ Export successful!")
        print("="*60)
        print(f"ONNX model saved to: {export_path}")
        print()
        print("You can now use this model with the C++ application:")
        print(f"  ./live_yolo_pose_3d --cameras 0 1 --model {export_path}")
        print("="*60)

    except Exception as e:
        print(f"\nError during export: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
