"""Envelope: every message must have v, ts, src."""
import time
import pytest
from stabilo_bus.envelope import make_envelope, validate_envelope, EnvelopeError


def test_make_envelope_has_required_fields():
    env = make_envelope(src="pose-tracker")
    assert env["v"] == 1
    assert "ts" in env
    assert env["src"] == "pose-tracker"


def test_make_envelope_ts_is_microseconds():
    before = int(time.time() * 1e6)
    env = make_envelope(src="mcu-bridge")
    after = int(time.time() * 1e6)
    assert before <= env["ts"] <= after


def test_make_envelope_allows_known_src():
    valid_srcs = [
        "main-desktop", "doctor-mobile", "display-monitor", "vr-game",
        "pose-tracker", "mcu-bridge", "mock-cog", "mock-pose",
    ]
    for src in valid_srcs:
        env = make_envelope(src=src)
        assert env["src"] == src


def test_make_envelope_rejects_unknown_src():
    with pytest.raises(ValueError):
        make_envelope(src="unknown-service")


def test_validate_envelope_passes_valid():
    msg = {"v": 1, "ts": 1000, "src": "pose-tracker"}
    validate_envelope(msg)  # no exception


def test_validate_envelope_missing_v():
    with pytest.raises(EnvelopeError):
        validate_envelope({"ts": 1000, "src": "pose-tracker"})


def test_validate_envelope_missing_ts():
    with pytest.raises(EnvelopeError):
        validate_envelope({"v": 1, "src": "pose-tracker"})


def test_validate_envelope_missing_src():
    with pytest.raises(EnvelopeError):
        validate_envelope({"v": 1, "ts": 1000})


def test_validate_envelope_rejects_unknown_major_version():
    with pytest.raises(EnvelopeError):
        validate_envelope({"v": 99, "ts": 1000, "src": "pose-tracker"})


def test_validate_envelope_rejects_wrong_src():
    with pytest.raises(EnvelopeError):
        validate_envelope({"v": 1, "ts": 1000, "src": "rogue-service"})
