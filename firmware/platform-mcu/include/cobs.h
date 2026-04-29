#pragma once
#include <stdint.h>
#include <stddef.h>

/* Maximum payload size before COBS overhead. */
#define COBS_MAX_PAYLOAD 254

/**
 * cobs_encode — encode src[src_len] into dst, append 0x00 terminator.
 * dst must be at least src_len + 2 bytes.
 * Returns number of bytes written (includes terminator).
 */
size_t cobs_encode(const uint8_t *src, size_t src_len, uint8_t *dst);

/**
 * cobs_decode — decode a COBS frame (with or without trailing 0x00).
 * dst must be at least src_len bytes.
 * Returns decoded length, or 0 on error.
 */
size_t cobs_decode(const uint8_t *src, size_t src_len, uint8_t *dst);
