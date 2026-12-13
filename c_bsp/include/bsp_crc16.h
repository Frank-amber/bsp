#ifndef BSP_CRC16_H
#define BSP_CRC16_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Compute CRC-16/MODBUS (polynomial 0xA001, initial value 0xFFFF). */
uint16_t bsp_crc16_modbus(const uint8_t *data, size_t len);

#ifdef __cplusplus
}
#endif

#endif /* BSP_CRC16_H */
