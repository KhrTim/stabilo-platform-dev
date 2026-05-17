"""mcu-bridge service entry point."""
from __future__ import annotations

import argparse
import logging
import signal
import sys
import time
from typing import Optional

from .clock import ClockSkewEstimator
from .cog_math import CogResult
from .protocol import build_hello, build_ping, build_cmd, build_estop, build_tare
from .publisher import McuPublisher
from .serial_reader import SerialReader, MockSerialReader

log = logging.getLogger("mcu-bridge")

_PING_INTERVAL_S = 1.0
_WATCHDOG_INTERVAL_S = 0.2   # cmd heartbeat during run (< 250 ms MCU watchdog)
_MM_TO_M = 0.001


def run(
    port: str,
    zmq_endpoint: str = "tcp://127.0.0.1:5550",
    half_width_mm: float = 200.0,
    half_length_mm: float = 200.0,
) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )

    clock = ClockSkewEstimator()
    publisher = McuPublisher(zmq_endpoint)
    ping_seq = 0
    running = True
    session_state = "idle"
    tare_offsets = None
    last_cmd: Optional[dict] = None
    last_ping_t = 0.0
    last_watchdog_t = 0.0
    fps_counter = 0
    fps_window_t = time.time()
    fps = 0.0
    errors: list = []
    mcu_ready = False

    def on_message(msg: dict) -> None:
        nonlocal mcu_ready, fps, fps_counter, fps_window_t
        kind = msg.get("kind", "")

        if kind == "mcu_ready":
            log.info("MCU ready: fw=%s caps=%s",
                     msg.get("fw_version", "?"), msg.get("caps", []))
            mcu_ready = True

        elif kind == "cog":
            # MCU sends pre-computed CoG (already did load-cell math in firmware).
            # Translate MCU timestamp to host epoch.
            host_ts = clock.translate_ts(msg.get("ts", 0))
            cog_x = float(msg.get("x", 0.0))
            cog_y = float(msg.get("y", 0.0))
            weight = float(msg.get("weight_kg", 0.0))
            sensors = tuple(msg.get("sensors", [0.0] * 4))
            tared = bool(msg.get("tared", False))
            publisher.publish_cog(cog_x, cog_y, weight, sensors, tared)
            fps_counter += 1
            now = time.time()
            if now - fps_window_t >= 1.0:
                fps = fps_counter / (now - fps_window_t)
                fps_counter = 0
                fps_window_t = now

        elif kind == "state":
            status = msg.get("status", "ok")
            errs = msg.get("errors", [])
            publisher.publish_state(status, fps, errs, {"rtt_us": clock.rtt_us})
            if errs:
                log.warning("MCU errors: %s", errs)

        elif kind == "pong":
            seq = msg.get("seq", 0)
            mcu_ts = msg.get("ts", 0)
            now_us = int(time.time() * 1_000_000)
            # recv_ts approximation: use current host time (ping ts was send time)
            # A proper implementation stores send_ts by seq — simplified here
            clock.record(
                send_ts=now_us - int(clock.rtt_us or 5000),
                recv_ts=now_us,
                mcu_pong_ts=mcu_ts,
            )

        elif kind == "estop":
            log.warning("MCU e-stop: %s", msg.get("reason", "unknown"))
            publisher.publish_state("estop", fps, ["E.mcu.estop"], {})

    def on_error(exc: Exception) -> None:
        log.error("Serial error: %s", exc)

    if port == "mock":
        reader = MockSerialReader(on_message=on_message, on_error=on_error)
    else:
        reader = SerialReader(port, on_message=on_message, on_error=on_error)

    def _stop(sig, _frame):
        nonlocal running
        log.info("Shutting down (signal %d)", sig)
        running = False

    signal.signal(signal.SIGINT, _stop)
    if sys.platform != 'win32':
        signal.signal(signal.SIGTERM, _stop)

    reader.start()
    reader.write(build_hello())
    log.info("mcu-bridge running on %s → %s", port, zmq_endpoint)

    try:
        while running:
            now = time.time()

            # Ping heartbeat
            if now - last_ping_t >= _PING_INTERVAL_S:
                reader.write(build_ping(seq=ping_seq))
                ping_seq = (ping_seq + 1) % 256
                last_ping_t = now

            # Watchdog cmd during run (keeps MCU alive)
            if session_state == "run" and last_cmd and \
               now - last_watchdog_t >= _WATCHDOG_INTERVAL_S:
                reader.write(build_cmd(**last_cmd))
                last_watchdog_t = now

            time.sleep(0.01)
    finally:
        reader.write(build_estop(reason="bridge_shutdown"))
        time.sleep(0.05)
        reader.stop()
        publisher.close()
        log.info("mcu-bridge stopped")


def main() -> None:
    parser = argparse.ArgumentParser(description="Stabilo MCU bridge")
    parser.add_argument("--port", required=True, help="Serial port (e.g. /dev/ttyACM0) or 'mock'")
    parser.add_argument("--zmq", default="tcp://127.0.0.1:5550")
    parser.add_argument("--half-width", type=float, default=200.0,
                        help="Platform half-width mm (unused if MCU computes CoG)")
    parser.add_argument("--half-length", type=float, default=200.0)
    args = parser.parse_args()
    run(args.port, args.zmq, args.half_width, args.half_length)


if __name__ == "__main__":
    main()
