"""Clock skew correction via ping/pong round-trips."""
import pytest
from mcu_bridge.clock import ClockSkewEstimator

# ── Basic estimation ──────────────────────────────────────────────────────────

def test_zero_skew_symmetric_rtt():
    """When MCU ts is exactly midway through RTT, skew = 0."""
    est = ClockSkewEstimator()
    # send_ts=1000, recv_ts=1200, mcu_ts=1100 → offset = 0
    est.record(send_ts=1000, recv_ts=1200, mcu_pong_ts=1100)
    assert abs(est.offset_us) < 1.0


def test_positive_skew():
    """MCU clock runs fast — offset is positive."""
    est = ClockSkewEstimator()
    # midpoint = 1100, mcu_ts=1200 → MCU is 100µs ahead
    est.record(send_ts=1000, recv_ts=1200, mcu_pong_ts=1200)
    assert abs(est.offset_us - 100.0) < 1.0


def test_negative_skew():
    est = ClockSkewEstimator()
    est.record(send_ts=1000, recv_ts=1200, mcu_pong_ts=1000)
    assert abs(est.offset_us - (-100.0)) < 1.0


# ── translate_ts ──────────────────────────────────────────────────────────────

def test_translate_ts_applies_offset():
    est = ClockSkewEstimator()
    est.record(send_ts=0, recv_ts=200, mcu_pong_ts=200)  # offset=+100
    translated = est.translate_ts(mcu_ts=5000)
    assert abs(translated - (5000 - 100)) < 1.0


def test_translate_ts_before_any_record():
    """Without any pong, translate_ts returns mcu_ts unchanged."""
    est = ClockSkewEstimator()
    assert est.translate_ts(mcu_ts=12345) == 12345


# ── Averaging over multiple samples ──────────────────────────────────────────

def test_averages_multiple_pongs():
    est = ClockSkewEstimator()
    # Two perfect symmetric pings → average stays 0
    est.record(1000, 1200, 1100)
    est.record(2000, 2200, 2100)
    assert abs(est.offset_us) < 1.0


def test_outlier_high_rtt_downweighted():
    """A very high RTT pong should be ignored (RTT > 50ms)."""
    est = ClockSkewEstimator()
    est.record(0, 100, 50)          # normal, offset=0
    est.record(0, 200_000, 100_000)  # 200ms RTT — outlier, ignore
    assert abs(est.offset_us) < 1.0


# ── rtt_us property ──────────────────────────────────────────────────────────

def test_rtt_us_computed():
    est = ClockSkewEstimator()
    est.record(send_ts=1000, recv_ts=1100, mcu_pong_ts=1050)
    assert abs(est.rtt_us - 100.0) < 1.0


def test_rtt_us_zero_before_records():
    est = ClockSkewEstimator()
    assert est.rtt_us == 0.0
