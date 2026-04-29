"""COBS (Consistent Overhead Byte Stuffing) encode/decode."""
from __future__ import annotations


class FrameError(ValueError):
    """Raised on malformed COBS frame."""


def encode(data: bytes) -> bytes:
    """
    COBS-encode data and append 0x00 terminator.
    Output never contains 0x00 before the terminator.
    """
    output = bytearray()
    code_idx = 0          # index where the next overhead byte goes
    output.append(0x01)   # placeholder overhead
    code = 1

    for byte in data:
        if byte == 0x00:
            output[code_idx] = code
            code_idx = len(output)
            output.append(0x01)
            code = 1
        else:
            output.append(byte)
            code += 1
            if code == 0xFF:
                output[code_idx] = code
                code_idx = len(output)
                output.append(0x01)
                code = 1

    output[code_idx] = code
    output.append(0x00)
    return bytes(output)


def decode(frame: bytes) -> bytes:
    """
    COBS-decode a frame (with or without trailing 0x00 terminator).
    Raises FrameError on malformed input.
    """
    if not frame:
        raise FrameError("Empty frame")

    # Strip trailing terminator if present
    data = frame[:-1] if frame[-1] == 0x00 else frame

    if not data:
        raise FrameError("Frame contains only terminator")

    output = bytearray()
    i = 0
    while i < len(data):
        code = data[i]
        if code == 0x00:
            raise FrameError(f"Unexpected 0x00 at position {i}")
        i += 1
        for _ in range(code - 1):
            if i >= len(data):
                raise FrameError("Frame truncated")
            output.append(data[i])
            i += 1
        if code < 0xFF and i < len(data):
            output.append(0x00)

    return bytes(output)
