#!/usr/bin/env python3
"""Export calibration data to JSON format for C++ application."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from tools.calibration import export_calibration_json


def main():
    parser = argparse.ArgumentParser(
        description="Export calibration to JSON for C++ consumption"
    )
    parser.add_argument(
        "--cameras", type=int, nargs="+", required=True,
        help="Camera IDs to export calibration for"
    )
    parser.add_argument(
        "--data-dir", default="calibration_data",
        help="Directory containing calibration pickle files"
    )
    parser.add_argument(
        "--output", default="calibration.json",
        help="Output JSON file path"
    )
    args = parser.parse_args()

    try:
        output = export_calibration_json(args.cameras, args.data_dir, args.output)
        print(f"Exported calibration to {output}")
    except FileNotFoundError as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
