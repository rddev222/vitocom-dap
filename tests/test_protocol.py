"""Unit tests for the DAP over HTTP protocol layer (no Home Assistant needed)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "vitocom_dap"))

from dap import decode, points, protocol as P  # noqa: E402


class ProtocolTest(unittest.TestCase):
    def test_rda_read_frame(self):
        self.assertEqual(
            P.rda_read("0810", 2),
            [0x10, 0x0A, 0x01, 0x01, 0x01, 0x05, 0x00, 0x01, 0x08, 0x10, 0x02],
        )

    def test_rda_write_frame(self):
        self.assertEqual(
            P.rda_write("2306", 1, bytes([20])),
            [0x10, 0x0A, 0x01, 0x01, 0x01, 0x06, 0x00, 0x02, 0x23, 0x06, 0x01, 0x14],
        )

    def test_build_single_packet(self):
        hexstr = P.build_request([P.rda_read("0810", 2)], reqid=1)
        self.assertEqual(hexstr, "01 00 01 00 00 00 01 0B 10 0A 01 01 01 05 00 01 08 10 02")

    def test_build_batch(self):
        pkts = [P.rda_read("0810", 2), P.rda_read("0804", 2), P.rda_read("5525", 2)]
        head = P.build_request(pkts, reqid=2).split()
        self.assertEqual(head[:8], ["01", "00", "02", "00", "00", "00", "03", "0B"])
        body = bytes.fromhex("".join(head[8:]))
        self.assertEqual(body[:11], bytes(pkts[0]))
        self.assertEqual(body[11], 11)
        self.assertEqual(body[12:23], bytes(pkts[1]))
        self.assertEqual(body[23], 11)
        self.assertEqual(body[24:35], bytes(pkts[2]))

    def test_parse_response_single(self):
        resp = "01000100003c010d108a010101070101081002f802"
        out = P.parse_response(resp)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0], bytes.fromhex("108a010101070101081002f802"))

    def test_parse_response_batch(self):
        p1 = bytes.fromhex("108a010101070101081002f802")
        p2 = bytes.fromhex("108a010101070101080402f501")
        p3 = bytes.fromhex("108a01010106010155dd0125")
        body = p1 + bytes([len(p2)]) + p2 + bytes([len(p3)]) + p3
        header = bytes([1, 0, 1, 0, 0, 0, 3, len(p1)])
        self.assertEqual(P.parse_response((header + body).hex()), [p1, p2, p3])

    def test_parse_packet_value(self):
        status, value = P.parse_packet(bytes.fromhex("108a010101070101081002f802"))
        self.assertEqual(status, P.STATUS_OK)
        self.assertEqual(value, bytes.fromhex("f802"))

    def test_parse_packet_no_datapoint(self):
        status, value = P.parse_packet(bytes.fromhex("108a010101060301f8080101"))
        self.assertEqual(status, P.STATUS_NO_DATAPOINT)
        self.assertIsNone(value)

    def test_write_ack(self):
        self.assertTrue(P.parse_write_ack(bytes.fromhex("108a010101060102230601")))
        self.assertFalse(P.parse_write_ack(bytes.fromhex("108a010101060103230601")))

    def test_extract_doh_response_from_html(self):
        page = (
            "<html><body><pre>DOH-REQ:0100...\n"
            "DOH-RESP:01000100003c010c108a01010106010123060114\n</pre></body></html>"
        )
        self.assertEqual(P.extract_doh_response(page), "01000100003c010c108a01010106010123060114")
        self.assertTrue(P.page_is_invalid("<p>Invalid DAP over HTTP</p>"))
        self.assertIsNone(P.extract_doh_response("<p>nothing</p>"))


class DecodeTest(unittest.TestCase):
    def test_temperature(self):
        self.assertEqual(decode.decode_value(bytes.fromhex("bc02"), points.POINTS["boiler_temp"]), 70)

    def test_temperature_fraction(self):
        self.assertEqual(decode.decode_value(bytes.fromhex("e601"), points.POINTS["dhw_temp"]), 48.6)

    def test_bit(self):
        spec = points.POINTS["burner_flame"]
        self.assertTrue(decode.decode_value(bytes.fromhex("24"), spec))
        self.assertFalse(decode.decode_value(bytes.fromhex("00"), spec))

    def test_byte_div(self):
        spec = points.POINTS["burner_modulation"]
        self.assertEqual(decode.decode_value(bytes.fromhex("4c00"), spec), 38)

    def test_sec2hour(self):
        spec = points.POINTS["burner_hours"]
        self.assertEqual(decode.decode_value(bytes.fromhex("00a24a04"), spec), 20000.0)

    def test_date_bcd(self):
        spec = points.POINTS["holiday_begin_m1"]
        self.assertEqual(decode.decode_value(bytes.fromhex("2027011500000000"), spec), "2027-01-15")

    def test_error_slot(self):
        spec = points.POINTS["error_history_2"]
        info = decode.decode_value(bytes.fromhex("5a2027011503083000"), spec, "ru")
        self.assertTrue(info["is_error"])
        self.assertEqual(info["hex"], "5A")
        self.assertEqual(info["dt"].strftime("%d.%m.%Y %H:%M:%S"), "15.01.2027 08:30:00")
        self.assertIn("телеграмма K1", info["desc"])
        self.assertIn("K1 telegram", decode.decode_value(bytes.fromhex("5a2027011503083000"), spec, "en")["desc"])

    def test_empty_error_slot(self):
        info = decode.decode_value(
            bytes.fromhex("002027011503083000"), points.POINTS["error_history_1"], "ru"
        )
        self.assertFalse(info["is_error"])

    def test_encode_number(self):
        self.assertEqual(decode.encode_value(points.POINTS["room_setpoint_m1"], 21), bytes([21]))

    def test_encode_curve_slope(self):
        self.assertEqual(decode.encode_value(points.POINTS["heating_curve_slope_m1"], 2.1), bytes([21]))

    def test_encode_curve_level_negative(self):
        self.assertEqual(
            decode.encode_value(points.POINTS["heating_curve_level_m1"], -3),
            (-3).to_bytes(1, "little", signed=True),
        )

    def test_encode_date(self):
        self.assertEqual(
            decode.encode_value(points.POINTS["holiday_begin_m1"], "2027-01-15"),
            bytes.fromhex("2027011500000000"),
        )

    def test_points_consistency(self):
        for key, spec in points.POINTS.items():
            if spec.get("conv") == "Agg":
                continue
            self.assertIn("addr", spec, key)
            self.assertGreater(spec["len"], 0, key)
            self.assertIn("en", spec["name"], key)
            self.assertIn("ru", spec["name"], key)


if __name__ == "__main__":
    unittest.main()
