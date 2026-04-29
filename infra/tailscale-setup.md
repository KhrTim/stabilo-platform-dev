# Tailscale Setup

Tailscale creates a private WireGuard mesh between the main computer and the doctor's mobile device. MQTT runs over this mesh.

## 1. Install Tailscale

**Main computer (macOS):**
```
brew install tailscale
sudo tailscale up
```
Or download from https://tailscale.com/download/mac.

**Doctor mobile (iOS/Android):** Install the Tailscale app from the App Store / Play Store.

## 2. Join the same tailnet

Both devices must authenticate to the same Tailscale account (or a shared tailnet via multi-user access).

- Log in on both devices with the same account (personal use) or invite the doctor's device to your tailnet (teams).
- After login, each device gets a stable `100.x.x.x` IP and a DNS name like `main-computer.tail12345.ts.net`.

## 3. Find main computer's Tailscale IP

```
tailscale ip -4
```

This IP is what goes into `mosquitto.conf` and what the doctor-mobile Flutter app connects to.

## 4. Configure Mosquitto to bind to Tailscale IP

In `infra/mosquitto.conf`, replace `<tailscale-ip>` with the output of the above command.

Start Mosquitto:
```
brew services start mosquitto
# or
mosquitto -c /path/to/stabilo-platform-dev/infra/mosquitto.conf -d
```

## 5. Verify connectivity

From the doctor's phone (or any device on the tailnet), use MQTT Explorer or:
```
mosquitto_sub -h <main-tailscale-ip> -p 1883 -t '#' -v
```

From the main computer:
```
mosquitto_pub -h <main-tailscale-ip> -p 1883 -t 'test/ping' -m 'hello'
```

## 6. Firewall

Tailscale handles NAT traversal. No port forwarding needed. However:

- macOS firewall: allow `mosquitto` incoming connections, or add an exception for port 1883 on the Tailscale interface (`utun*`).
- Confirm with: `sudo pfctl -sr | grep 1883`

## App configuration

Doctor-mobile Flutter app reads the broker host from its config file at startup. In development, it can be set in `.env` or environment variable. Example:

```
STABILO_MQTT_BROKER=100.64.0.1   # main computer tailscale IP
STABILO_MQTT_PORT=1883
```

Main-desktop binds ZeroMQ on loopback (127.0.0.1) — no Tailscale needed for hot path.

## Phase 5: mTLS

When ready to enable mTLS (see `mosquitto.conf` TLS block):

1. Generate CA + server cert on main computer (openssl).
2. Mint a client cert for the doctor's device.
3. Distribute client cert to phone via secure channel.
4. Switch `listener 1883` → `listener 8883`, enable cert blocks.
5. Set `STABILO_MQTT_PORT=8883` in doctor-mobile config.
