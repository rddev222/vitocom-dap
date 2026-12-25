"""A tiny fake Vitocom 100 LAN1 DAP page for tests and local demos.

Serves ``/dap.php`` with the same ``doh=1`` behaviour as the real module and
keeps a small in-memory set of data points, so the library and the Home
Assistant integration can be exercised without a boiler.

Run it standalone::

    python3 tools/fake_vitocom.py --port 8089
"""
from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

DEFAULT_VALUES: dict[str, bytes] = {
    "0810": bytes.fromhex("bc02"),      # boiler temperature 70.0
    "0804": bytes.fromhex("e601"),      # DHW temperature 48.6
    "0812": bytes.fromhex("e601"),      # DHW temperature (second sensor)
    "2900": bytes.fromhex("3a02"),      # flow circuit 1
    "3900": bytes.fromhex("2c02"),      # flow circuit 2
    "5525": bytes.fromhex("e600"),      # outdoor 23.0
    "0816": bytes.fromhex("4a01"),      # flue gas
    "0898": bytes.fromhex("e600"),      # room circuit 2
    "555A": bytes.fromhex("bc02"),      # boiler setpoint
    "55DD": bytes.fromhex("24"),        # burner flame + bits
    "A305": bytes.fromhex("4c00"),      # modulation 38 %
    "5731": bytes.fromhex("50"),        # internal pump 80 %
    "2906": bytes.fromhex("01"),
    "3906": bytes.fromhex("01"),
    "650A": bytes.fromhex("00"),
    "6513": bytes.fromhex("00"),
    "6515": bytes.fromhex("00"),
    "0A10": bytes.fromhex("01"),
    "A132": bytes(28) + bytes([0]),     # no active fault
    "A152": bytes.fromhex("0000"),
    "2500": bytes.fromhex("0002") + bytes(20),
    "3500": bytes.fromhex("0002") + bytes(20),
    "2323": bytes.fromhex("02"),        # operating mode circuit 1
    "3323": bytes.fromhex("02"),
    "2302": bytes.fromhex("00"),
    "3302": bytes.fromhex("00"),
    "2303": bytes.fromhex("00"),
    "3303": bytes.fromhex("00"),
    "2306": bytes.fromhex("14"),        # room setpoint 20
    "3306": bytes.fromhex("14"),
    "2307": bytes.fromhex("10"),
    "3307": bytes.fromhex("10"),
    "2308": bytes.fromhex("16"),
    "3308": bytes.fromhex("16"),
    "6300": bytes.fromhex("32"),        # DHW setpoint 50
    "5706": bytes.fromhex("4e"),        # max boiler temp 78
    "27D3": bytes.fromhex("14"),        # curve slope 2.0
    "37D3": bytes.fromhex("14"),
    "27D4": bytes.fromhex("00"),
    "37D4": bytes.fromhex("00"),
    "2309": bytes.fromhex("2027011500000000"),
    "2311": bytes.fromhex("2027012000000000"),
    "3309": bytes.fromhex("2027011500000000"),
    "3311": bytes.fromhex("2027012000000000"),
    "2535": bytes.fromhex("00"),
    "3535": bytes.fromhex("00"),
    "0886": bytes.fromhex("00a24a04"),  # burner hours 20000.0
    "088A": bytes.fromhex("400d0300"),  # burner starts 200000
    "08A7": bytes.fromhex("00a24a04"),
    "7660": bytes.fromhex("0050"),
    "779B": bytes.fromhex("00"),
    "088E": bytes.fromhex("2027011508300000"),
    "7590": bytes.fromhex("002027011508300000"),
    "7599": bytes.fromhex("5a2027011503083000"),
}


class FakeState:
    """In-memory data points of the fake module."""

    def __init__(self, values: dict[str, bytes] | None = None) -> None:
        self.values = dict(DEFAULT_VALUES)
        if values:
            self.values.update(values)
        self.writes: list[tuple[str, bytes]] = []


def _parse_request(hexstr: str) -> list[bytes]:
    b = bytes.fromhex(hexstr.replace(" ", ""))
    if len(b) < 8 or b[0] != 1:
        raise ValueError("bad header")
    count, length, i = b[6], b[7], 8
    out: list[bytes] = []
    for _ in range(count):
        out.append(b[i : i + length])
        i += length
        if i >= len(b):
            break
        length = b[i]
        i += 1
    return out


def _answer(pkt: bytes, state: FakeState) -> bytes:
    """Build the LDA answer for one RDA request packet."""
    ln = pkt[5]
    lda = pkt[6 : 6 + ln]
    if len(lda) < 5:
        return bytes([0x10, 0x8A, 0x01, 0x01, 0x01, 0x06, 0x03, 0x01, 0x00, 0x00, 0x01])
    fc = lda[1]
    addr = "%02X%02X" % (lda[2], lda[3])
    length = lda[4]
    if fc == 0x01:  # read
        value = state.values.get(addr)
        if value is None:
            data = bytes([0x03, 0x01, lda[2], lda[3], length, 0x01])
        else:
            value = value[:length].ljust(length, b"\x00")
            data = bytes([0x01, 0x01, lda[2], lda[3], length]) + value
    elif fc == 0x02:  # write
        state.values[addr] = bytes(lda[5 : 5 + length])
        state.writes.append((addr, state.values[addr]))
        data = bytes([0x01, 0x02, lda[2], lda[3], length])
    else:
        data = bytes([0x03, fc, lda[2], lda[3], length, 0x01])
    return bytes([0x10, 0x8A, 0x01, 0x01, 0x01, len(data)]) + data


def build_response(packets: list[bytes]) -> str:
    """Pack answer packets into a DAP over HTTP response hex string."""
    body = packets[0]
    for p in packets[1:]:
        body += bytes([len(p)]) + p
    header = bytes([0x01, 0x00, 0x01, 0x00, 0x00, 0x00, len(packets), len(packets[0])])
    return (header + body).hex()


def make_handler(state: FakeState):
    """Return a request handler class bound to ``state``."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # noqa: D102
            pass

        def do_GET(self):  # noqa: N802
            page = (
                "<html><body><h1>DAP-Client</h1>"
                '<form method="post"><input name="hexstr">'
                '<input type="checkbox" name="doh" value="1"></form>'
                "</body></html>"
            )
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(page.encode())

        def do_POST(self):  # noqa: N802
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode()
            q = parse_qs(body)
            hexstr = (q.get("hexstr") or [""])[0]
            try:
                req = _parse_request(hexstr)
                answers = [_answer(p, state) for p in req]
                resp = build_response(answers)
                page = "<html><body><pre>DOH-REQ:%s\nDOH-RESP:%s\n</pre></body></html>" % (
                    hexstr.replace(" ", "").lower(),
                    resp,
                )
            except Exception as err:  # noqa: BLE001
                page = "<html><body>Invalid DAP over HTTP: %s</body></html>" % err
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(page.encode())

    return Handler


def serve(port: int = 8089, state: FakeState | None = None) -> ThreadingHTTPServer:
    """Create (but do not start) a fake Vitocom HTTP server."""
    state = state or FakeState()
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(state))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8089)
    args = ap.parse_args()
    server = serve(args.port)
    print("fake Vitocom on http://127.0.0.1:%d/dap.php" % args.port)
    server.serve_forever()


if __name__ == "__main__":
    main()
