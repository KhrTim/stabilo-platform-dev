from __future__ import annotations
import threading
import time
import zmq
import pytest


@pytest.fixture(scope="session")
def zmq_ctx():
    ctx = zmq.Context()
    yield ctx
    ctx.destroy(linger=0)


@pytest.fixture(scope="session")
def zmq_proxy_ports(zmq_ctx):
    """Single long-lived XPUB/XSUB proxy for all tests in the session."""
    telem_in = "tcp://127.0.0.1:15550"
    telem_out = "tcp://127.0.0.1:15551"

    xsub = zmq_ctx.socket(zmq.XSUB)
    xsub.bind(telem_in)
    xpub = zmq_ctx.socket(zmq.XPUB)
    xpub.bind(telem_out)

    # Control pair to stop the steerable proxy cleanly at teardown.
    ctrl_pub = zmq_ctx.socket(zmq.PUB)
    ctrl_sub = zmq_ctx.socket(zmq.SUB)
    ctrl_pub.bind("inproc://proxy-ctrl")
    ctrl_sub.connect("inproc://proxy-ctrl")
    ctrl_sub.setsockopt(zmq.SUBSCRIBE, b"")
    time.sleep(0.02)

    def run():
        try:
            zmq.proxy_steerable(xsub, xpub, None, ctrl_sub)
        except zmq.ZMQError:
            pass

    t = threading.Thread(target=run, daemon=True)
    t.start()
    time.sleep(0.05)

    yield {"telem_in": telem_in, "telem_out": telem_out}

    ctrl_pub.send(b"TERMINATE")
    t.join(timeout=1.0)
    ctrl_pub.close(linger=0)
    ctrl_sub.close(linger=0)
    xsub.close(linger=0)
    xpub.close(linger=0)
