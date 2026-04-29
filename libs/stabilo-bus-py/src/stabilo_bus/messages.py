"""
Typed message builders for every hot-path schema.
Each class has a static .build() method that validates and returns a plain dict
(msgpack-serializable). The dict always includes envelope fields (v, ts, src).
"""
from __future__ import annotations
from typing import Any, Optional
from .envelope import make_envelope

VALID_STATUSES = frozenset({"ok", "warn", "fault", "estop"})
VALID_SESSIONS = frozenset({"idle", "setup", "calibrate", "ready", "run", "paused", "end", "fault", "estop"})
VALID_BACKENDS = frozenset({"yolo", "mediapipe", "aruco"})
VALID_CMD_MODES = frozenset({"target", "hold", "neutral"})


class CogMsg:
    @staticmethod
    def build(
        *,
        src: str,
        x: float,
        y: float,
        weight_kg: float,
        sensors: list[float],
        tared: bool,
        z: Optional[float] = None,
    ) -> dict[str, Any]:
        if abs(x) > 0.5:
            raise ValueError(f"x={x} out of range [-0.5, 0.5]")
        if abs(y) > 0.5:
            raise ValueError(f"y={y} out of range [-0.5, 0.5]")
        if not (0 <= weight_kg <= 250):
            raise ValueError(f"weight_kg={weight_kg} out of range [0, 250]")
        if len(sensors) != 4:
            raise ValueError(f"sensors must have 4 elements, got {len(sensors)}")
        return {
            **make_envelope(src),
            "x": float(x),
            "y": float(y),
            "z": float(z) if z is not None else None,
            "weight_kg": float(weight_kg),
            "sensors": [float(s) for s in sensors],
            "tared": bool(tared),
        }


class OrientationMsg:
    @staticmethod
    def build(
        *,
        src: str,
        qw: float,
        qx: float,
        qy: float,
        qz: float,
        lean: float,
        twist: float,
        conf: float,
        frame_id: int,
    ) -> dict[str, Any]:
        if not (0.0 <= conf <= 1.0):
            raise ValueError(f"conf={conf} out of range [0, 1]")
        return {
            **make_envelope(src),
            "qw": float(qw),
            "qx": float(qx),
            "qy": float(qy),
            "qz": float(qz),
            "lean": float(lean),
            "twist": float(twist),
            "conf": float(conf),
            "frame_id": int(frame_id),
        }


class CmdMsg:
    @staticmethod
    def build(
        *,
        src: str,
        mode: str,
        seq: int,
        target_x: float = 0.0,
        target_y: float = 0.0,
        target_pitch: float = 0.0,
        target_roll: float = 0.0,
        speed: float = 1.0,
    ) -> dict[str, Any]:
        if mode not in VALID_CMD_MODES:
            raise ValueError(f"mode={mode!r} invalid. Must be one of {sorted(VALID_CMD_MODES)}")
        if mode == "target":
            if abs(target_x) > 0.1:
                raise ValueError(f"target_x={target_x} exceeds ±0.1 m limit")
            if abs(target_y) > 0.1:
                raise ValueError(f"target_y={target_y} exceeds ±0.1 m limit")
            if abs(target_pitch) > 0.2:
                raise ValueError(f"target_pitch={target_pitch} exceeds ±0.2 rad limit")
            if abs(target_roll) > 0.2:
                raise ValueError(f"target_roll={target_roll} exceeds ±0.2 rad limit")
        msg: dict[str, Any] = {**make_envelope(src), "mode": mode, "seq": int(seq)}
        if mode == "target":
            msg.update({
                "target_x": float(target_x),
                "target_y": float(target_y),
                "target_pitch": float(target_pitch),
                "target_roll": float(target_roll),
                "speed": float(speed),
            })
        return msg


class StateMsg:
    @staticmethod
    def build(
        *,
        src: str,
        status: str,
        errors: list[dict],
        fps: Optional[float] = None,
        metrics: Optional[dict] = None,
    ) -> dict[str, Any]:
        if status not in VALID_STATUSES:
            raise ValueError(f"status={status!r} invalid. Must be one of {sorted(VALID_STATUSES)}")
        msg: dict[str, Any] = {
            **make_envelope(src),
            "status": status,
            "errors": list(errors),
        }
        if fps is not None:
            msg["fps"] = float(fps)
        if metrics is not None:
            msg["metrics"] = {k: float(v) for k, v in metrics.items()}
        return msg


class SessionMsg:
    @staticmethod
    def build(
        *,
        src: str,
        state: str,
        prev: str,
        session_id: str,
        program_id: Optional[str] = None,
        reason: Optional[str] = None,
    ) -> dict[str, Any]:
        if state not in VALID_SESSIONS:
            raise ValueError(f"state={state!r} invalid. Must be one of {sorted(VALID_SESSIONS)}")
        msg: dict[str, Any] = {
            **make_envelope(src),
            "state": state,
            "prev": prev,
            "session_id": session_id,
        }
        if program_id is not None:
            msg["program_id"] = program_id
        if reason is not None:
            msg["reason"] = reason
        return msg


class PoseMsg:
    @staticmethod
    def build(
        *,
        src: str,
        backend: str,
        calib_hash: str,
        kps: list,
        frame_id: int,
        cam_ts: list[int],
    ) -> dict[str, Any]:
        if backend not in VALID_BACKENDS:
            raise ValueError(f"backend={backend!r} invalid. Must be one of {sorted(VALID_BACKENDS)}")
        return {
            **make_envelope(src),
            "backend": backend,
            "calib_hash": calib_hash,
            "kps": kps,
            "frame_id": int(frame_id),
            "cam_ts": list(cam_ts),
        }


class EstopMsg:
    @staticmethod
    def build(*, src: str, reason: str, code: Optional[str] = None) -> dict[str, Any]:
        msg: dict[str, Any] = {**make_envelope(src), "reason": reason}
        if code is not None:
            msg["code"] = code
        return msg


class ServiceStatus:
    @staticmethod
    def build(
        *,
        src: str,
        status: str,
        fps: Optional[float] = None,
        errors: Optional[list] = None,
        metrics: Optional[dict] = None,
    ) -> dict[str, Any]:
        return StateMsg.build(
            src=src, status=status, fps=fps,
            errors=errors or [], metrics=metrics,
        )
