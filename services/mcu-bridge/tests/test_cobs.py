"""COBS encode/decode tests."""
import pytest
from mcu_bridge.cobs import encode, decode, FrameError

# ── encode ───────────────────────────────────────────────────────────────────

def test_encode_empty():
    assert encode(b"") == b"\x01\x00"

def test_encode_no_zeros():
    # [0x11, 0x22, 0x33] → [0x04, 0x11, 0x22, 0x33, 0x00]
    result = encode(bytes([0x11, 0x22, 0x33]))
    assert result[-1] == 0x00  # terminator
    assert result[0] == 0x04   # overhead byte = len+1

def test_encode_single_zero():
    # [0x00] → [0x01, 0x01, 0x00]
    result = encode(bytes([0x00]))
    assert result == bytes([0x01, 0x01, 0x00])

def test_encode_leading_zero():
    result = encode(bytes([0x00, 0x11]))
    assert result[-1] == 0x00

def test_encode_all_zeros():
    result = encode(bytes([0x00, 0x00, 0x00]))
    assert result[-1] == 0x00
    assert 0x00 not in result[:-1]  # no zeros before terminator

def test_encode_no_internal_zeros():
    """Encoded output (excluding terminator) must contain no 0x00 bytes."""
    for data in [b"hello", bytes(range(1, 50)), bytes([0x00] * 10)]:
        encoded = encode(data)
        assert 0x00 not in encoded[:-1]

def test_roundtrip_arbitrary():
    import os
    for _ in range(20):
        data = os.urandom(50)
        assert decode(encode(data)) == data

def test_roundtrip_all_byte_values():
    data = bytes(range(256))
    assert decode(encode(data)) == data

# ── decode ───────────────────────────────────────────────────────────────────

def test_decode_empty_frame():
    # Minimal valid COBS: [0x01, 0x00]
    assert decode(bytes([0x01, 0x00])) == b""

def test_decode_strips_terminator():
    encoded = encode(b"abc")
    assert decode(encoded) == b"abc"

def test_decode_without_terminator():
    # decode should work if caller already stripped terminator
    encoded = encode(b"test")
    assert decode(encoded[:-1]) == b"test"

def test_decode_raises_on_zero_overhead():
    with pytest.raises(FrameError):
        decode(bytes([0x00, 0x00]))  # overhead byte is 0 — invalid

def test_decode_raises_on_empty():
    with pytest.raises(FrameError):
        decode(b"")
