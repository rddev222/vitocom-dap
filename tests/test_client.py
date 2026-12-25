"""Client tests against the fake Vitocom module (stdlib only)."""
from __future__ import annotations

import sys
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "custom_components" / "vitocom_dap"))
sys.path.insert(0, str(ROOT / "tools"))

import fake_vitocom  # noqa: E402
from dap import DapClient, POINTS, decode_value, read_signatures  # noqa: E402


class ClientTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import pytest_socket

        pytest_socket.enable_socket()
        cls.state = fake_vitocom.FakeState()
        cls.server = fake_vitocom.serve(0, cls.state)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.client = DapClient("127.0.0.1", self.port, timeout=10)

    def test_read_boiler_temperature(self):
        raw = self.client.read("0810", 2)
        self.assertEqual(decode_value(raw, POINTS["boiler_temp"]), 70)

    def test_read_missing_point(self):
        self.assertIsNone(self.client.read("F808", 8))

    def test_read_many_batches(self):
        sigs = read_signatures(slow=False)
        raw = self.client.read_many(sigs)
        self.assertGreater(len(raw), 20)
        self.assertEqual(decode_value(raw[("0810", 2)], POINTS["boiler_temp"]), 70)

    def test_write_and_read_back(self):
        ok = self.client.write("2306", 1, bytes([21]))
        self.assertTrue(ok)
        self.assertEqual(self.client.read("2306", 1), bytes([21]))
        self.assertIn(("2306", bytes([21])), self.state.writes)
        # restore
        self.client.write("2306", 1, bytes([20]))

    def test_write_date(self):
        ok = self.client.write("2309", 8, bytes.fromhex("2027011500000000"))
        self.assertTrue(ok)
        raw = self.client.read("2309", 8)
        self.assertEqual(decode_value(raw, POINTS["holiday_begin_m1"]), "2027-01-15")


if __name__ == "__main__":
    unittest.main()
