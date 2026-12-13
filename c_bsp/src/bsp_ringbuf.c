#include "bsp_ringbuf.h"

bool bsp_ringbuf_init(bsp_ringbuf_t *rb, uint8_t *storage, size_t capacity_pow2) {
    if (!rb || !storage || capacity_pow2 < 2U) {
        return false;
    }
    if ((capacity_pow2 & (capacity_pow2 - 1U)) != 0U) {
        return false;
    }
    rb->buf = storage;
    rb->mask = capacity_pow2 - 1U;
    rb->head = 0U;
    rb->tail = 0U;
    return true;
}

size_t bsp_ringbuf_count(const bsp_ringbuf_t *rb) {
    return rb ? (rb->head - rb->tail) : 0U;
}

size_t bsp_ringbuf_free(const bsp_ringbuf_t *rb) {
    if (!rb) {
        return 0U;
    }
    return (rb->mask + 1U) - (rb->head - rb->tail);
}

bool bsp_ringbuf_push(bsp_ringbuf_t *rb, uint8_t byte) {
    if (!rb || bsp_ringbuf_free(rb) == 0U) {
        return false;
    }
    rb->buf[rb->head & rb->mask] = byte;
    rb->head++;
    return true;
}

bool bsp_ringbuf_pop(bsp_ringbuf_t *rb, uint8_t *out_byte) {
    if (!rb || !out_byte || bsp_ringbuf_count(rb) == 0U) {
        return false;
    }
    *out_byte = rb->buf[rb->tail & rb->mask];
    rb->tail++;
    return true;
}

size_t bsp_ringbuf_write(bsp_ringbuf_t *rb, const uint8_t *data, size_t len) {
    size_t written = 0U;
    if (!rb || !data) {
        return 0U;
    }
    while (written < len && bsp_ringbuf_push(rb, data[written])) {
        written++;
    }
    return written;
}

size_t bsp_ringbuf_read(bsp_ringbuf_t *rb, uint8_t *out, size_t len) {
    size_t n = 0U;
    if (!rb || !out) {
        return 0U;
    }
    while (n < len && bsp_ringbuf_pop(rb, &out[n])) {
        n++;
    }
    return n;
}
