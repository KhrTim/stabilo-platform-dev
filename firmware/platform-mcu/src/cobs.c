#include "cobs.h"
#include <string.h>

size_t cobs_encode(const uint8_t *src, size_t src_len, uint8_t *dst) {
    size_t out = 0;
    size_t code_idx = out++;   /* overhead byte placeholder */
    uint8_t code = 1;

    for (size_t i = 0; i < src_len; i++) {
        if (src[i] == 0x00) {
            dst[code_idx] = code;
            code_idx = out++;
            code = 1;
        } else {
            dst[out++] = src[i];
            code++;
            if (code == 0xFF) {
                dst[code_idx] = code;
                code_idx = out++;
                code = 1;
            }
        }
    }
    dst[code_idx] = code;
    dst[out++] = 0x00;  /* terminator */
    return out;
}

size_t cobs_decode(const uint8_t *src, size_t src_len, uint8_t *dst) {
    if (src_len == 0) return 0;

    /* Strip trailing terminator if present */
    size_t end = (src[src_len - 1] == 0x00) ? src_len - 1 : src_len;
    size_t out = 0;
    size_t i = 0;

    while (i < end) {
        uint8_t code = src[i];
        if (code == 0x00) return 0;  /* invalid */
        i++;
        for (uint8_t j = 1; j < code; j++) {
            if (i >= end) return 0;  /* truncated */
            dst[out++] = src[i++];
        }
        if (code < 0xFF && i < end) {
            dst[out++] = 0x00;
        }
    }
    return out;
}
