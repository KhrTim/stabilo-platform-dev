import json
import pickle
from datetime import datetime
from pathlib import Path

import numpy as np

DEFAULT_DATA_DIR = "calibration_data"


def _ensure_dir(path):
    Path(path).mkdir(parents=True, exist_ok=True)


def save_intrinsic(data, camera_id, data_dir=DEFAULT_DATA_DIR):
    _ensure_dir(data_dir)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = Path(data_dir)

    timestamped = base / f"camera_{camera_id}_intrinsic_{timestamp}.pkl"
    latest = base / f"camera_{camera_id}_intrinsic_latest.pkl"

    with open(timestamped, "wb") as f:
        pickle.dump(data, f)
    with open(latest, "wb") as f:
        pickle.dump(data, f)

    return timestamped, latest


def load_intrinsic(camera_id, data_dir=DEFAULT_DATA_DIR):
    path = Path(data_dir) / f"camera_{camera_id}_intrinsic_latest.pkl"
    if not path.exists():
        raise FileNotFoundError(f"No intrinsic calibration for camera {camera_id}")
    with open(path, "rb") as f:
        return pickle.load(f)


def save_extrinsic(data, camera_ids, data_dir=DEFAULT_DATA_DIR):
    _ensure_dir(data_dir)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = Path(data_dir)
    ids_str = "_".join(str(c) for c in sorted(camera_ids))

    timestamped = base / f"multicam_{ids_str}_extrinsic_{timestamp}.pkl"
    latest = base / f"multicam_{ids_str}_extrinsic_latest.pkl"

    with open(timestamped, "wb") as f:
        pickle.dump(data, f)
    with open(latest, "wb") as f:
        pickle.dump(data, f)

    return timestamped, latest


def load_extrinsic(camera_ids, data_dir=DEFAULT_DATA_DIR):
    ids_str = "_".join(str(c) for c in sorted(camera_ids))
    path = Path(data_dir) / f"multicam_{ids_str}_extrinsic_latest.pkl"
    if not path.exists():
        raise FileNotFoundError(f"No extrinsic calibration for cameras {camera_ids}")
    with open(path, "rb") as f:
        return pickle.load(f)


def save_temporal(data, camera_ids, data_dir=DEFAULT_DATA_DIR):
    _ensure_dir(data_dir)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = Path(data_dir)
    ids_str = "_".join(str(c) for c in sorted(camera_ids))

    timestamped = base / f"multicam_{ids_str}_temporal_{timestamp}.pkl"
    latest = base / f"multicam_{ids_str}_temporal_latest.pkl"

    with open(timestamped, "wb") as f:
        pickle.dump(data, f)
    with open(latest, "wb") as f:
        pickle.dump(data, f)

    return timestamped, latest


def load_temporal(camera_ids, data_dir=DEFAULT_DATA_DIR):
    ids_str = "_".join(str(c) for c in sorted(camera_ids))
    path = Path(data_dir) / f"multicam_{ids_str}_temporal_latest.pkl"
    if not path.exists():
        raise FileNotFoundError(f"No temporal calibration for cameras {camera_ids}")
    with open(path, "rb") as f:
        return pickle.load(f)


class NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.floating):
            return float(obj)
        return super().default(obj)


def export_calibration_json(camera_ids, data_dir=DEFAULT_DATA_DIR, output_path=None):
    if output_path is None:
        output_path = "calibration.json"

    result = {"cameras": [], "extrinsic": []}

    for cam_id in camera_ids:
        intrinsic = load_intrinsic(cam_id, data_dir)
        # Flatten dist_coeffs from (1, N) to (N,)
        dist_coeffs = np.array(intrinsic["dist_coeffs"]).flatten()
        result["cameras"].append({
            "id": cam_id,
            "camera_matrix": intrinsic["camera_matrix"],
            "dist_coeffs": dist_coeffs,
            "image_size": list(intrinsic["image_size"]),
        })

    extrinsic = load_extrinsic(camera_ids, data_dir)
    for key, params in extrinsic["extrinsic_params"].items():
        # Flatten translation from (3, 1) to (3,)
        translation = np.array(params["translation"]).flatten()
        result["extrinsic"].append({
            "key": key,
            "camera1_id": params["camera1_id"],
            "camera2_id": params["camera2_id"],
            "rotation_matrix": params["rotation_matrix"],
            "translation": translation,
        })

    with open(output_path, "w") as f:
        json.dump(result, f, cls=NumpyEncoder, indent=2)

    return output_path
