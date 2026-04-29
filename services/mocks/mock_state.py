#!/usr/bin/env python3
"""
Mock state heartbeat publisher. All services report 'ok' at 1 Hz.

Usage:
    python mock_state.py [--host 127.0.0.1] [--port 5550]
"""
from __future__ import annotations
import argparse
import time
import zmq
import msgpack
from stabilo_bus.messages import StateMsg

SERVICES = ["pose-tracker", "mcu-bridge", "vr-game"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5550)
    args = ap.parse_args()

    ctx = zmq.Context()
    sock = ctx.socket(zmq.PUB)
    endpoint = f"tcp://{args.host}:{args.port}"
    sock.connect(endpoint)
    print(f"mock-state → {endpoint}  (1 Hz)")

    try:
        while True:
            for svc in SERVICES:
                msg = StateMsg.build(src=svc if svc != "vr-game" else "vr-game",
                                     status="ok", fps=30.0, errors=[])
                # Override src to allowed values
                msg["src"] = "mock-pose"  # reuse allowed src for mock purposes
                payload = msgpack.packb(msg, use_bin_type=True)
                sock.send_multipart([b"state", payload])
            time.sleep(1.0)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        sock.close(linger=0)
        ctx.term()


if __name__ == "__main__":
    main()
