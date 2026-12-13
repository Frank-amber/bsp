#ifndef BSP_RINGBUF_H
#define BSP_RINGBUF_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Single-producer, single-consumer lock-free byte ring buffer.
 * Capacity must be a power of two (at least 2).
 */
typedef struct {
    uint8_t *buf;
    size_t mask;
    volatile size_t head;
    volatile size_t tail;
} bsp_ringbuf_t;

bool bsp_ringbuf_init(bsp_ringbuf_t *rb, uint8_t *storage, size_t capacity_pow2);
size_t bsp_ringbuf_count(const bsp_ringbuf_t *rb);
size_t bsp_ringbuf_free(const bsp_ringbuf_t *rb);
bool bsp_ringbuf_push(bsp_ringbuf_t *rb, uint8_t byte);
bool bsp_ringbuf_pop(bsp_ringbuf_t *rb, uint8_t *out_byte);
size_t bsp_ringbuf_write(bsp_ringbuf_t *rb, const uint8_t *data, size_t len);
size_t bsp_ringbuf_read(bsp_ringbuf_t *rb, uint8_t *out, size_t len);

#ifdef __cplusplus
}
#endif

#endif /* BSP_RINGBUF_H */
