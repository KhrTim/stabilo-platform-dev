import cv2
import numpy as np

DEFAULTS = {
    "squares_x": 7,
    "squares_y": 5,
    "square_length": 40.0,
    "marker_length": 30.0,
    "dictionary_id": cv2.aruco.DICT_6X6_250,
}


def create_board(config=None):
    cfg = {**DEFAULTS, **(config or {})}
    dictionary = cv2.aruco.getPredefinedDictionary(cfg["dictionary_id"])
    board = cv2.aruco.CharucoBoard(
        (cfg["squares_x"], cfg["squares_y"]),
        cfg["square_length"],
        cfg["marker_length"],
        dictionary,
    )
    return board, dictionary


def create_detector(dictionary):
    params = cv2.aruco.DetectorParameters()
    detector = cv2.aruco.ArucoDetector(dictionary, params)
    return detector


def detect_corners(frame, board, detector):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame
    corners, ids, rejected = detector.detectMarkers(gray)
    if ids is None or len(ids) < 4:
        return None, None
    ret, charuco_corners, charuco_ids = cv2.aruco.interpolateCornersCharuco(
        corners, ids, gray, board
    )
    if charuco_corners is None or len(charuco_corners) < 4:
        return None, None
    return charuco_corners, charuco_ids


def draw_detected(frame, corners, ids):
    if corners is not None and ids is not None:
        cv2.aruco.drawDetectedCornersCharuco(frame, corners, ids, (0, 255, 0))
    return frame
