"""Hot-path client: ZMQ publish/subscribe + serialization."""
import time
import threading
import pytest
import msgpack
from stabilo_bus.hot import HotClient
from stabilo_bus.messages import CogMsg, StateMsg


def _wait(flag: threading.Event, timeout=2.0):
    assert flag.wait(timeout), "timed out waiting for message"


def test_publish_subscribe_roundtrip(zmq_proxy_ports):
    pub = HotClient(src="mcu-bridge")
    sub = HotClient(src="main-desktop")

    pub.connect_telemetry_publisher(zmq_proxy_ports["telem_in"])
    sub.connect_telemetry_subscriber(zmq_proxy_ports["telem_out"])

    received = []
    ready = threading.Event()

    def on_cog(msg):
        received.append(msg)
        ready.set()

    sub.subscribe("cog", on_cog)
    time.sleep(0.05)  # let subscription propagate through proxy

    cog = CogMsg.build(src="mcu-bridge", x=0.01, y=0.0,
                       weight_kg=72.0, sensors=[180.0]*4, tared=True)
    pub.publish("cog", cog)

    _wait(ready)
    assert received[0]["x"] == pytest.approx(0.01)
    assert received[0]["src"] == "mcu-bridge"

    pub.close()
    sub.close()


def test_messages_are_msgpack_encoded(zmq_proxy_ports):
    """Raw ZMQ frames should be msgpack, not JSON."""
    import zmq
    ctx = zmq.Context.instance()
    raw_sub = ctx.socket(zmq.SUB)
    raw_sub.connect(zmq_proxy_ports["telem_out"])
    raw_sub.setsockopt(zmq.SUBSCRIBE, b"cog")
    raw_sub.setsockopt(zmq.RCVTIMEO, 1000)

    pub = HotClient(src="mcu-bridge")
    pub.connect_telemetry_publisher(zmq_proxy_ports["telem_in"])
    time.sleep(0.05)

    cog = CogMsg.build(src="mcu-bridge", x=0.0, y=0.0,
                       weight_kg=70.0, sensors=[175.0]*4, tared=False)
    pub.publish("cog", cog)

    topic = raw_sub.recv()
    payload_bytes = raw_sub.recv()
    decoded = msgpack.unpackb(payload_bytes, raw=False)
    assert decoded["v"] == 1
    assert "ts" in decoded

    pub.close()
    raw_sub.close()


def test_subscribe_multiple_topics(zmq_proxy_ports):
    pub = HotClient(src="pose-tracker")
    sub = HotClient(src="main-desktop")
    pub.connect_telemetry_publisher(zmq_proxy_ports["telem_in"])
    sub.connect_telemetry_subscriber(zmq_proxy_ports["telem_out"])

    pose_ready = threading.Event()
    state_ready = threading.Event()

    sub.subscribe("pose", lambda m: pose_ready.set())
    sub.subscribe("state", lambda m: state_ready.set())
    time.sleep(0.05)

    pub.publish("pose", {"v": 1, "ts": 0, "src": "pose-tracker",
                          "backend": "yolo", "calib_hash": "abcd1234",
                          "frame_id": 1, "cam_ts": [0, 0], "kps": []})
    pub.publish("state", StateMsg.build(src="pose-tracker", status="ok", errors=[]))

    _wait(pose_ready)
    _wait(state_ready)

    pub.close()
    sub.close()


def test_publish_validates_envelope(zmq_proxy_ports):
    pub = HotClient(src="mcu-bridge")
    pub.connect_telemetry_publisher(zmq_proxy_ports["telem_in"])

    with pytest.raises(Exception):  # EnvelopeError or ValidationError
        pub.publish("cog", {"bad": "message"})  # no v/ts/src

    pub.close()


def test_close_is_idempotent(zmq_proxy_ports):
    client = HotClient(src="mock-cog")
    client.connect_telemetry_publisher(zmq_proxy_ports["telem_in"])
    client.close()
    client.close()  # should not raise
