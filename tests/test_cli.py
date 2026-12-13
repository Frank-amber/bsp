import io
import json
import unittest
from contextlib import redirect_stdout

from bsp_toolkit.cli import main


class TestCLI(unittest.TestCase):
    def _run(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(argv)
        return code, json.loads(buf.getvalue())

    def test_modbus_read_and_verify(self):
        code, data = self._run(["modbus", "read", "--slave", "1", "--addr", "0", "--count", "10"])
        self.assertEqual(code, 0)
        self.assertEqual(data["hex"], "01 03 00 00 00 0A C5 CD")

        vcode, vdata = self._run(["modbus", "verify", data["hex"]])
        self.assertEqual(vcode, 0)
        self.assertTrue(vdata["valid"])

    def test_thermal_cli(self):
        code, data = self._run(["thermal", "solve", "--i-rms", "14", "--v-bus", "540"])
        self.assertEqual(code, 0)
        self.assertTrue(data["within_limits"])

    def test_dfm_cli(self):
        code, data = self._run(["dfm", "oring", "--cord", "2.5", "--depth", "1.95", "--width", "3.4"])
        self.assertEqual(code, 0)
        self.assertTrue(data["overall_pass"])


if __name__ == "__main__":
    unittest.main()
