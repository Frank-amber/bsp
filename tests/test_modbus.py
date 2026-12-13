import json
import pathlib
import unittest

from bsp_toolkit.modbus import (
    MockModbusSlave,
    ModbusError,
    RegisterDef,
    build_read_registers,
    build_write_multiple_registers,
    build_write_single_register,
    crc16_modbus,
    decode_register_map,
    parse_read_response,
    verify_frame,
)


class TestModbus(unittest.TestCase):
    def test_standard_crc16_vector(self):
        frame = build_read_registers(slave_id=1, start_addr=0x0000, count=10)
        self.assertEqual(frame.hex().upper(), "01030000000AC5CD")
        self.assertEqual(crc16_modbus(frame[:-2]), 0xCDC5)
        self.assertTrue(verify_frame(frame))

    def test_corrupted_frame_fails_verification(self):
        frame = bytearray(build_read_registers(1, 0, 4))
        frame[-1] ^= 0xFF
        self.assertFalse(verify_frame(bytes(frame)))

    def test_mock_slave_read_and_write(self):
        slave = MockModbusSlave(slave_id=1, registers={0x1000: 0x0001, 0x1001: 5000})
        req = build_read_registers(1, 0x1000, 2)
        resp = slave.handle_frame(req)
        self.assertIsNotNone(resp)
        sid, fn, words = parse_read_response(resp)
        self.assertEqual((sid, fn, words), (1, 0x03, [0x0001, 5000]))

        wreq = build_write_single_register(1, 0x1001, 4500)
        wresp = slave.handle_frame(wreq)
        self.assertEqual(wresp, wreq)
        self.assertEqual(slave.holding[0x1001], 4500)

        mreq = build_write_multiple_registers(1, 0x1002, [5400, 1234])
        mresp = slave.handle_frame(mreq)
        self.assertTrue(verify_frame(mresp))
        self.assertEqual(slave.holding[0x1002], 5400)
        self.assertEqual(slave.holding[0x1003], 1234)

    def test_decode_example_register_map(self):
        example_path = pathlib.Path(__file__).resolve().parents[1] / "examples" / "vfd_registers.json"
        raw = json.loads(example_path.read_text(encoding="utf-8"))
        defs = [RegisterDef(**r) for r in raw["registers"]]
        store = {4096: 0x0005, 4097: 5000, 4098: 5385, 4099: 1850, 4100: 0xFFCE}  # -5.0 C
        decoded = decode_register_map(defs, store)
        self.assertEqual(decoded["output_frequency"]["value"], 50.0)
        self.assertEqual(decoded["dc_bus_voltage"]["value"], 538.5)
        self.assertEqual(decoded["heatsink_temp"]["value"], -5.0)

    def test_invalid_slave_raises(self):
        with self.assertRaises(ModbusError):
            build_read_registers(slave_id=0, start_addr=0, count=1)


if __name__ == "__main__":
    unittest.main()
