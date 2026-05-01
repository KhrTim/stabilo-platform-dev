# doctor-mobile

Flutter macOS/iOS app — clinician remote control panel.

## Role

Connects over Tailscale to the host machine's WebSocket bridge and provides:

- **CoG dial** — animated arc showing patient balance deviation.
- **Session controls** — Start / Pause / Stop / E-STOP buttons.
- **Connection status bar** — shows connected / reconnecting state.

## Run

```bash
flutter pub get   # first time only
flutter run -d macos          # macOS desktop
flutter run -d <device-id>    # iOS device over Tailscale
```

Requires the WebSocket bridge (`zmq_ws_bridge.py`) running on the host. On a real iOS device, the host's Tailscale IP replaces `localhost`.

## Test

```bash
flutter test
```

## iOS deployment

1. Open `ios/Runner.xcworkspace` in Xcode.
2. Set team + bundle ID.
3. Update `ws://localhost:8765` to the host's Tailscale IP in the app settings.
4. Build and install.
