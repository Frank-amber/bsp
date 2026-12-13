#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "bsp_crc16.h"
#include "bsp_pid.h"
#include "bsp_ringbuf.h"

static void test_ringbuf(void) {
    uint8_t storage[8];
    bsp_ringbuf_t rb;
    assert(!bsp_ringbuf_init(&rb, storage, 6)); /* Must be power of 2 */
    assert(bsp_ringbuf_init(&rb, storage, 8));
    assert(bsp_ringbuf_count(&rb) == 0);
    assert(bsp_ringbuf_free(&rb) == 8);

    const uint8_t msg[5] = {1, 2, 3, 4, 5};
    assert(bsp_ringbuf_write(&rb, msg, 5) == 5);
    assert(bsp_ringbuf_count(&rb) == 5);

    uint8_t out[5] = {0};
    assert(bsp_ringbuf_read(&rb, out, 3) == 3);
    assert(out[0] == 1 && out[1] == 2 && out[2] == 3);

    /* Wrap-around write */
    const uint8_t msg2[6] = {10, 20, 30, 40, 50, 60};
    assert(bsp_ringbuf_write(&rb, msg2, 6) == 6);
    assert(bsp_ringbuf_count(&rb) == 8);
    assert(!bsp_ringbuf_push(&rb, 99)); /* Full */

    uint8_t drained[8] = {0};
    assert(bsp_ringbuf_read(&rb, drained, 8) == 8);
    const uint8_t expected[8] = {4, 5, 10, 20, 30, 40, 50, 60};
    assert(memcmp(drained, expected, 8) == 0);
    assert(bsp_ringbuf_count(&rb) == 0);
}

static void test_crc16(void) {
    const uint8_t req[6] = {0x01, 0x03, 0x00, 0x00, 0x00, 0x0A};
    uint16_t crc = bsp_crc16_modbus(req, sizeof(req));
    /* Standard Modbus RTU test vector: low byte 0xC5, high byte 0xCD => 0xCDC5 */
    assert(crc == 0xCDC5U);
}

static void test_pid(void) {
    bsp_pid_t pid;
    bsp_pid_init(&pid, 2.0f, 1.0f, 0.1f, -10.0f, 10.0f, 0.5f);

    float plant = 0.0f;
    for (int i = 0; i < 200; ++i) {
        float u = bsp_pid_step(&pid, 5.0f, plant, 0.05f);
        assert(u >= -10.0f && u <= 10.0f);
        plant += 0.05f * (u - 0.5f * plant);
    }
    assert(fabsf(plant - 5.0f) < 0.05f);
}

int main(void) {
    test_ringbuf();
    test_crc16();
    test_pid();
    printf("All C99 BSP unit tests passed.\n");
    return 0;
}
