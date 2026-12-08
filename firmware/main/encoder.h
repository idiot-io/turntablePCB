#pragma once
#include <stdbool.h>
#include <stdint.h>

#define SENSOR_COUNT 10

typedef struct {
    uint16_t min[SENSOR_COUNT];
    uint16_t max[SENSOR_COUNT];
    uint16_t bits;
} encoder_t;

void encoder_init(encoder_t *encoder);
bool encoder_update(encoder_t *encoder, const uint16_t samples[SENSOR_COUNT],
                    uint16_t *position);
uint16_t gray_to_binary(uint16_t gray);
uint16_t position_to_midi(uint16_t position);
