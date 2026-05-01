# display-monitor

Flutter macOS app — real-time patient visualisation for the clinician's workstation.

## Role

Renders two live data streams from the ZMQ WebSocket bridge (`ws://localhost:8765`):

- **CoG dot** — white dot on black canvas tracing the patient's centre of gravity.
- **COCO-17 skeleton** — green wireframe of 17 body keypoints updated at ~60 fps.
- **Session state badge** — top bar shows current FSM state (idle / running / paused).

## Run

```bash
flutter pub get   # first time only
flutter run -d macos
```

Requires the WebSocket bridge (`zmq_ws_bridge.py`) to be running on port 8765. Use **main-desktop → Setup → Start All** or start services manually (see repo runbook).

## Test

```bash
flutter test
```

## Data sources

| Topic | Source | Rate |
|---|---|---|
| `cog` | mcu-bridge or mock_cog | ~60 Hz |
| `pose` | pose-tracker | ~60 Hz |
| `state` | mock_state | ~1 Hz |
