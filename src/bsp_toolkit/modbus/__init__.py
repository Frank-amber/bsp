"""Modbus RTU frame codec, CRC-16 verifier, register decoder, and mock slave."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


class ModbusError(ValueError):
    """Raised when a Modbus RTU frame is malformed or fails CRC verification."""


def crc16_modbus(data: bytes | bytearray) -> int:
    """Compute standard CRC-16/MODBUS (poly 0xA001, init 0xFFFF)."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


def append_crc(pdu_with_addr: bytes) -> bytes:
    """Append little-endian CRC-16/MODBUS to an address+PDU payload."""
    crc = crc16_modbus(pdu_with_addr)
    return pdu_with_addr + struct.pack("<H", crc)


def verify_frame(frame: bytes) -> bool:
    """Verify that a raw Modbus RTU frame has valid length and CRC-16."""
    if len(frame) < 4:
        return False
    expected = crc16_modbus(frame[:-2])
    actual = struct.unpack("<H", frame[-2:])[0]
    return expected == actual


def build_read_registers(
    slave_id: int,
    start_addr: int,
    count: int,
    function_code: int = 0x03,
) -> bytes:
    """Build a Read Holding (0x03) or Read Input (0x04) Registers RTU frame."""
    if not (1 <= slave_id <= 247):
        raise ModbusError(f"slave_id must be in 1..247, got {slave_id}")
    if function_code not in (0x03, 0x04):
        raise ModbusError(f"Unsupported read function code: 0x{function_code:02X}")
    if not (0 <= start_addr <= 0xFFFF):
        raise ModbusError(f"start_addr out of range: {start_addr}")
    if not (1 <= count <= 125):
        raise ModbusError(f"count must be in 1..125, got {count}")
    payload = struct.pack(">BBHH", slave_id, function_code, start_addr, count)
    return append_crc(payload)


def build_write_single_register(slave_id: int, addr: int, value: int) -> bytes:
    """Build a Write Single Register (0x06) RTU frame."""
    if not (1 <= slave_id <= 247):
        raise ModbusError(f"slave_id must be in 1..247, got {slave_id}")
    if not (0 <= addr <= 0xFFFF):
        raise ModbusError(f"addr out of range: {addr}")
    if not (0 <= value <= 0xFFFF):
        raise ModbusError(f"value must be uint16, got {value}")
    payload = struct.pack(">BBHH", slave_id, 0x06, addr, value)
    return append_crc(payload)


def build_write_multiple_registers(
    slave_id: int,
    start_addr: int,
    values: Sequence[int],
) -> bytes:
    """Build a Write Multiple Registers (0x10) RTU frame."""
    if not (1 <= slave_id <= 247):
        raise ModbusError(f"slave_id must be in 1..247, got {slave_id}")
    if not values or len(values) > 123:
        raise ModbusError(f"values length must be 1..123, got {len(values)}")
    for v in values:
        if not (0 <= v <= 0xFFFF):
            raise ModbusError(f"register value must be uint16, got {v}")
    byte_count = len(values) * 2
    header = struct.pack(">BBHHB", slave_id, 0x10, start_addr, len(values), byte_count)
    body = b"".join(struct.pack(">H", v) for v in values)
    return append_crc(header + body)


@dataclass(frozen=True)
class RegisterDef:
    """Typed register definition for industrial drive/inverter maps."""

    name: str
    address: int
    data_type: str = "uint16"  # uint16, int16, uint32, int32, float32
    scale: float = 1.0
    unit: str = ""
    description: str = ""

    @property
    def word_count(self) -> int:
        if self.data_type in ("uint16", "int16"):
            return 1
        if self.data_type in ("uint32", "int32", "float32"):
            return 2
        raise ModbusError(f"Unsupported data_type: {self.data_type}")

    def decode(self, raw_words: Sequence[int]) -> float | int:
        if len(raw_words) != self.word_count:
            raise ModbusError(
                f"Register '{self.name}' expects {self.word_count} word(s), got {len(raw_words)}"
            )
        raw_bytes = b"".join(struct.pack(">H", w & 0xFFFF) for w in raw_words)
        fmt_map = {
            "uint16": ">H",
            "int16": ">h",
            "uint32": ">I",
            "int32": ">i",
            "float32": ">f",
        }
        val = struct.unpack(fmt_map[self.data_type], raw_bytes)[0]
        if self.scale == 1.0 and self.data_type != "float32":
            return int(val)
        return round(float(val) * self.scale, 6)


class MockModbusSlave:
    """In-memory Modbus RTU slave simulator for offline firmware & HMI testing."""

    def __init__(self, slave_id: int = 1, registers: Optional[Dict[int, int]] = None) -> None:
        self.slave_id = slave_id
        self.holding: Dict[int, int] = dict(registers or {})

    def handle_frame(self, frame: bytes) -> Optional[bytes]:
        if not verify_frame(frame):
            raise ModbusError("Invalid CRC-16 in request frame")
        addr = frame[0]
        if addr != self.slave_id:
            return None
        func = frame[1]
        if func in (0x03, 0x04):
            start, count = struct.unpack(">HH", frame[2:6])
            words = [self.holding.get(start + i, 0) & 0xFFFF for i in range(count)]
            body = b"".join(struct.pack(">H", w) for w in words)
            return append_crc(struct.pack(">BBB", addr, func, len(body)) + body)
        if func == 0x06:
            reg_addr, value = struct.unpack(">HH", frame[2:6])
            self.holding[reg_addr] = value
            return frame  # Standard echo response
        if func == 0x10:
            start, count, byte_count = struct.unpack(">HHB", frame[2:7])
            if byte_count != count * 2:
                return append_crc(struct.pack(">BBB", addr, func | 0x80, 0x03))
            for i in range(count):
                val = struct.unpack(">H", frame[7 + i * 2 : 9 + i * 2])[0]
                self.holding[start + i] = val
            return append_crc(struct.pack(">BBHH", addr, func, start, count))
        # Illegal function exception (0x01)
        return append_crc(struct.pack(">BBB", addr, func | 0x80, 0x01))


def parse_read_response(frame: bytes) -> Tuple[int, int, List[int]]:
    """Parse a 0x03/0x04 response frame into (slave_id, func_code, register_values)."""
    if not verify_frame(frame):
        raise ModbusError("Invalid CRC-16 in response frame")
    slave_id, func = frame[0], frame[1]
    if func & 0x80:
        exc_code = frame[2]
        raise ModbusError(f"Modbus exception 0x{exc_code:02X} for function 0x{func & 0x7F:02X}")
    byte_count = frame[2]
    data = frame[3:-2]
    if len(data) != byte_count or byte_count % 2 != 0:
        raise ModbusError("Malformed response byte count")
    words = [struct.unpack(">H", data[i : i + 2])[0] for i in range(0, byte_count, 2)]
    return slave_id, func, words


def decode_register_map(
    defs: Iterable[RegisterDef],
    register_store: Dict[int, int],
) -> Dict[str, Dict[str, object]]:
    """Decode a collection of RegisterDef entries from an address->uint16 dictionary."""
    result: Dict[str, Dict[str, object]] = {}
    for reg in defs:
        words = [register_store.get(reg.address + i, 0) for i in range(reg.word_count)]
        result[reg.name] = {
            "address": f"0x{reg.address:04X}",
            "value": reg.decode(words),
            "unit": reg.unit,
            "description": reg.description,
        }
    return result
