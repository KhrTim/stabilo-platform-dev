"""Ping/pong round-trip clock skew estimator."""
from __future__ import annotations

_MAX_RTT_US = 50_000.0   # discard pongs with RTT > 50 ms (outliers)
_ALPHA = 0.2              # exponential moving average weight


class ClockSkewEstimator:
    """
    Estimates offset between host and MCU clocks using ping/pong messages.

    offset_us = mcu_clock - host_clock (positive = MCU ahead).

    Uses a simple EMA over accepted samples (RTT < 50 ms).
    """

    def __init__(self) -> None:
        self._offset_us: float = 0.0
        self._rtt_us: float = 0.0
        self._has_data: bool = False

    def record(self, send_ts: int, recv_ts: int, mcu_pong_ts: int) -> None:
        """
        Record one ping/pong exchange.

        send_ts, recv_ts — host-clock microseconds at send and receive.
        mcu_pong_ts      — MCU timestamp from the pong message.
        """
        rtt = float(recv_ts - send_ts)
        if rtt <= 0 or rtt > _MAX_RTT_US:
            return  # outlier or clock jump — discard

        host_midpoint = send_ts + rtt / 2.0
        sample_offset = float(mcu_pong_ts) - host_midpoint

        if not self._has_data:
            self._offset_us = sample_offset
            self._rtt_us = rtt
            self._has_data = True
        else:
            self._offset_us = (1 - _ALPHA) * self._offset_us + _ALPHA * sample_offset
            self._rtt_us    = (1 - _ALPHA) * self._rtt_us    + _ALPHA * rtt

    def translate_ts(self, mcu_ts: int) -> float:
        """Convert an MCU-clock timestamp to host-epoch microseconds."""
        if not self._has_data:
            return float(mcu_ts)
        return float(mcu_ts) - self._offset_us

    @property
    def offset_us(self) -> float:
        return self._offset_us

    @property
    def rtt_us(self) -> float:
        return self._rtt_us
