# Stabilo Platform

Medical VR rehab system. Patient stands on motorized platform wearing VR headset; doctor controls session from mobile app over Tailscale; two cameras feed pose tracker; platform motion synced to game by MCU.

See `PLAN.md` for full action plan and architecture. See `docs/original-brief.txt` for the original concept brief and `docs/assets/system-scheme.jpg` for the hand-drawn scheme.

## Layout

```
apps/
├── main-desktop/     Flutter desktop orchestrator (session FSM + hot↔cold bridge)
├── doctor-mobile/    Flutter mobile (program select, start/stop, live CoG + pose)
├── display-monitor/  Flutter desktop CoG + pose display
└── vr-game/          Unity project (OpenXR)
services/
├── pose-tracker/     Python: 2 cams → 3D skeleton (YOLO / MediaPipe / ArUco backends)
├── mcu-bridge/       Python: MCU serial ↔ ZeroMQ
└── mocks/            Mock publishers for early UI development
firmware/
└── platform-mcu/     STM32/ESP32 firmware (load cells + motors + hardware e-stop)
protocol/             API contracts (read this first)
├── README.md         Transport tier overview
├── hot-path.md       ZeroMQ on loopback (low latency)
├── cold-path.md      MQTT over Tailscale (telemetry to doctor)
├── session-fsm.md    Session state machine
├── error-model.md    Error codes + reconnect rules
├── mcu-serial.md     MCU USB CDC framing
└── schemas/          JSON Schema (cold) + MessagePack schemas (hot)
libs/
├── stabilo-bus-py/   Python bus client (used by services + mocks)
├── stabilo-bus-dart/ Dart bus client (used by Flutter apps)
└── stabilo-bus-csharp/ C# bus client (used by Unity)
infra/                Mosquitto + Tailscale config
legacy/               Archived prototypes — DO NOT EDIT
├── LibraAppCsharp/   Wii Balance Board WinForms prototype (CoG math reference)
└── Stabile-pose/     Pose tracking experiments (Python core to be ported)
docs/                 Briefs, schemes, design docs
```

## Transport tiers (key concept)

- **Hot path** — ZeroMQ over loopback. Pose ↔ VR ↔ MCU. Latency-critical. ≤ 30 ms p95.
- **Cold path** — MQTT over Tailscale. Main app ↔ Doctor mobile. Latency-tolerant.

Main app bridges hot → cold (downsamples + reprojects) so doctor mobile gets telemetry without coupling to game-loop timing.

## Status

Phase 0 — repo skeleton + protocol contracts. See `PLAN.md` phases.
