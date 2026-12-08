# ESP32-S3 turntable firmware

Fresh ESP-IDF firmware for the diagonal direct-RC board, not older board
revisions. It reads all ten sensors in parallel, converts their Gray code to
an absolute position, and sends the same position on native USB MIDI and the
inverted GPIO10 TRS MIDI output.

## Build and flash

Install ESP-IDF 5.2–5.4 and its prerequisites, activate its environment, then:

```sh
cd firmware
idf.py set-target esp32s3
idf.py build
idf.py -p YOUR_SERIAL_PORT flash
```

The component manager downloads `esp_tinyusb` 1.x on the first build. USB
becomes a MIDI device while the application runs, not a serial console; for
reflashing, enter the ESP32-S3 ROM download mode if needed. IDF diagnostic
logs use the default UART console, not the USB MIDI interface.

## Bring-up and calibration

On **every boot**, slowly turn the wheel at least one complete revolution.
Each sensor must observe both surfaces with at least `SENSOR_MIN_SPAN_US`
difference in decay time before any position is sent. The measured minimum
and maximum remain in RAM and continue to update; there is no saved
calibration. No status indicator is provided. If an input never sees enough
contrast, output remains disabled.

The charge time, timeout, minimum span, hysteresis, and optical polarity are
initial guesses in `main/config.h`, not measured values. Verify the actual
decay times and contrast for every channel on the assembled board; readings
clipped at the timeout, noise, changing illumination, wheel alignment, or
interrupts during sampling can compromise calibration. Increase the timeout
if appropriate and reset to recalibrate after changing conditions. The
per-channel thresholds are derived from observed extrema; a brief outlier
can distort them until reboot. There is no fault detection after calibration.
Confirm bit polarity, zero and direction against known wheel positions; set
`SENSOR_LONG_IS_ONE` as needed. Two matching consecutive decoded samples are
required before reporting a change, but this is not a guarantee against
invalid readings while moving.

GPIO3 is a boot strap pin and is not used. See the root README for the
mechanical and electrical checks required before using the board.

## MIDI

The default is channel 1, CC 1 (MSB) and CC 33 (LSB), in that order. Change
`MIDI_CHANNEL` (0–15) or `MIDI_CC_MSB` (0–31) in `main/config.h`, then
rebuild. Both ports send on a change, at most once per 10 ms; USB also sends
the current position after connecting. The 1024 physical positions are
scaled to 0–16383 inclusive, so this is 14-bit MIDI encoding, **not 14-bit
sensor resolution**. The 14-bit CC pair must be supported by the receiver.
The angular zero and direction are those of the wheel artwork, not a
user-adjustable offset.

## Host-side logic test

```sh
cc -std=c11 -Wall -Wextra -Werror -Ifirmware/main \
  firmware/main/encoder.c firmware/tests/test_encoder.c -o /tmp/turntable-test
/tmp/turntable-test
```

Run that command from the repository root. It tests decoding, scaling, and
basic calibration, not timing, USB, UART, or the physical hardware.
