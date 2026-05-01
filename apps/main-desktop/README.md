# main-desktop

Flutter macOS app — session orchestrator and setup GUI for the Stabilo Platform.

## Role

- **Session tab** — controls session FSM (start / pause / stop / e-stop), live message log, program selector.
- **Setup tab → Backend Services** — start/stop all 6 backend processes (ZMQ proxy, mocks, mcu-bridge, pose-tracker, WS bridge) with status dots and per-service log.
- **Setup tab → Camera Calibration** — GUI wizard wrapping `pose-calibrate` CLI: generate ChArUco board, intrinsic calibration per camera, stereo calibration, verify. Shows live stdout and parsed RMS.

## Run

```bash
flutter pub get   # first time only
flutter run -d macos
```

## Test

```bash
flutter test
```

## State management

`SessionFsm`, `CalibrationState`, `ServicesState` — all `ChangeNotifier`, provided at root via `MultiProvider`.

## Key files

| File | Purpose |
|---|---|
| `lib/screens/home_screen.dart` | NavigationRail + Session/Setup tab switching |
| `lib/screens/setup_screen.dart` | Setup layout (ServicesPanel + CalibrationPanel) |
| `lib/state/services_state.dart` | 6-service lifecycle, startAll order, ready-line detection |
| `lib/state/calibration_state.dart` | Per-step status, RMS parsing, stale-run cancellation |
| `lib/services/process_runner.dart` | Process.start wrapper, merged stdout+stderr stream |
| `lib/services/repo_paths.dart` | Auto-detect venv binaries by walking up from CWD |

## macOS entitlements

Sandbox is **dropped** (internal app, not App Store). `com.apple.security.network.client` is kept for outbound WebSocket.
