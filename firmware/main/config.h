#pragma once

/* Change these for the actual optical contrast and desired MIDI mapping. */
#define MIDI_CHANNEL 0             /* MIDI channel 1, zero-based */
#define MIDI_CC_MSB 1              /* CC 1 and CC 33 form one 14-bit value */
#define SENSOR_LONG_IS_ONE 1       /* invert if the wheel artwork requires it */
#define SENSOR_CHARGE_US 20
#define SENSOR_TIMEOUT_US 3000
#define SENSOR_MIN_SPAN_US 40      /* minimum observed contrast per sensor */
#define SENSOR_HYSTERESIS_US 5
#define MIDI_INTERVAL_MS 10
