#!/usr/bin/env python3
"""
Mock CoG publisher. Publishes synthetic center-of-gravity data at 100 Hz.
Simulates patient slowly swaying — CoG traces a lazy Lissajous on the platform.

Usage:
    python mock_cog.py [--host 127.0.0.1] [--port 5550]
"""
from __future__ import annotations
import argparse
import math
import time
import zmq
import msgpack
from stabilo_bus.messages import CogMsg

RATE_HZ = 60


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5550)
    args = ap.parse_args()

    ctx = zmq.Context()
    sock = ctx.socket(zmq.PUB)
    endpoint = f"tcp://{args.host}:{args.port}"
    sock.connect(endpoint)
    print(f"mock-cog → {endpoint}  ({RATE_HZ} Hz)")

    interval = 1.0 / RATE_HZ
    t0 = time.time()

    try:
        while True:
            t = time.time() - t0
            # Very slow Lissajous: x at 0.0012 Hz (~14 min), y at 0.0016 Hz (~10 min)
            x = 0.05 * math.sin(2 * math.pi * 0.0012 * t)
            y = 0.05 * math.sin(2 * math.pi * 0.0016 * t + 0.7)
            sensors = [
                175.0 + 20 * math.sin(t * 0.02),
                173.0 + 18 * math.cos(t * 0.02),
                171.0 + 22 * math.sin(t * 0.02 + 1.0),
                169.0 + 19 * math.cos(t * 0.02 + 1.0),
            ]
            msg = CogMsg.build(
                src="mock-cog",
                x=x, y=y,
                weight_kg=70.0,
                sensors=sensors,
                tared=True,
            )
            payload = msgpack.packb(msg, use_bin_type=True)
            sock.send_multipart([b"cog", payload])
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        sock.close(linger=0)
        ctx.term()


if __name__ == "__main__":
    main()
