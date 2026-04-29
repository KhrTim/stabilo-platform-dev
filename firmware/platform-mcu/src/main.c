/**
 * Stabilo Platform MCU Firmware — ESP32-S3
 *
 * Build with ESP-IDF >= 5.1 or Arduino-ESP32 >= 3.0.
 * Flash via: idf.py -p /dev/ttyACM0 flash
 *
 * Pin assignments (adjust in platform_config.h or menuconfig):
 *   HX711 DAT/CLK: GPIO 4/5 (ch0 TL), 6/7 (ch1 TR), 8/9 (ch2 BL), 10/11 (ch3 BR)
 *   E-stop GPIO:   GPIO 0 (NC button, active-low, pulled-up)
 *   Motor PWM:     GPIO 12–15 (4 channels, servo/ESC)
 *   USB CDC:       built-in USB-OTG (no extra pins needed on ESP32-S3)
 */

#include <stdio.h>
#include <string.h>
#include <stdbool.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include "driver/ledc.h"
#include "esp_log.h"
#include "esp_timer.h"

#include "cobs.h"
#include "cog.h"
#include "protocol.h"

/* ── Configuration ───────────────────────────────────────────────────────── */

#define FW_VERSION          "0.1.0"
#define COG_SAMPLE_RATE_HZ  100
#define STATE_HZ            1
#define WATCHDOG_MS         250    /* MCU expects cmd within this period */
#define ESTOP_GPIO          GPIO_NUM_0

/* HX711 pin pairs: {DAT, CLK} for TL, TR, BL, BR */
static const int HX711_PINS[4][2] = {{4,5}, {6,7}, {8,9}, {10,11}};

/* Motor PWM channels (LEDC) */
#define MOTOR_PWM_FREQ_HZ   50
#define MOTOR_PWM_BITS      14
#define MOTOR_NEUTRAL_US    1500
#define MOTOR_MIN_US        1000
#define MOTOR_MAX_US        2000

static const ledc_channel_t MOTOR_CHANNELS[4] = {
    LEDC_CHANNEL_0, LEDC_CHANNEL_1, LEDC_CHANNEL_2, LEDC_CHANNEL_3
};
static const int MOTOR_GPIO[4] = {12, 13, 14, 15};

static const char *TAG = "stabilo-mcu";

/* ── Global state ────────────────────────────────────────────────────────── */

static volatile bool g_estop       = false;
static volatile bool g_watchdog_ok = true;
static TareOffsets   g_tare        = {0};
static char          g_status[16]  = "ok";
static int64_t       g_last_cmd_us = 0;

/* ── HX711 driver (bit-bang) ─────────────────────────────────────────────── */

static void hx711_init(int dat_pin, int clk_pin) {
    gpio_set_direction(dat_pin, GPIO_MODE_INPUT);
    gpio_set_direction(clk_pin, GPIO_MODE_OUTPUT);
    gpio_set_level(clk_pin, 0);
}

static int32_t hx711_read(int dat_pin, int clk_pin) {
    /* Wait for DAT to go low (conversion ready) — max ~100 ms at 10 SPS */
    int timeout = 0;
    while (gpio_get_level(dat_pin) && ++timeout < 100000) { esp_rom_delay_us(1); }
    if (timeout >= 100000) return 0;

    int32_t val = 0;
    for (int i = 0; i < 24; i++) {
        gpio_set_level(clk_pin, 1); esp_rom_delay_us(1);
        val = (val << 1) | gpio_get_level(dat_pin);
        gpio_set_level(clk_pin, 0); esp_rom_delay_us(1);
    }
    /* 25th pulse: gain=128 ch A */
    gpio_set_level(clk_pin, 1); esp_rom_delay_us(1);
    gpio_set_level(clk_pin, 0); esp_rom_delay_us(1);

    /* Sign extend 24-bit */
    if (val & 0x800000) val |= (int32_t)0xFF000000;
    return val;
}

/* Calibration: counts per kg (approximate, measure with known weight) */
#define HX711_COUNTS_PER_KG  22000.0f
#define HX711_ZERO_OFFSET    0

