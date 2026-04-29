import platform
import cv2


def open_camera(cam_id, width=1280, height=720, fps=30, warmup_frames=5):
    if platform.system() == "Windows":
        cap = cv2.VideoCapture(cam_id, cv2.CAP_DSHOW)
    else:
        cap = cv2.VideoCapture(cam_id, cv2.CAP_V4L2)
        if not cap.isOpened():
            cap = cv2.VideoCapture(cam_id)
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open camera {cam_id}")

    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc("M", "J", "P", "G"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    cap.set(cv2.CAP_PROP_FPS, fps)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    for _ in range(warmup_frames):
        cap.grab()

    return cap


def open_cameras(cam_ids, width=1280, height=720, fps=30, warmup_frames=5):
    caps = []
    for cam_id in cam_ids:
        cap = open_camera(cam_id, width, height, fps, warmup_frames=0)
        caps.append(cap)
    for _ in range(warmup_frames):
        for cap in caps:
            cap.grab()
    return caps


def capture_synced(caps):
    for cap in caps:
        cap.grab()
    frames = []
    for cap in caps:
        ret, frame = cap.retrieve()
        if not ret:
            return None
        frames.append(frame)
    return frames


def release_cameras(caps):
    for cap in caps:
        cap.release()
