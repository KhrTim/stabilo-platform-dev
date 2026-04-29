"""Message type construction + validation."""
import pytest
from stabilo_bus.messages import (
    CogMsg, PoseMsg, OrientationMsg, StateMsg, CmdMsg, EstopMsg, SessionMsg,
    ServiceStatus,
)
from stabilo_bus.envelope import EnvelopeError


# --- CogMsg ---

def test_cog_msg_valid():
    msg = CogMsg.build(src="mcu-bridge", x=0.01, y=-0.02, weight_kg=70.5,
                       sensors=[170.0, 172.0, 168.0, 174.0], tared=True)
    assert msg["x"] == 0.01
    assert msg["weight_kg"] == 70.5
    assert len(msg["sensors"]) == 4
    assert msg["tared"] is True


def test_cog_msg_rejects_out_of_range_x():
    with pytest.raises(ValueError):
        CogMsg.build(src="mcu-bridge", x=1.0, y=0.0, weight_kg=70.0,
                     sensors=[0]*4, tared=True)


def test_cog_msg_rejects_negative_weight():
    with pytest.raises(ValueError):
        CogMsg.build(src="mcu-bridge", x=0.0, y=0.0, weight_kg=-1.0,
                     sensors=[0]*4, tared=True)


def test_cog_msg_rejects_wrong_sensor_count():
    with pytest.raises(ValueError):
        CogMsg.build(src="mcu-bridge", x=0.0, y=0.0, weight_kg=70.0,
                     sensors=[0, 1, 2], tared=True)


# --- OrientationMsg ---

def test_orientation_msg_valid():
    msg = OrientationMsg.build(
        src="pose-tracker",
        qw=1.0, qx=0.0, qy=0.0, qz=0.0,
        lean=0.05, twist=-0.02, conf=0.9, frame_id=42,
    )
    assert msg["qw"] == 1.0
    assert msg["conf"] == 0.9


def test_orientation_msg_rejects_bad_conf():
    with pytest.raises(ValueError):
        OrientationMsg.build(
            src="pose-tracker",
            qw=1.0, qx=0.0, qy=0.0, qz=0.0,
            lean=0.0, twist=0.0, conf=1.5, frame_id=0,
        )


# --- CmdMsg ---

def test_cmd_msg_neutral():
    msg = CmdMsg.build(src="vr-game", mode="neutral", seq=1)
    assert msg["mode"] == "neutral"


def test_cmd_msg_target_valid():
    msg = CmdMsg.build(src="vr-game", mode="target", seq=2,
                       target_x=0.05, target_y=-0.03,
                       target_pitch=0.1, target_roll=-0.05, speed=0.8)
    assert msg["target_x"] == 0.05


def test_cmd_msg_rejects_target_too_large():
    with pytest.raises(ValueError):
        CmdMsg.build(src="vr-game", mode="target", seq=3,
                     target_x=0.5, target_y=0.0,
                     target_pitch=0.0, target_roll=0.0, speed=1.0)


def test_cmd_msg_rejects_unknown_mode():
    with pytest.raises(ValueError):
        CmdMsg.build(src="vr-game", mode="spin", seq=4)


# --- StateMsg ---

def test_state_msg_ok_no_errors():
    msg = StateMsg.build(src="pose-tracker", status="ok", fps=29.8, errors=[])
    assert msg["status"] == "ok"
    assert msg["errors"] == []


def test_state_msg_fault_with_error():
    err = {"code": "E.cam.disconnect", "msg": "cam0", "first_ts": 1000, "count": 1}
    msg = StateMsg.build(src="pose-tracker", status="fault", errors=[err])
    assert msg["errors"][0]["code"] == "E.cam.disconnect"


def test_state_msg_rejects_unknown_status():
    with pytest.raises(ValueError):
        StateMsg.build(src="pose-tracker", status="broken", errors=[])


# --- SessionMsg ---

def test_session_msg_valid():
    msg = SessionMsg.build(
        src="main-desktop",
        state="run",
        prev="ready",
        session_id="aabbccdd-0000-0000-0000-000000000000",
    )
    assert msg["state"] == "run"


def test_session_msg_rejects_invalid_state():
    with pytest.raises(ValueError):
        SessionMsg.build(
            src="main-desktop",
            state="flying",
            prev="idle",
            session_id="aabbccdd-0000-0000-0000-000000000000",
        )
