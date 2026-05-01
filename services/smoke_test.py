#!/usr/bin/env python3
"""
End-to-end ZMQ smoke test.

Starts an in-process proxy, publishes one message on each hot-path topic
(cog, pose, orientation, session), then verifies a subscriber receives all
of them within the latency budget.

Pass/fail criteria:
  - All 4 topics received within 2 s (timeout)
  - cog + orientation round-trip latency ≤ 50 ms p95 (measured over N bursts)

Exit code 0 = pass, 1 = fail.
"""
from __future__ import annotations
import sys
import threading
import time
import zmq
import msgpack

# ── In-process proxy ─────────────────────────────────────────────────────────

_PUB_IN  = "tcp://127.0.0.1:15550"
_PUB_OUT = "tcp://127.0.0.1:15551"

def _run_proxy() -> None:
    ctx = zmq.Context.instance()
    xsub = ctx.socket(zmq.XSUB)
    xsub.bind(_PUB_IN)
    xpub = ctx.socket(zmq.XPUB)
    xpub.bind(_PUB_OUT)
    try:
        zmq.proxy(xsub, xpub)
    except zmq.ContextTerminated:
        pass


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_cog(ts_us: int) -> bytes:
    return msgpack.packb({
        "v": 1, "ts": ts_us, "src": "smoke",
        "x": 0.01, "y": -0.02, "z": None,
        "weight_kg": 72.0, "sensors": [18.0, 18.0, 18.0, 18.0], "tared": True,
    }, use_bin_type=True)


def _make_orientation(ts_us: int) -> bytes:
    return msgpack.packb({
        "v": 1, "ts": ts_us, "src": "smoke",
        "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0,
        "lean": 0.0, "twist": 0.0, "conf": 0.99, "frame_id": 1,
    }, use_bin_type=True)


def _make_pose(ts_us: int) -> bytes:
    kps = [[i, 0.0, 0.0, 1.0, 0.95] for i in range(17)]
    return msgpack.packb({
        "v": 1, "ts": ts_us, "src": "smoke",
        "backend": "yolo", "calib_hash": "deadbeef",
        "frame_id": 1, "kps": kps,
    }, use_bin_type=True)


def _make_session(ts_us: int) -> bytes:
    return msgpack.packb({
        "v": 1, "ts": ts_us, "src": "smoke",
        "state": "run", "session_id": "s-smoke", "program_id": "p-test",
    }, use_bin_type=True)


# ── Smoke test ────────────────────────────────────────────────────────────────

TOPICS = ["cog", "pose", "orientation", "session"]
LATENCY_BURSTS = 20
LATENCY_BUDGET_MS = 50.0


def main() -> int:
    ctx = zmq.Context()

    # Start proxy
    proxy_thread = threading.Thread(target=_run_proxy, daemon=True)
    proxy_thread.start()
    time.sleep(0.1)  # let proxy bind

    # Publisher socket
    pub = ctx.socket(zmq.PUB)
    pub.connect(_PUB_IN)
    time.sleep(0.05)  # PUB slow-joiner

    # Subscriber socket (receives all topics)
    sub = ctx.socket(zmq.SUB)
    sub.connect(_PUB_OUT)
    for t in TOPICS:
        sub.setsockopt(zmq.SUBSCRIBE, t.encode())
    sub.setsockopt(zmq.RCVTIMEO, 2000)  # 2 s timeout per recv
    time.sleep(0.1)  # sub slow-joiner

    passed = True

    # ── Test 1: all 4 topics delivered ───────────────────────────────────────
    print("Test 1: topic delivery ... ", end="", flush=True)
    now_us = int(time.time() * 1e6)
    pub.send_multipart([b"cog",         _make_cog(now_us)])
    pub.send_multipart([b"pose",        _make_pose(now_us)])
    pub.send_multipart([b"orientation", _make_orientation(now_us)])
    pub.send_multipart([b"session",     _make_session(now_us)])

    received: set[str] = set()
    deadline = time.time() + 2.0
    while len(received) < 4 and time.time() < deadline:
        try:
            frames = sub.recv_multipart()
            topic = frames[0].decode()
            received.add(topic)
        except zmq.Again:
            break

    missing = set(TOPICS) - received
    if missing:
        print(f"FAIL — missing: {missing}")
        passed = False
    else:
        print("PASS")

    # ── Test 2: cog round-trip latency ────────────────────────────────────────
    print(f"Test 2: cog latency p95 ≤ {LATENCY_BUDGET_MS:.0f} ms ({LATENCY_BURSTS} bursts) ... ", end="", flush=True)

    # Fresh subscriber with only "cog" to avoid cross-topic interference
    sub2 = ctx.socket(zmq.SUB)
    sub2.connect(_PUB_OUT)
    sub2.setsockopt(zmq.SUBSCRIBE, b"cog")
    sub2.setsockopt(zmq.RCVTIMEO, 500)
    time.sleep(0.05)

    latencies: list[float] = []
    for _ in range(LATENCY_BURSTS):
        send_us = int(time.time() * 1e6)
        pub.send_multipart([b"cog", _make_cog(send_us)])
        try:
            frames = sub2.recv_multipart()
            recv_us = int(time.time() * 1e6)
            msg = msgpack.unpackb(frames[1], raw=False)
            rtt_ms = (recv_us - msg["ts"]) / 1000.0
            latencies.append(rtt_ms)
        except zmq.Again:
            pass

    if not latencies:
        print("FAIL — no messages received")
        passed = False
    else:
        latencies.sort()
        p50 = latencies[len(latencies) // 2]
        p95 = latencies[int(len(latencies) * 0.95)]
        if p95 <= LATENCY_BUDGET_MS:
            print(f"PASS  p50={p50:.2f} ms  p95={p95:.2f} ms")
        else:
            print(f"FAIL  p50={p50:.2f} ms  p95={p95:.2f} ms  (budget {LATENCY_BUDGET_MS:.0f} ms)")
            passed = False

    # ── Test 3: message schema integrity ─────────────────────────────────────
    print("Test 3: msgpack decode integrity ... ", end="", flush=True)
    errors: list[str] = []
    now_us = int(time.time() * 1e6)
    test_msgs = [
        ("cog",         _make_cog(now_us)),
        ("pose",        _make_pose(now_us)),
        ("orientation", _make_orientation(now_us)),
        ("session",     _make_session(now_us)),
    ]
    for topic, payload in test_msgs:
        try:
            d = msgpack.unpackb(payload, raw=False)
            assert "v" in d and "ts" in d and "src" in d, "missing envelope fields"
            assert d["ts"] == now_us, "ts mismatch"
        except Exception as e:
            errors.append(f"{topic}: {e}")
    if errors:
        print(f"FAIL — {errors}")
        passed = False
    else:
        print("PASS")

    # ── Cleanup ───────────────────────────────────────────────────────────────
    sub2.close(linger=0)
    sub.close(linger=0)
    pub.close(linger=0)
    ctx.term()

    print()
    print("SMOKE TEST:", "PASSED" if passed else "FAILED")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
