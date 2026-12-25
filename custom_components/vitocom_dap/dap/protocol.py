"""DAP over HTTP framing for the Viessmann Vitocom 100 LAN1 web client.

The Vitocom 100 LAN1 runs a small web server with an undocumented page
``/dap.php``.  With the ``doh=1`` flag it executes a *DAP over HTTP* request
against the LON bus of the module and returns the raw LON answer.

Request layout (hex string in the ``hexstr`` form field)::

    header (8 bytes)
      b0      protocol version, must be 1
      b1..b2  request id (big endian)
      b3      execution flags
      b4..b5  execution timeout (big endian, 0 = module default)
      b6      number of packets
      b7      length of the FIRST packet
    packet 1 (b7 bytes)
    for every following packet: one length byte, then the packet

Response layout: the same 8 byte header, then packet 1 and, for every further
packet, a length byte followed by the packet.

Every packet is a LON DAP frame of the form::

    10 0A <anlage> <participant> 01 <len> | <LDA payload>      (request)
    10 8A <anlage> <participant> 01 <len> | <LDA answer>       (response)

The LDA payload of a read is ``00 01 <addr_hi> <addr_lo> <len>`` and of a
write ``00 02 <addr_hi> <addr_lo> <len> <value...>``.
"""
from __future__ import annotations

import html
import re
from typing import Iterable, Sequence

PROTOCOL_VERSION = 0x01
FC_RDA = 0x0A
FC_LDA = 0x8A
STATUS_OK = 0x01
STATUS_NO_DATAPOINT = 0x03

_DOH_RESP_RE = re.compile(r"DOH-RESP:([0-9a-fA-F]*)")


class DapProtocolError(Exception):
    """Raised when the module answer cannot be parsed."""


def rda_read(addr: str, length: int, participant: int = 1, anlage: int = 1) -> list[int]:
    """Build an RDA read frame for one data point of the boiler."""
    a = int(addr, 16)
    lda = [0x00, 0x01, (a >> 8) & 0xFF, a & 0xFF, length & 0xFF]
    return [0x10, FC_RDA, anlage & 0xFF, participant & 0xFF, 0x01, len(lda)] + lda


def rda_write(
    addr: str, length: int, value: bytes | Sequence[int], participant: int = 1, anlage: int = 1
) -> list[int]:
    """Build an RDA write frame for one data point of the boiler."""
    a = int(addr, 16)
    lda = [0x00, 0x02, (a >> 8) & 0xFF, a & 0xFF, length & 0xFF] + list(value)
    return [0x10, FC_RDA, anlage & 0xFF, participant & 0xFF, 0x01, len(lda)] + lda


def build_request(packets: Sequence[Sequence[int]], reqid: int = 1) -> str:
    """Pack one or more DAP frames into a DAP-over-HTTP hex string."""
    if not packets:
        raise DapProtocolError("no packets")
    body: list[int] = list(packets[0])
    for p in packets[1:]:
        body.append(len(p))
        body.extend(p)
    header = [
        PROTOCOL_VERSION,
        (reqid >> 8) & 0xFF,
        reqid & 0xFF,
        0x00,  # execution flags
        0x00,
        0x00,  # execution timeout
        len(packets) & 0xFF,
        len(packets[0]) & 0xFF,
    ]
    return " ".join("%02X" % b for b in header + body)


def parse_response(resp_hex: str) -> list[bytes]:
    """Split a DAP-over-HTTP answer into its packets."""
    try:
        b = bytes.fromhex(resp_hex)
    except ValueError as err:
        raise DapProtocolError("bad hex answer") from err
    if len(b) < 8:
        return []
    out: list[bytes] = []
    count, length, i = b[6], b[7], 8
    for _ in range(count):
        if i + length > len(b):
            break
        out.append(b[i : i + length])
        i += length
        if i >= len(b):
            break
        length = b[i]
        i += 1
    return out


def extract_doh_response(page_html: str) -> str | None:
    """Pull ``DOH-RESP:<hex>`` out of the /dap.php HTML page."""
    text = html.unescape(re.sub(r"<[^>]+>", "|", page_html))
    text = re.sub(r"\|+", "|", text)
    m = _DOH_RESP_RE.search(text)
    return m.group(1) if m else None


def page_is_invalid(page_html: str) -> bool:
    """True when the module complained about the request."""
    return "Invalid DAP over HTTP" in page_html


def parse_packet(pkt: bytes) -> tuple[int | None, bytes | None]:
    """Return ``(status, value)`` of one LDA answer packet.

    ``status`` is the LDA status byte (1 = data, 3 = no such data point),
    ``value`` is the raw payload of the data point or ``None``.
    """
    if len(pkt) < 7:
        return None, None
    ln = pkt[5]
    data = pkt[6 : 6 + ln]
    if len(data) < 5:
        return None, None
    status = data[0]
    if status != STATUS_OK:
        return status, None
    vlen = data[4]
    val = data[5 : 5 + vlen]
    if not val:
        return status, None
    return status, val


def parse_write_ack(pkt: bytes) -> bool:
    """True when a write answer reports success (status 1, fc 2)."""
    if len(pkt) < 7:
        return False
    ln = pkt[5]
    data = pkt[6 : 6 + ln]
    return len(data) >= 2 and data[0] == STATUS_OK and data[1] == 0x02


def packets_to_hex(packets: Iterable[bytes]) -> str:
    """Hex string of the given packets (debug helper)."""
    return " ".join(p.hex() for p in packets)
