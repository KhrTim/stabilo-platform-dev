"""CoG computation from 4 load-cell readings."""
import pytest
from mcu_bridge.cog_math import compute_cog, CogResult, tare

# Platform geometry: sensors at corners (±half_w, ±half_l)
# Default 400×400 mm platform.

_HW = 200.0  # half-width  mm
_HL = 200.0  # half-length mm

# ── CogResult ────────────────────────────────────────────────────────────────

def test_cog_result_fields():
    r = CogResult(x=0.0, y=0.0, z=0.0, weight_kg=70.0, sensors=(10.0,)*4, tared=False)
    assert r.weight_kg == 70.0


# ── Centered load ────────────────────────────────────────────────────────────

def test_equal_sensors_gives_zero_cog():
    r = compute_cog(tl=17.5, tr=17.5, bl=17.5, br=17.5,
                    half_width=_HW, half_length=_HL)
    assert abs(r.x) < 1e-9
    assert abs(r.y) < 1e-9
    assert abs(r.weight_kg - 70.0) < 1e-6


def test_weight_is_sum_of_sensors():
    r = compute_cog(tl=10.0, tr=20.0, bl=15.0, br=25.0,
                    half_width=_HW, half_length=_HL)
    assert abs(r.weight_kg - 70.0) < 1e-6


# ── Lateral shifts ────────────────────────────────────────────────────────────

def test_all_weight_right_gives_max_positive_x():
    """All weight on right (tr+br) → CoG x = +half_width."""
    r = compute_cog(tl=0.0, tr=35.0, bl=0.0, br=35.0,
                    half_width=_HW, half_length=_HL)
    assert abs(r.x - _HW) < 1e-6


def test_all_weight_left_gives_max_negative_x():
    r = compute_cog(tl=35.0, tr=0.0, bl=35.0, br=0.0,
                    half_width=_HW, half_length=_HL)
    assert abs(r.x - (-_HW)) < 1e-6


def test_all_weight_front_gives_max_positive_y():
    """All weight on front (tl+tr) → CoG y = +half_length."""
    r = compute_cog(tl=35.0, tr=35.0, bl=0.0, br=0.0,
                    half_width=_HW, half_length=_HL)
    assert abs(r.y - _HL) < 1e-6


def test_all_weight_back_gives_max_negative_y():
    r = compute_cog(tl=0.0, tr=0.0, bl=35.0, br=35.0,
                    half_width=_HW, half_length=_HL)
    assert abs(r.y - (-_HL)) < 1e-6


def test_partial_lateral_shift():
    """3/4 weight on right → x = +half_width/2."""
    r = compute_cog(tl=5.0, tr=15.0, bl=5.0, br=15.0,
                    half_width=_HW, half_length=_HL)
    assert abs(r.x - _HW / 2) < 1e-6


# ── Sensor values preserved ──────────────────────────────────────────────────

def test_sensors_in_result():
    r = compute_cog(tl=10.0, tr=20.0, bl=15.0, br=25.0,
                    half_width=_HW, half_length=_HL)
    assert r.sensors == (10.0, 20.0, 15.0, 25.0)


# ── Zero total weight ────────────────────────────────────────────────────────

def test_zero_weight_returns_zero_cog():
    r = compute_cog(tl=0.0, tr=0.0, bl=0.0, br=0.0,
                    half_width=_HW, half_length=_HL)
    assert r.x == 0.0
    assert r.y == 0.0
    assert r.weight_kg == 0.0


# ── Tare ─────────────────────────────────────────────────────────────────────

def test_tare_returns_offset():
    offsets = tare(tl=1.0, tr=2.0, bl=0.5, br=1.5)
    assert offsets == (1.0, 2.0, 0.5, 1.5)


def test_compute_cog_with_tare_offsets():
    off = tare(1.0, 1.0, 1.0, 1.0)
    r = compute_cog(tl=18.5, tr=18.5, bl=18.5, br=18.5,
                    half_width=_HW, half_length=_HL,
                    offsets=off)
    assert abs(r.weight_kg - 70.0) < 1e-6
    assert r.tared is True


def test_tare_clamps_to_zero():
    """Negative sensor reading after tare → 0 (no negative weight)."""
    off = tare(5.0, 5.0, 5.0, 5.0)
    r = compute_cog(tl=3.0, tr=3.0, bl=3.0, br=3.0,
                    half_width=_HW, half_length=_HL,
                    offsets=off)
    assert r.weight_kg == 0.0