static float hx711_to_kg(int32_t raw) {
    return (float)(raw - HX711_ZERO_OFFSET) / HX711_COUNTS_PER_KG;
}

/* ── Motor control ───────────────────────────────────────────────────────── */

static void motors_init(void) {
    ledc_timer_config_t timer = {
        .speed_mode      = LEDC_LOW_SPEED_MODE,
        .timer_num       = LEDC_TIMER_0,
        .duty_resolution = MOTOR_PWM_BITS,
        .freq_hz         = MOTOR_PWM_FREQ_HZ,
        .clk_cfg         = LEDC_AUTO_CLK,
    };
    ledc_timer_config(&timer);

    for (int i = 0; i < 4; i++) {
        ledc_channel_config_t ch = {
            .speed_mode = LEDC_LOW_SPEED_MODE,
            .channel    = MOTOR_CHANNELS[i],
            .timer_sel  = LEDC_TIMER_0,
            .gpio_num   = MOTOR_GPIO[i],
            .duty       = 0,
            .hpoint     = 0,
        };
        ledc_channel_config(&ch);
    }
}

static void motor_set_us(int ch, int us) {
    /* Convert microseconds pulse-width to LEDC duty (period = 20ms) */
    if (us < MOTOR_MIN_US) us = MOTOR_MIN_US;
    if (us > MOTOR_MAX_US) us = MOTOR_MAX_US;
    uint32_t max_duty = (1 << MOTOR_PWM_BITS) - 1;
    uint32_t duty = (uint32_t)((float)us / 20000.0f * (float)max_duty);
    ledc_set_duty(LEDC_LOW_SPEED_MODE, MOTOR_CHANNELS[ch], duty);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, MOTOR_CHANNELS[ch]);
}

static void motors_neutral(void) {
    for (int i = 0; i < 4; i++) motor_set_us(i, MOTOR_NEUTRAL_US);
}

/* ── E-stop ISR ──────────────────────────────────────────────────────────── */

static void IRAM_ATTR estop_isr(void *arg) {
    g_estop = true;
    /* Cut motor PWM immediately in ISR */
    for (int i = 0; i < 4; i++) {
        ledc_set_duty(LEDC_LOW_SPEED_MODE, MOTOR_CHANNELS[i], 0);
        ledc_update_duty(LEDC_LOW_SPEED_MODE, MOTOR_CHANNELS[i]);
    }
}

/* ── USB CDC write ───────────────────────────────────────────────────────── */

static void usb_write(const uint8_t *data, size_t len) {
    /* ESP-IDF USB CDC: use tinyusb or esp_tinyusb component.
     * Simplified here — production code calls tud_cdc_write(). */
    fwrite(data, 1, len, stdout);
    fflush(stdout);
}

/* ── Main loop ───────────────────────────────────────────────────────────── */

