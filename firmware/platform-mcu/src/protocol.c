#include "protocol.h"
#include "cobs.h"
#include "mpack_enc.h"
#include <string.h>

#define SRC_MCU "mcu"
#define PROTO_V  1

/* ── Helpers ─────────────────────────────────────────────────────────────── */

static size_t _finish_and_encode(MpackWriter *w, uint8_t *dst, size_t dst_len) {
    size_t payload_len = mpack_finish(w);
    if (payload_len == 0) return 0;
    /* w->buf is a local scratch buf; COBS-encode into dst */
    return cobs_encode(w->buf, payload_len, dst);
}

/* ── Outgoing builders ───────────────────────────────────────────────────── */

size_t proto_send_mcu_ready(uint8_t *dst, size_t dst_len,
                            const char *fw_version, int64_t mcu_ts_us) {
    uint8_t scratch[PROTO_BUF_SIZE];
    MpackWriter w;
    mpack_init(&w, scratch, sizeof(scratch));
    mpack_map(&w, 5);
      mpack_str(&w, "kind");       mpack_str(&w, "mcu_ready");
      mpack_str(&w, "v");          mpack_uint(&w, PROTO_V);
      mpack_str(&w, "ts");         mpack_int64(&w, mcu_ts_us);
      mpack_str(&w, "src");        mpack_str(&w, SRC_MCU);
      mpack_str(&w, "fw_version"); mpack_str(&w, fw_version);
    return _finish_and_encode(&w, dst, dst_len);
}

size_t proto_send_cog(uint8_t *dst, size_t dst_len,
                      const CogResult *cog, int64_t mcu_ts_us) {
    uint8_t scratch[PROTO_BUF_SIZE];
    MpackWriter w;
    mpack_init(&w, scratch, sizeof(scratch));
    mpack_map(&w, 10);
      mpack_str(&w, "kind");      mpack_str(&w, "cog");
      mpack_str(&w, "v");         mpack_uint(&w, PROTO_V);
      mpack_str(&w, "ts");        mpack_int64(&w, mcu_ts_us);
      mpack_str(&w, "src");       mpack_str(&w, SRC_MCU);
      mpack_str(&w, "x");         mpack_float(&w, cog->x_m);
      mpack_str(&w, "y");         mpack_float(&w, cog->y_m);
      mpack_str(&w, "z");         mpack_float(&w, cog->z_m);
      mpack_str(&w, "weight_kg"); mpack_float(&w, cog->weight_kg);
      mpack_str(&w, "sensors");
        mpack_array(&w, 4);
        for (int i = 0; i < 4; i++) mpack_float(&w, cog->sensors[i]);
      mpack_str(&w, "tared");     mpack_bool(&w, cog->tared);
    return _finish_and_encode(&w, dst, dst_len);
}

size_t proto_send_state(uint8_t *dst, size_t dst_len,
                        const char *status, int64_t mcu_ts_us) {
    uint8_t scratch[PROTO_BUF_SIZE];
    MpackWriter w;
    mpack_init(&w, scratch, sizeof(scratch));
    mpack_map(&w, 5);
      mpack_str(&w, "kind");   mpack_str(&w, "state");
      mpack_str(&w, "v");      mpack_uint(&w, PROTO_V);
      mpack_str(&w, "ts");     mpack_int64(&w, mcu_ts_us);
      mpack_str(&w, "src");    mpack_str(&w, SRC_MCU);
      mpack_str(&w, "status"); mpack_str(&w, status);
    return _finish_and_encode(&w, dst, dst_len);
}

size_t proto_send_pong(uint8_t *dst, size_t dst_len,
                       uint8_t seq, int64_t mcu_ts_us) {
    uint8_t scratch[PROTO_BUF_SIZE];
    MpackWriter w;
    mpack_init(&w, scratch, sizeof(scratch));
    mpack_map(&w, 5);
      mpack_str(&w, "kind"); mpack_str(&w, "pong");
      mpack_str(&w, "v");    mpack_uint(&w, PROTO_V);
      mpack_str(&w, "ts");   mpack_int64(&w, mcu_ts_us);
      mpack_str(&w, "src");  mpack_str(&w, SRC_MCU);
      mpack_str(&w, "seq");  mpack_uint(&w, seq);
    return _finish_and_encode(&w, dst, dst_len);
}

/* ── Incoming parser (minimal — extracts kind only) ─────────────────────── */

MsgKind proto_parse(const uint8_t *frame, size_t frame_len, ParsedMsg *out) {
    /*
     * Minimal parser: COBS-decode, then scan for the "kind" fixstr key.
     * A full MessagePack parser is overkill on MCU — we only need the kind
     * and a few numeric fields. Production firmware should use a proper
     * streaming MsgPack decoder (e.g. mpack-c).
     *
     * For now, locate the "kind" key by linear search and extract its value.
     */
    uint8_t decoded[PROTO_BUF_SIZE];
    size_t  dlen = cobs_decode(frame, frame_len, decoded);
    if (dlen == 0) return MSG_UNKNOWN;

    memset(out, 0, sizeof(*out));
    out->speed = 0.5f;  /* safe default for cmd */

    /* Scan for fixstr "kind" (0xa4 'k' 'i' 'n' 'd') */
    const uint8_t kind_key[] = {0xa4, 'k', 'i', 'n', 'd'};
    for (size_t i = 0; i + sizeof(kind_key) + 1 < dlen; i++) {
        if (memcmp(&decoded[i], kind_key, sizeof(kind_key)) != 0) continue;
        /* Next byte is the value: fixstr header */
        size_t vi = i + sizeof(kind_key);
        uint8_t vhdr = decoded[vi];
        if ((vhdr & 0xe0) != 0xa0) continue;
        uint8_t vlen = vhdr & 0x1f;
        if (vi + 1 + vlen > dlen) continue;
        char kind[32] = {0};
        if (vlen >= sizeof(kind)) continue;
        memcpy(kind, &decoded[vi + 1], vlen);
        kind[vlen] = '\0';

        if (strcmp(kind, "hello")      == 0) return out->kind = MSG_HELLO;
        if (strcmp(kind, "ping")       == 0) {
            /* Extract seq */
            const uint8_t seq_key[] = {0xa3, 's', 'e', 'q'};
            for (size_t j = 0; j + sizeof(seq_key) + 1 < dlen; j++) {
                if (memcmp(&decoded[j], seq_key, sizeof(seq_key)) != 0) continue;
                out->ping_seq = decoded[j + sizeof(seq_key)] & 0x7F;
                break;
            }
            return out->kind = MSG_PING;
        }
        if (strcmp(kind, "cmd")        == 0) return out->kind = MSG_CMD;
        if (strcmp(kind, "estop")      == 0) return out->kind = MSG_ESTOP;
        if (strcmp(kind, "tare")       == 0) return out->kind = MSG_TARE;
        if (strcmp(kind, "set_limits") == 0) return out->kind = MSG_SET_LIMITS;
        return MSG_UNKNOWN;
    }
    return MSG_UNKNOWN;
}
