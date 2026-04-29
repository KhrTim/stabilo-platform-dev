#pragma once
#include <stdint.h>
#include <stdbool.h>

/**
 * Platform geometry (mm from centre to each sensor corner).
 * Adjust to match physical hardware.
 */
#define PLATFORM_HALF_WIDTH_MM   200.0f
#define PLATFORM_HALF_LENGTH_MM  200.0f

/** Minimum total weight (kg) before CoG is considered valid. */
#define COG_MIN_WEIGHT_KG        2.0f

typedef struct {
    float x_m;          /* metres, +right  */
    float y_m;          /* metres, +front  */
    float z_m;          /* reserved, 0     */
    float weight_kg;
    float sensors[4];   /* [tl, tr, bl, br] after tare, kg */
    bool  tared;
    bool  valid;        /* false if weight < COG_MIN_WEIGHT_KG */
} CogResult;

typedef struct {
    float tl, tr, bl, br;  /* tare offsets in kg */
    bool  active;
} TareOffsets;

/** Zero the tare offsets using current raw readings. */
void cog_tare(float raw_tl, float raw_tr, float raw_bl, float raw_br,
              TareOffsets *out);

/**
 * Compute CoG from raw load-cell readings (kg).
 * offsets may be NULL (no tare correction applied).
 */
CogResult cog_compute(float raw_tl, float raw_tr, float raw_bl, float raw_br,
                      const TareOffsets *offsets);
