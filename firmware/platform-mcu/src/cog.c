#include "cog.h"
#include <math.h>

void cog_tare(float raw_tl, float raw_tr, float raw_bl, float raw_br,
              TareOffsets *out) {
    out->tl = raw_tl;
    out->tr = raw_tr;
    out->bl = raw_bl;
    out->br = raw_br;
    out->active = true;
}

static float _clamp_pos(float v) { return v < 0.0f ? 0.0f : v; }

CogResult cog_compute(float raw_tl, float raw_tr, float raw_bl, float raw_br,
                      const TareOffsets *offsets) {
    CogResult r = {0};

    float tl = raw_tl, tr = raw_tr, bl = raw_bl, br = raw_br;

    if (offsets && offsets->active) {
        tl = _clamp_pos(tl - offsets->tl);
        tr = _clamp_pos(tr - offsets->tr);
        bl = _clamp_pos(bl - offsets->bl);
        br = _clamp_pos(br - offsets->br);
        r.tared = true;
    }

    r.sensors[0] = tl; r.sensors[1] = tr;
    r.sensors[2] = bl; r.sensors[3] = br;

    float total = tl + tr + bl + br;
    r.weight_kg = total;

    if (total < COG_MIN_WEIGHT_KG) {
        r.valid = false;
        return r;
    }

    /* CoG X: right side minus left side, normalised, scaled to half-width */
    float cog_x_mm = ((tr + br) - (tl + bl)) / total * PLATFORM_HALF_WIDTH_MM;
    /* CoG Y: front/top minus back/bottom                                   */
    float cog_y_mm = ((tl + tr) - (bl + br)) / total * PLATFORM_HALF_LENGTH_MM;

    r.x_m  = cog_x_mm * 0.001f;
    r.y_m  = cog_y_mm * 0.001f;
    r.z_m  = 0.0f;
    r.valid = true;
    return r;
}
