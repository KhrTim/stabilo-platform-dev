# MCU Serial Protocol

Between `services/mcu-bridge` (host, Python) and `firmware/platform-mcu` (MCU, C/C++).

## Physical

USB CDC ACM (USB virtual serial). 115200 8N1 nominal; MCU may negotiate higher. Cable: USB-A (host) ↔ USB-C/Micro-B (MCU).

## Framing

**COBS** (Consistent Overhead Byte Stuffing) with terminating `0x00`.

Each frame on the wire:

```
[ COBS-encoded bytes ] [0x00]
```

Decoded payload is **MessagePack** with the same `v`/`ts`/`src` envelope as bus messages, plus `kind` field.

## Message kinds

| Kind | Direction | Meaning |
|---|---|---|
| `hello` | host → MCU | After serial open. MCU replies with `mcu_ready`. |
| `mcu_ready` | MCU → host | Sent on boot or after `hello`. Includes firmware version + capabilities. |
| `cog` | MCU → host | Streaming CoG sample (drives hot-path `cog`). |
| `state` | MCU → host | Heartbeat, errors. 1 Hz + on-change. |
| `cmd` | host → MCU | Motion command. |
| `estop` | host → MCU | Soft e-stop. MCU returns to neutral and powers down motors. |
| `tare` | host → MCU | Zero load cells. |
| `set_limits` | host → MCU | Configure motion bounds. |
| `pong` | MCU → host | Reply to `ping`. Used for clock skew measurement. |
| `ping` | host → MCU | Heartbeat probe. 1 Hz. |

## Schemas

See `schemas/mcu-*.msgpack.md`.

## Hardware e-stop

A physical NC button is wired to an MCU GPIO line that:
1. Cuts motor PWM in firmware ISR (independent of any USB state).
2. Sets a fault flag readable over serial.
3. Forces MCU to publish `state.estop` on next heartbeat.

If USB is disconnected when e-stop is pressed, the motor power is still cut. Software is informed only when the bridge reconnects.

## Watchdog

During FSM `run`, MCU expects a `cmd` frame at least every 250 ms. If the gap exceeds 250 ms, MCU returns to neutral and emits `state.fault E.mcu.watchdog`.

## Time

MCU has its own monotonic microsecond clock starting at boot. Host computes offset using `ping`/`pong` round-trips and translates MCU `ts` into host epoch microseconds before publishing on the hot path.
