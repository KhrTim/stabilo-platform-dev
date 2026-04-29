#pragma once
#include <stdint.h>
#include <stddef.h>
#include "cog.h"

#define PROTO_BUF_SIZE 256

/**
 * Outgoing frame builders.
 * All write a COBS-framed MessagePack message into dst.
 * Return bytes written (0 on error / overflow).
 */

/** Send on boot or after receiving 'hello'. */
size_t proto_send_mcu_ready(uint8_t *dst, size_t dst_len,
                            const char *fw_version, int64_t mcu_ts_us);

/** Stream CoG data at ~100 Hz. */
size_t proto_send_cog(uint8_t *dst, size_t dst_len,
                      const CogResult *cog, int64_t mcu_ts_us);

/** 1 Hz heartbeat + on-change state. */
size_t proto_send_state(uint8_t *dst, size_t dst_len,
                        const char *status, int64_t mcu_ts_us);

/** Reply to ping. */
size_t proto_send_pong(uint8_t *dst, size_t dst_len,
                       uint8_t seq, int64_t mcu_ts_us);

/**
 * Parse an incoming host-→-MCU frame.
 * Returns the kind string, or NULL on parse error.
 * Caller inspects kind and reads relevant fields from the MsgPack map.
 */
typedef enum {
    MSG_HELLO, MSG_PING, MSG_CMD, MSG_ESTOP,
    MSG_TARE, MSG_SET_LIMITS, MSG_UNKNOWN
} MsgKind;

typedef struct {
    MsgKind kind;
    uint8_t ping_seq;
    /* cmd fields */
    char    cmd_mode[16];   /* "target" / "hold" / "neutral" */
    float   target_x, target_y, pitch, roll, speed;
    uint8_t cmd_seq;
} ParsedMsg;

MsgKind proto_parse(const uint8_t *frame, size_t frame_len, ParsedMsg *out);
