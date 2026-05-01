# mcu-bridge

Python service — ESP32-S3 serial ↔ ZMQ bridge.

## Role

- Reads COBS-framed binary messages from the ESP32-S3 over USB CDC (115200 baud).
- Decodes load-cell readings into centre-of-gravity (CoG) coordinates.
- Publishes `cog` topic on ZMQ bus at ~60 Hz.
- Forwards `motor` command messages from ZMQ bus to the MCU.
- Supports `--port mock` for hardware-free development (simulates load cells).

## Install

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## Run

**Mock serial (no hardware):**
```bash
.venv/bin/mcu-bridge --port mock
```

**Real MCU:**
```bash
.venv/bin/mcu-bridge --port /dev/tty.usbmodem*
```

Flash the MCU firmware first — see `firmware/platform-mcu/README.md`.

## Test

```bash
.venv/bin/pytest -q   # 48 tests
```

## Serial protocol

COBS framing over USB CDC 115200 baud. Message format: `[topic 1B][payload N B]` wrapped in COBS frame + 0x00 delimiter. See `protocol/mcu-serial.md` for full spec.

## ZMQ output / input

| Direction | Topic | Rate | Payload keys |
|---|---|---|---|
| Publish | `cog` | ~60 Hz | `x`, `y`, `ts` |
| Subscribe | `motor` | on demand | `angle_deg`, `speed_pct` |
