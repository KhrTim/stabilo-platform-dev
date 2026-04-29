#!/usr/bin/env python3
"""
ChArUco Board Generator
Generates a ChArUco calibration board for printing.
ChArUco boards are more robust than checkerboards and work better with partial occlusions.
"""

import cv2
import numpy as np
import argparse


def generate_charuco_board(squares_x=7, squares_y=5, square_length=40, marker_length=30,
                           dictionary_type=cv2.aruco.DICT_6X6_250, output_file="charuco_board.png",
                           dpi=300):
    """
    Generate a ChArUco calibration board.

    Args:
        squares_x: Number of squares in X direction
        squares_y: Number of squares in Y direction
        square_length: Length of each square in mm
        marker_length: Length of ArUco marker in mm
        dictionary_type: ArUco dictionary type
        output_file: Output filename
        dpi: DPI for printing (default 300)
    """
    # Create ArUco dictionary
    aruco_dict = cv2.aruco.getPredefinedDictionary(dictionary_type)

    # Create ChArUco board
    board = cv2.aruco.CharucoBoard((squares_x, squares_y), square_length, marker_length, aruco_dict)

    # Calculate image size based on DPI
    # Convert mm to inches, then to pixels
    mm_to_inch = 0.0393701
    width_pixels = int((squares_x * square_length * mm_to_inch) * dpi)
    height_pixels = int((squares_y * square_length * mm_to_inch) * dpi)

    # Generate board image
    img = board.generateImage((width_pixels, height_pixels), marginSize=20, borderBits=1)

    # Save image
    cv2.imwrite(output_file, img)

    print(f"ChArUco Board Generated!")
    print(f"  File: {output_file}")
    print(f"  Size: {width_pixels}x{height_pixels} pixels")
    print(f"  Squares: {squares_x}x{squares_y}")
    print(f"  Square length: {square_length}mm")
    print(f"  Marker length: {marker_length}mm")
    print(f"  DPI: {dpi}")
    print(f"\nPhysical size: {squares_x * square_length}mm x {squares_y * square_length}mm")
    print(f"               ({squares_x * square_length / 25.4:.1f}\" x {squares_y * square_length / 25.4:.1f}\")")
    print(f"\nPrint this image at 100% scale (no scaling) at {dpi} DPI")
    print(f"Mount it on a flat, rigid surface for best results.")

    return board, img


def main():
    parser = argparse.ArgumentParser(description="Generate ChArUco calibration board")
    parser.add_argument("--squares-x", type=int, default=7, help="Number of squares in X (default: 7)")
    parser.add_argument("--squares-y", type=int, default=5, help="Number of squares in Y (default: 5)")
    parser.add_argument("--square-length", type=float, default=40.0, help="Square length in mm (default: 40)")
    parser.add_argument("--marker-length", type=float, default=30.0, help="Marker length in mm (default: 30)")
    parser.add_argument("--output", type=str, default="charuco_board.png", help="Output filename")
    parser.add_argument("--dpi", type=int, default=300, help="DPI for printing (default: 300)")

    args = parser.parse_args()

    generate_charuco_board(
        squares_x=args.squares_x,
        squares_y=args.squares_y,
        square_length=args.square_length,
        marker_length=args.marker_length,
        output_file=args.output,
        dpi=args.dpi
    )


if __name__ == "__main__":
    main()
