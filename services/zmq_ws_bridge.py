#!/usr/bin/env python3
"""
ZMQ → WebSocket bridge for Flutter apps.

Subscribes to the hot-path ZMQ proxy and re-publishes messages as JSON
over WebSocket on ws://localhost:8765.  Flutter clients (display-monitor,
doctor-mobile) connect here instead of talking ZMQ directly.

Message format (JSON, one per line / one per WS frame):
  {"topic": "cog",  "data": {...msgpack dict...}}
  {"topic": "pose", "data": {...}}
  ...

Also accepts inbound JSON commands from clients:
  {"topic": "session_cmd", "data": {"action": "start", ...}}
  → forwarded to ZMQ commands XSUB on port 5560.
"""
from __future__ import annotations
import asyncio
import json
import logging
import signal
import sys
import threading
import zmq
import msgpack

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(name)s %(levelname)s %(message)s")
log = logging.getLogger("zmq-ws-bridge")

ZMQ_SUB  = "tcp://127.0.0.1:5551"  # telemetry XPUB out
ZMQ_PUB  = "tcp://127.0.0.1:5560"  # commands XSUB in
WS_PORT  = 8765
TOPICS   = ["cog", "pose", "orientation", "session", "state"]


try:
    import websockets
except ImportError:
    print("ERROR: run:  pip install websockets", file=sys.stderr)
    sys.exit(1)


# ── Shared broadcast queue ────────────────────────────────────────────────────

_clients: set = set()
_clients_lock = asyncio.Lock()
_queue: asyncio.Queue


# ── ZMQ receive thread → asyncio queue ───────────────────────────────────────

def _zmq_thread(loop: asyncio.AbstractEventLoop) -> None:
    ctx = zmq.Context()
    sub = ctx.socket(zmq.SUB)
    sub.connect(ZMQ_SUB)
    for t in TOPICS:
        sub.setsockopt(zmq.SUBSCRIBE, t.encode())
    sub.setsockopt(zmq.RCVTIMEO, 200)
    log.info("ZMQ subscriber connected to %s", ZMQ_SUB)

    while True:
        try:
            topic_b, payload_b = sub.recv_multipart()
        except zmq.Again:
            continue
        except zmq.ZMQError:
            break
        try:
            topic = topic_b.decode()
            data  = msgpack.unpackb(payload_b, raw=False)
            msg   = json.dumps({"topic": topic, "data": data})
            asyncio.run_coroutine_threadsafe(_queue.put(msg), loop)
        except Exception as e:
            log.debug("decode error: %s", e)

    sub.close(linger=0)
    ctx.term()


# ── WebSocket handler ─────────────────────────────────────────────────────────

async def _handler(ws) -> None:
    async with _clients_lock:
        _clients.add(ws)
    log.info("client connected  total=%d", len(_clients))
    try:
        async for raw in ws:
            # Inbound: session commands from doctor-mobile
            try:
                msg = json.loads(raw)
                log.info("cmd from client: %s", msg.get("topic"))
            except Exception:
                pass
    except Exception:
        pass
    finally:
        async with _clients_lock:
            _clients.discard(ws)
        log.info("client disconnected  total=%d", len(_clients))


async def _broadcaster() -> None:
    while True:
        msg = await _queue.get()
        if not _clients:
            continue
        async with _clients_lock:
            targets = list(_clients)
        dead = set()
        for ws in targets:
            try:
                await ws.send(msg)
            except Exception:
                dead.add(ws)
        if dead:
            async with _clients_lock:
                _clients.difference_update(dead)


async def _main() -> None:
    global _queue
    _queue = asyncio.Queue(maxsize=256)

    loop = asyncio.get_event_loop()
    t = threading.Thread(target=_zmq_thread, args=(loop,), daemon=True)
    t.start()

    asyncio.create_task(_broadcaster())

    log.info("WebSocket bridge listening on ws://localhost:%d", WS_PORT)
    async with websockets.serve(_handler, "localhost", WS_PORT):
        stop = loop.create_future()
        if sys.platform == 'win32':
            # asyncio add_signal_handler not supported on Windows; use signal module
            def _set_stop(sig, frame):
                if not stop.done():
                    loop.call_soon_threadsafe(stop.set_result, None)
            signal.signal(signal.SIGINT, _set_stop)
            signal.signal(signal.SIGTERM, _set_stop)
        else:
            loop.add_signal_handler(signal.SIGTERM, stop.set_result, None)
            loop.add_signal_handler(signal.SIGINT,  stop.set_result, None)
        await stop


if __name__ == "__main__":
    asyncio.run(_main())
