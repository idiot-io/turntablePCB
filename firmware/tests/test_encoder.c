#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include "../main/config.h"
#include "../main/encoder.h"

int main(void)
{
    for (uint16_t n = 0; n < 1024; ++n) {
        assert(gray_to_binary(n ^ (n >> 1)) == n);
        if (n) assert(position_to_midi(n) > position_to_midi(n - 1));
    }
    assert(position_to_midi(0) == 0);
    assert(position_to_midi(1023) == 16383);

    encoder_t encoder;
    encoder_init(&encoder);
    uint16_t samples[SENSOR_COUNT], position;
    for (int i = 0; i < SENSOR_COUNT; ++i) samples[i] = 10;
    assert(!encoder_update(&encoder, samples, &position));
    for (int i = 0; i < SENSOR_COUNT - 1; ++i) samples[i] = 100;
    assert(!encoder_update(&encoder, samples, &position));
    samples[SENSOR_COUNT - 1] = 100;
    assert(encoder_update(&encoder, samples, &position));
    assert(position == gray_to_binary(SENSOR_LONG_IS_ONE ? 1023 : 0));
    for (int i = 0; i < SENSOR_COUNT; ++i) samples[i] = 10;
    assert(encoder_update(&encoder, samples, &position));
    assert(position == gray_to_binary(SENSOR_LONG_IS_ONE ? 0 : 1023));
    puts("encoder tests passed");
    return 0;
}
