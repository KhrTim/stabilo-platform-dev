#!/usr/bin/env python3
"""
Standalone ZMQ XPUB/XSUB proxy for development.
In production, main-desktop runs this proxy internally.

Telemetry:  XSUB bind :5550 (publishers connect)
            XPUB bind :5551 (subscribers connect)
Commands:   XSUB bind :5560 (controllers connect)
            XPUB bind :5561 (actuators connect)
"""
from __future__ import annotations
import threading
import zmq


def proxy_pair(in_addr: str, out_addr: str, name: str) -> None:
    ctx = zmq.Context.instance()
    xsub = ctx.socket(zmq.XSUB)
    xsub.bind(in_addr)
    xpub = ctx.socket(zmq.XPUB)
    xpub.bind(out_addr)
    print(f"{name}: {in_addr} → {out_addr}")
    zmq.proxy(xsub, xpub)


def main() -> None:
    t1 = threading.Thread(
        target=proxy_pair,
        args=("tcp://127.0.0.1:5550", "tcp://127.0.0.1:5551", "telemetry"),
        daemon=True,
    )
    t2 = threading.Thread(
        target=proxy_pair,
        args=("tcp://127.0.0.1:5560", "tcp://127.0.0.1:5561", "commands"),
        daemon=True,
    )
    t1.start()
    t2.start()
    print("ZMQ proxy running. Ctrl+C to stop.")
    try:
        t1.join()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
