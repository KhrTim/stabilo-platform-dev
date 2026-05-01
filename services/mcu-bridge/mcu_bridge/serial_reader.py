"""Async serial reader — accumulates COBS frames from USB CDC stream."""
from __future__ import annotations

import logging
import threading
from typing import Callable, Optional

import serial

from .cobs import decode as cobs_decode, FrameError
from .protocol import parse_frame, ParseError

log = logging.getLogger("mcu-bridge.serial")

_BAUD = 115200
_TIMEOUT = 0.1  # seconds per read call


class MockSerialReader:
    """
    Synthetic serial reader — emits fake CoG frames at 100 Hz.
    Used when no MCU hardware is connected (--port mock).
    """
    import math as _math

    def __init__(self, on_message: Callable[[dict], None],
                 on_error: Optional[Callable[[Exception], None]] = None) -> None:
        self._on_message = on_message
        self._thread: Optional[threading.Thread] = None
        self._running = False

    def start(self) -> None:
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True, name="mock-serial")
        self._thread.start()
        log.info("Mock serial reader started (no hardware)")

    def stop(self) -> None:
        self._running = False
        if self._thread:
            self._thread.join(timeout=1.0)

    def write(self, frame: bytes) -> None:
        pass  # discard — no MCU to receive

    def _run(self) -> None:
        import math, time
        t0 = time.time()
        while self._running:
            t = time.time() - t0
            x = 0.03 * math.sin(2 * math.pi * 0.03 * t)
            y = 0.03 * math.sin(2 * math.pi * 0.05 * t + 0.7)
            sensors = [17.5 + 2 * math.sin(t * 0.1 + i) for i in range(4)]
            total = sum(sensors)
            self._on_message({
                "kind": "cog",
                "x": round(x, 4),
                "y": round(y, 4),
                "weight_kg": round(total, 2),
                "sensors": [round(s, 3) for s in sensors],
                "tared": True,
                "ts": int(time.time() * 1_000_000),
            })
            time.sleep(1.0 / 60)  # 60 Hz


class SerialReader:
    """
    Reads COBS-framed MessagePack messages from a serial port in a background thread.
    Calls on_message(msg_dict) for each successfully decoded frame.
    Calls on_error(exc) for serial or parse errors (optional).
    """

    def __init__(
        self,
        port: str,
        on_message: Callable[[dict], None],
        on_error: Optional[Callable[[Exception], None]] = None,
        baudrate: int = _BAUD,
    ) -> None:
        self._port = port
        self._baudrate = baudrate
        self._on_message = on_message
        self._on_error = on_error
        self._ser: Optional[serial.Serial] = None
        self._thread: Optional[threading.Thread] = None
        self._running = False

    def start(self) -> None:
        self._ser = serial.Serial(self._port, self._baudrate, timeout=_TIMEOUT)
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True, name="serial-reader")
        self._thread.start()
        log.info("Serial reader started on %s @ %d baud", self._port, self._baudrate)

    def stop(self) -> None:
        self._running = False
        if self._thread:
            self._thread.join(timeout=1.0)
        if self._ser and self._ser.is_open:
            self._ser.close()
        log.info("Serial reader stopped")

    def write(self, frame: bytes) -> None:
        """Send a pre-built COBS frame to the MCU."""
        if self._ser and self._ser.is_open:
            self._ser.write(frame)

    def _run(self) -> None:
        buf = bytearray()
        while self._running:
            try:
                chunk = self._ser.read(256)
            except serial.SerialException as e:
                if self._on_error:
                    self._on_error(e)
                break

            for byte in chunk:
                if byte == 0x00:
                    if buf:
                        self._dispatch(bytes(buf) + b"\x00")
                        buf.clear()
                else:
                    buf.append(byte)

    def _dispatch(self, raw: bytes) -> None:
        try:
            msg = parse_frame(raw)
            self._on_message(msg)
        except ParseError as e:
            log.debug("Parse error: %s", e)
            if self._on_error:
                self._on_error(e)
