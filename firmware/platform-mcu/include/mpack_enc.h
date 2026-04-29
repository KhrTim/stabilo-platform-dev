/**
 * Minimal MessagePack encoder for MCU (no heap, no external dependencies).
 * Encodes directly into a caller-supplied buffer.
 *
 * Usage:
 *   uint8_t buf[256];
 *   MpackWriter w;
 *   mpack_init(&w, buf, sizeof(buf));
 *   mpack_map(&w, 5);
 *     mpack_str(&w, "kind");  mpack_str(&w, "cog");
 *     mpack_str(&w, "v");     mpack_uint(&w, 1);
 *     mpack_str(&w, "x");     mpack_float(&w, cog.x_m);
 *     ...
 *   size_t len = mpack_finish(&w);  // returns 0 on overflow
 */
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

typedef struct {
    uint8_t *buf;
    size_t   cap;
    size_t   pos;
    bool     overflow;
} MpackWriter;

static inline void mpack_init(MpackWriter *w, uint8_t *buf, size_t cap) {
    w->buf = buf; w->cap = cap; w->pos = 0; w->overflow = false;
}

static inline void _mpack_byte(MpackWriter *w, uint8_t b) {
    if (w->pos < w->cap) w->buf[w->pos++] = b;
    else w->overflow = true;
}

static inline void _mpack_bytes(MpackWriter *w, const uint8_t *data, size_t n) {
    if (w->pos + n <= w->cap) { memcpy(w->buf + w->pos, data, n); w->pos += n; }
    else w->overflow = true;
}

/* Map header */
static inline void mpack_map(MpackWriter *w, uint8_t n) {
    _mpack_byte(w, 0x80 | (n & 0x0F));  /* fixmap, n <= 15 */
}

/* fixstr (len <= 31) */
static inline void mpack_str(MpackWriter *w, const char *s) {
    size_t n = strlen(s);
    _mpack_byte(w, (uint8_t)(0xa0 | (n & 0x1F)));
    _mpack_bytes(w, (const uint8_t *)s, n);
}

/* uint8 / uint16 */
static inline void mpack_uint(MpackWriter *w, uint32_t v) {
    if (v <= 0x7F) { _mpack_byte(w, (uint8_t)v); }
    else if (v <= 0xFF) { _mpack_byte(w, 0xcc); _mpack_byte(w, (uint8_t)v); }
    else { _mpack_byte(w, 0xcd); _mpack_byte(w, (uint8_t)(v>>8)); _mpack_byte(w, (uint8_t)v); }
}

/* int64 (for timestamps) */
static inline void mpack_int64(MpackWriter *w, int64_t v) {
    _mpack_byte(w, 0xd3);
    for (int i = 7; i >= 0; i--) _mpack_byte(w, (uint8_t)(v >> (8*i)));
}

/* float32 */
static inline void mpack_float(MpackWriter *w, float v) {
    _mpack_byte(w, 0xca);
    uint8_t b[4]; memcpy(b, &v, 4);
    /* big-endian */
    _mpack_byte(w, b[3]); _mpack_byte(w, b[2]);
    _mpack_byte(w, b[1]); _mpack_byte(w, b[0]);
}

/* bool */
static inline void mpack_bool(MpackWriter *w, bool v) {
    _mpack_byte(w, v ? 0xc3 : 0xc2);
}

/* fixarray (n <= 15) */
static inline void mpack_array(MpackWriter *w, uint8_t n) {
    _mpack_byte(w, 0x90 | (n & 0x0F));
}

static inline size_t mpack_finish(MpackWriter *w) {
    return w->overflow ? 0 : w->pos;
}
