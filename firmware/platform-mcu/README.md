# platform-mcu firmware

**Target**: ESP32-S3 (USB OTG for CDC, sufficient GPIOs for 4× HX711 + 4 motor channels)

## Build

```bash
# Install ESP-IDF >= 5.1
. $IDF_PATH/export.sh
cd firmware/platform-mcu
idf.py build
idf.py -p /dev/ttyACM0 flash monitor
```

## Pin assignments

| Function | GPIO |
|---|---|
| HX711 TL (DAT/CLK) | 4 / 5 |
| HX711 TR (DAT/CLK) | 6 / 7 |
| HX711 BL (DAT/CLK) | 8 / 9 |
| HX711 BR (DAT/CLK) | 10 / 11 |
| E-stop (NC, active-low) | 0 |
| Motor PWM ch0–ch3 | 12–15 |

## Calibration

1. Set `HX711_ZERO_OFFSET` in `main.c` by reading raw counts with no load.
2. Set `HX711_COUNTS_PER_KG` by placing a known weight and measuring raw count difference.
3. Flash, then run `mcu-bridge --port /dev/ttyACM0` and send a `tare` command after the platform is empty.

## Protocol

COBS-framed MessagePack over USB CDC (115200 8N1).  
See `protocol/mcu-serial.md` for full message spec.

## Safety

- Hardware e-stop: GPIO 0 NC button cuts motor PWM in ISR, independent of USB state.
- Watchdog: if no `cmd` frame received within 250 ms during a session, motors go neutral.
- Soft e-stop: `estop` message from bridge also cuts motors.