void app_main(void) {
    ESP_LOGI(TAG, "Stabilo MCU fw=%s", FW_VERSION);

    /* HX711 init */
    for (int i = 0; i < 4; i++)
        hx711_init(HX711_PINS[i][0], HX711_PINS[i][1]);

    /* Motors */
    motors_init();
    motors_neutral();

    /* E-stop GPIO: NC button, active-low */
    gpio_config_t estop_cfg = {
        .pin_bit_mask = (1ULL << ESTOP_GPIO),
        .mode         = GPIO_MODE_INPUT,
        .pull_up_en   = GPIO_PULLUP_ENABLE,
        .intr_type    = GPIO_INTR_NEGEDGE,
    };
    gpio_config(&estop_cfg);
    gpio_install_isr_service(0);
    gpio_isr_handler_add(ESTOP_GPIO, estop_isr, NULL);

    /* Send mcu_ready */
    uint8_t tx_buf[PROTO_BUF_SIZE];
    size_t  tx_len;
    tx_len = proto_send_mcu_ready(tx_buf, sizeof(tx_buf), FW_VERSION,
                                  esp_timer_get_time());
    if (tx_len) usb_write(tx_buf, tx_len);

    /* Receive buffer */
    uint8_t rx_buf[PROTO_BUF_SIZE];
    size_t  rx_pos = 0;

    int64_t last_state_us = 0;
    int64_t last_cog_us   = 0;
    const int64_t cog_period_us   = 1000000LL / COG_SAMPLE_RATE_HZ;
    const int64_t state_period_us = 1000000LL / STATE_HZ;

    while (1) {
        int64_t now_us = esp_timer_get_time();

        /* ── Watchdog check ── */
        if (!g_estop && g_last_cmd_us > 0 &&
            (now_us - g_last_cmd_us) > (WATCHDOG_MS * 1000LL)) {
            motors_neutral();
            strcpy(g_status, "fault");
            ESP_LOGW(TAG, "Watchdog timeout — motors neutral");
        }

        /* ── E-stop state ── */
        if (g_estop) {
            strcpy(g_status, "estop");
            motors_neutral();
        }

        /* ── Read load cells & publish CoG ── */
        if (now_us - last_cog_us >= cog_period_us) {
            float raw[4];
            for (int i = 0; i < 4; i++)
                raw[i] = hx711_to_kg(hx711_read(HX711_PINS[i][0], HX711_PINS[i][1]));

            CogResult cog = cog_compute(raw[0], raw[1], raw[2], raw[3],
                                        g_tare.active ? &g_tare : NULL);
            if (cog.valid || g_tare.active) {
                tx_len = proto_send_cog(tx_buf, sizeof(tx_buf), &cog, now_us);
                if (tx_len) usb_write(tx_buf, tx_len);
            }
            last_cog_us = now_us;
        }

        /* ── State heartbeat ── */
        if (now_us - last_state_us >= state_period_us) {
            tx_len = proto_send_state(tx_buf, sizeof(tx_buf), g_status, now_us);
            if (tx_len) usb_write(tx_buf, tx_len);
            last_state_us = now_us;
        }

        /* ── Process incoming bytes (USB CDC) ── */
        /* Production: read from tud_cdc_read() in a CDC task.
         * Here we use a simplified polling pattern. */
        int c;
        while ((c = getchar()) != EOF) {
            if (c == 0x00) {
                /* End of COBS frame */
                if (rx_pos > 0) {
                    ParsedMsg msg = {0};
                    MsgKind kind = proto_parse(rx_buf, rx_pos + 1, &msg);
                    rx_pos = 0;
                    switch (kind) {
                    case MSG_HELLO:
                        tx_len = proto_send_mcu_ready(tx_buf, sizeof(tx_buf),
                                                      FW_VERSION, esp_timer_get_time());
                        if (tx_len) usb_write(tx_buf, tx_len);
                        break;
                    case MSG_PING:
                        tx_len = proto_send_pong(tx_buf, sizeof(tx_buf),
                                                 msg.ping_seq, esp_timer_get_time());
                        if (tx_len) usb_write(tx_buf, tx_len);
                        break;
                    case MSG_CMD:
                        if (!g_estop) {
                            /* Apply cmd to motors (stub: neutral mode only for now) */
                            if (strcmp(msg.cmd_mode, "neutral") == 0) {
                                motors_neutral();
                            }
                            g_last_cmd_us = esp_timer_get_time();
                            strcpy(g_status, "ok");
                        }
                        break;
                    case MSG_ESTOP:
                        g_estop = true;
                        motors_neutral();
                        strcpy(g_status, "estop");
                        ESP_LOGW(TAG, "Soft e-stop from bridge");
                        break;
                    case MSG_TARE:
                        for (int i = 0; i < 4; i++)
                            ((float*)&g_tare)[i] =
                                hx711_to_kg(hx711_read(HX711_PINS[i][0], HX711_PINS[i][1]));
                        g_tare.active = true;
                        ESP_LOGI(TAG, "Tare applied");
                        break;
                    default:
                        break;
                    }
                }
            } else {
                if (rx_pos < sizeof(rx_buf) - 1)
                    rx_buf[rx_pos++] = (uint8_t)c;
            }
        }

        vTaskDelay(pdMS_TO_TICKS(1));
    }
}
