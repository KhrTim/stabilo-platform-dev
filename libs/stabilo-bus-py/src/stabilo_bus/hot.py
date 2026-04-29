"""
Hot-path ZeroMQ client.

Publish: connect to proxy XSUB (telem_in or cmd_in). Send (topic, payload) frames.
Subscribe: connect to proxy XPUB (telem_out or cmd_out). Receive (topic, payload) frames.

Wire format: topic frame = UTF-8 bytes; payload frame = msgpack-encoded dict.
"""
from __future__ import annotations
import threading
from typing import Callable, Optional
import zmq
import msgpack
from .envelope import validate_envelope


class HotClient:
    def __init__(self, src: str) -> None:
        self._src = src
        self._ctx = zmq.Context.instance()
        self._pub_sock: Optional[zmq.Socket] = None
        self._sub_sock: Optional[zmq.Socket] = None
        self._callbacks: dict[str, list[Callable]] = {}
        self._sub_thread: Optional[threading.Thread] = None
        self._running = False
        self._closed = False

    # --- connection ---

    def connect_telemetry_publisher(self, endpoint: str) -> None:
        self._pub_sock = self._ctx.socket(zmq.PUB)
        self._pub_sock.connect(endpoint)

    def connect_telemetry_subscriber(self, endpoint: str) -> None:
        self._sub_sock = self._ctx.socket(zmq.SUB)
        self._sub_sock.connect(endpoint)
        self._sub_sock.setsockopt(zmq.RCVTIMEO, 100)
        self._running = True
        self._sub_thread = threading.Thread(target=self._recv_loop, daemon=True)
        self._sub_thread.start()

    def connect_command_publisher(self, endpoint: str) -> None:
        self._pub_sock = self._ctx.socket(zmq.PUB)
        self._pub_sock.connect(endpoint)

    def connect_command_subscriber(self, endpoint: str) -> None:
        self.connect_telemetry_subscriber(endpoint)

    # --- pub/sub ---

    def subscribe(self, topic: str, callback: Callable[[dict], None]) -> None:
        if self._sub_sock is None:
            raise RuntimeError("No subscriber socket connected. Call connect_telemetry_subscriber first.")
        self._callbacks.setdefault(topic, []).append(callback)
        self._sub_sock.setsockopt(zmq.SUBSCRIBE, topic.encode())

    def publish(self, topic: str, msg: dict) -> None:
        if self._pub_sock is None:
            raise RuntimeError("No publisher socket connected. Call connect_telemetry_publisher first.")
        validate_envelope(msg)
        payload = msgpack.packb(msg, use_bin_type=True)
        self._pub_sock.send_multipart([topic.encode(), payload])

    # --- receive loop ---

    def _recv_loop(self) -> None:
        while self._running:
            try:
                frames = self._sub_sock.recv_multipart()
            except zmq.Again:
                continue
            except zmq.ZMQError:
                break  # socket closed or context terminated
            if len(frames) != 2:
                continue
            topic = frames[0].decode(errors="replace")
            try:
                msg = msgpack.unpackb(frames[1], raw=False)
            except Exception:
                continue
            for cb in self._callbacks.get(topic, []):
                try:
                    cb(msg)
                except Exception:
                    pass

    # --- cleanup ---

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._running = False
        # Wait for recv thread to exit before closing socket (prevents use-after-free crash).
        # RCVTIMEO=100ms means thread wakes every 100ms to check _running; join(0.5) is enough.
        if self._sub_thread is not None:
            self._sub_thread.join(timeout=0.5)
            self._sub_thread = None
        if self._pub_sock is not None:
            self._pub_sock.close(linger=0)
            self._pub_sock = None
        if self._sub_sock is not None:
            self._sub_sock.close(linger=0)
            self._sub_sock = None
