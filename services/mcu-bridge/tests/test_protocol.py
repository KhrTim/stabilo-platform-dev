"""MCU serial protocol: COBS+MessagePack frame encode/decode."""
import pytest
import msgpack
from mcu_bridge.cobs import encode as cobs_encode
from mcu_bridge.protocol import (
    build_frame,
    parse_frame,
    build_hello,
    build_ping,
    build_cmd,
    build_estop,
    build_tare,
    ParseError,
)

# ── Helpers ──────────────────────────────────────────────────────────────────

def _roundtrip(msg: dict) -> dict:
    frame = build_frame(msg)
    return parse_frame(frame)


# ── build_frame / parse_frame ────────────────────────────────────────────────

def test_frame_roundtrip_simple():
    msg = {"kind": "ping", "v": 1, "ts": 1000, "src": "mcu-bridge"}
    assert _roundtrip(msg) == msg


def test_frame_ends_with_zero():
    frame = build_frame({"kind": "ping", "v": 1, "ts": 0, "src": "mcu-bridge"})
    assert frame[-1] == 0x00


def test_frame_no_zero_before_terminator():
    frame = build_frame({"kind": "cog", "v": 1, "ts": 1000, "src": "mcu",
                         "x": 0.05, "y": -0.02, "weight_kg": 70.0})
    assert 0x00 not in frame[:-1]


def test_parse_frame_raises_on_garbage():
    with pytest.raises(ParseError):
        parse_frame(b"\xff\xff\xff\x00")


def test_parse_frame_raises_on_empty():
    with pytest.raises(ParseError):
        parse_frame(b"")


# ── Builder helpers ──────────────────────────────────────────────────────────

def test_build_hello_kind():
    f = build_hello()
    msg = parse_frame(f)
    assert msg["kind"] == "hello"
    assert msg["src"] == "mcu-bridge"


def test_build_ping_has_seq():
    f = build_ping(seq=42)
    msg = parse_frame(f)
    assert msg["kind"] == "ping"
    assert msg["seq"] == 42


def test_build_cmd_fields():
    f = build_cmd(mode="target", target_x=0.05, target_y=-0.02,
                  pitch=0.0, roll=0.0, speed=0.5, seq=1)
    msg = parse_frame(f)
    assert msg["kind"] == "cmd"
    assert msg["mode"] == "target"
    assert abs(msg["target_x"] - 0.05) < 1e-9
    assert msg["seq"] == 1


def test_build_estop():
    f = build_estop(reason="doctor_triggered")
    msg = parse_frame(f)
    assert msg["kind"] == "estop"
    assert msg["reason"] == "doctor_triggered"


def test_build_tare():
    f = build_tare()
    msg = parse_frame(f)
    assert msg["kind"] == "tare"


# ── Incoming MCU message parsing ─────────────────────────────────────────────

def _make_mcu_frame(payload: dict) -> bytes:
    return cobs_encode(msgpack.packb(payload))


def test_parse_mcu_ready():
    frame = _make_mcu_frame({
        "kind": "mcu_ready", "v": 1, "ts": 500, "src": "mcu",
        "fw_version": "0.1.0", "caps": ["cog", "estop"],
    })
    msg = parse_frame(frame)
    assert msg["kind"] == "mcu_ready"
    assert msg["fw_version"] == "0.1.0"


def test_parse_cog_message():
    frame = _make_mcu_frame({
        "kind": "cog", "v": 1, "ts": 12345, "src": "mcu",
        "x": 0.05, "y": -0.02, "z": 0.0,
        "weight_kg": 68.5,
        "sensors": [17.0, 17.5, 17.0, 17.0],
        "tared": True,
    })
    msg = parse_frame(frame)
    assert msg["kind"] == "cog"
    assert abs(msg["x"] - 0.05) < 1e-9
    assert msg["tared"] is True


def test_parse_pong():
    frame = _make_mcu_frame({
        "kind": "pong", "v": 1, "ts": 9999, "src": "mcu", "seq": 7,
    })
    msg = parse_frame(frame)
    assert msg["kind"] == "pong"
    assert msg["seq"] == 7
