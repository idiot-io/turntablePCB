#include <inttypes.h>
#include <stdbool.h>
#include <stdint.h>
#include "driver/gpio.h"
#include "driver/uart.h"
#include "esp_check.h"
#include "esp_rom_sys.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "soc/gpio_struct.h"
#include "tinyusb.h"
#include "tusb.h"
#include "config.h"
#include "encoder.h"

/* Gray bits 9..0: SENSE_8,7,6,5,4,3,2,1,9,10. */
static const uint8_t sensor_gpio[SENSOR_COUNT] = {6, 7, 5, 8, 4, 9, 2, 11, 1, 12};
#define MIDI_UART UART_NUM_1
#define MIDI_TX_GPIO 10

enum { ITF_MIDI, ITF_MIDI_STREAMING, ITF_COUNT };
static const char *usb_strings[] = {
    (const char[]){0x09, 0x04}, "Turntable", "Gray-code turntable", "1", "MIDI"
};
static const uint8_t usb_config[] = {
    TUD_CONFIG_DESCRIPTOR(1, ITF_COUNT, 0, TUD_CONFIG_DESC_LEN + TUD_MIDI_DESC_LEN, 0, 100),
    TUD_MIDI_DESCRIPTOR(ITF_MIDI, 4, 1, 0x81, 64),
};

static void midi_init(void)
{
    const uart_config_t uart_config = {
        .baud_rate = 31250, .data_bits = UART_DATA_8_BITS,
        .parity = UART_PARITY_DISABLE, .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE, .source_clk = UART_SCLK_DEFAULT,
    };
    ESP_ERROR_CHECK(uart_driver_install(MIDI_UART, 256, 256, 0, NULL, 0));
    ESP_ERROR_CHECK(uart_param_config(MIDI_UART, &uart_config));
    ESP_ERROR_CHECK(uart_set_pin(MIDI_UART, MIDI_TX_GPIO, UART_PIN_NO_CHANGE,
                                 UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE));
    ESP_ERROR_CHECK(uart_set_line_inverse(MIDI_UART, UART_SIGNAL_TXD_INV));
    const tinyusb_config_t usb = {
        .device_descriptor = NULL,
        .string_descriptor = usb_strings,
        .string_descriptor_count = sizeof(usb_strings) / sizeof(usb_strings[0]),
        .external_phy = false,
        .configuration_descriptor = usb_config,
    };
    ESP_ERROR_CHECK(tinyusb_driver_install(&usb));
}

static void sensors_init(void)
{
    uint64_t mask = 0;
    for (unsigned i = 0; i < SENSOR_COUNT; ++i) mask |= 1ULL << sensor_gpio[i];
    const gpio_config_t cfg = {
        .pin_bit_mask = mask, .mode = GPIO_MODE_INPUT_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE, .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&cfg));
}

static void sensors_read(uint16_t samples[SENSOR_COUNT])
{
    uint32_t mask = 0;
    for (unsigned i = 0; i < SENSOR_COUNT; ++i) mask |= 1u << sensor_gpio[i];
    GPIO.out_w1ts = mask;
    GPIO.enable_w1ts = mask;
    esp_rom_delay_us(SENSOR_CHARGE_US);
    /* All ten pins are below GPIO32, so one register operation releases them. */
    GPIO.enable_w1tc = mask;
    int64_t start = esp_timer_get_time();
    uint32_t remaining = mask;
    while (remaining) {
        int64_t elapsed = esp_timer_get_time() - start;
        uint32_t fallen = remaining & ~GPIO.in;
        if (elapsed >= SENSOR_TIMEOUT_US) fallen = remaining;
        for (unsigned i = 0; i < SENSOR_COUNT; ++i) {
            uint32_t bit = 1u << sensor_gpio[i];
            if (fallen & bit) samples[i] = (uint16_t)(elapsed < SENSOR_TIMEOUT_US ? elapsed : SENSOR_TIMEOUT_US);
        }
        remaining &= ~fallen;
    }
}

static void make_messages(uint16_t position, uint8_t data[6])
{
    uint16_t value = position_to_midi(position);
    data[0] = 0xb0 | MIDI_CHANNEL;
    data[1] = MIDI_CC_MSB;
    data[2] = value >> 7;
    data[3] = data[0];
    data[4] = MIDI_CC_MSB + 32;
    data[5] = value & 0x7f;
}

void app_main(void)
{
    sensors_init();
    midi_init();
    encoder_t encoder;
    encoder_init(&encoder);
    uint16_t candidate = UINT16_MAX, stable = UINT16_MAX;
    uint16_t trs_sent = UINT16_MAX, usb_sent = UINT16_MAX;
    bool was_mounted = false;
    for (;;) {
        uint16_t samples[SENSOR_COUNT], position;
        sensors_read(samples);
        if (encoder_update(&encoder, samples, &position)) {
            if (position == candidate) stable = position;
            candidate = position;
        }
        bool mounted = tud_midi_mounted();
        if (!mounted || !was_mounted) usb_sent = UINT16_MAX;
        was_mounted = mounted;
        uint8_t packet[4];
        while (tud_midi_available()) {
            if (!tud_midi_packet_read(packet)) break;
        }
        if (stable != UINT16_MAX) {
            uint8_t msg[6];
            make_messages(stable, msg);
            if (stable != trs_sent && uart_write_bytes(MIDI_UART, msg, sizeof(msg)) == sizeof(msg)) {
                trs_sent = stable;
            }
            if (mounted && stable != usb_sent) {
                /* Two complete USB-MIDI event packets; retry both on congestion. */
                uint8_t a[4] = {0x0b, msg[0], msg[1], msg[2]};
                uint8_t b[4] = {0x0b, msg[3], msg[4], msg[5]};
                if (tud_midi_packet_write(a) && tud_midi_packet_write(b)) usb_sent = stable;
            }
        }
        vTaskDelay(pdMS_TO_TICKS(MIDI_INTERVAL_MS));
    }
}
