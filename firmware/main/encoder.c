#include "encoder.h"
#include "config.h"
#include <limits.h>

void encoder_init(encoder_t *encoder)
{
    *encoder = (encoder_t){0};
    for (unsigned i = 0; i < SENSOR_COUNT; ++i) {
        encoder->min[i] = UINT16_MAX;
    }
}

uint16_t gray_to_binary(uint16_t gray)
{
    uint16_t binary = 0;
    for (; gray; gray >>= 1) binary ^= gray;
    return binary;
}

uint16_t position_to_midi(uint16_t position)
{
    /* Endpoint-preserving scaling: 0..1023 -> 0..16383. */
    return (uint16_t)(((uint32_t)position * 16383u + 511u) / 1023u);
}

bool encoder_update(encoder_t *encoder, const uint16_t samples[SENSOR_COUNT],
                    uint16_t *position)
{
    bool ready = true;
    for (unsigned i = 0; i < SENSOR_COUNT; ++i) {
        uint16_t value = samples[i];
        if (value < encoder->min[i]) encoder->min[i] = value;
        if (value > encoder->max[i]) encoder->max[i] = value;
        if (encoder->max[i] - encoder->min[i] < SENSOR_MIN_SPAN_US) {
            ready = false;
            continue;
        }
        unsigned midpoint = (encoder->min[i] + encoder->max[i]) / 2;
        uint16_t mask = (uint16_t)(1u << (9 - i));
        if (value > midpoint + SENSOR_HYSTERESIS_US) encoder->bits |= mask;
        else if ((unsigned)value + SENSOR_HYSTERESIS_US < midpoint) encoder->bits &= ~mask;
    }
    if (!ready) return false;
    uint16_t gray = encoder->bits;
    if (!SENSOR_LONG_IS_ONE) gray ^= 0x3ff;
    *position = gray_to_binary(gray);
    return true;
}
