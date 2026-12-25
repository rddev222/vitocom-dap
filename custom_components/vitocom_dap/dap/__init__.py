"""Local access to Viessmann VScotHO1 controllers through a Vitocom 100 LAN1.

The package is pure Python (standard library only) and can be used outside
Home Assistant as well::

    from vitocom_dap.dap import DapClient, POINTS, decode_value

    client = DapClient("192.168.1.100")
    raw = client.read("0810", 2)          # boiler temperature
    print(decode_value(raw, POINTS["boiler_temp"]))
"""
from __future__ import annotations

from .client import AsyncDapClient, DapClient, DapError, read_points_sync
from .decode import (
    code_tables,
    decode_value,
    encode_value,
    error_code_text,
    parse_active_alarm,
    parse_error_slot,
)
from .points import (
    AGGREGATES,
    CTRL_ERROR_BASE,
    CTRL_ERROR_SLOTS,
    ERROR_SLOT_LEN,
    FA_ERROR_BASE,
    FA_ERROR_SLOTS,
    POINTS,
    ctrl_error_slot_addr,
    fa_error_slot_addr,
    read_signatures,
)
from .protocol import (
    DapProtocolError,
    build_request,
    extract_doh_response,
    parse_packet,
    parse_response,
    parse_write_ack,
    rda_read,
    rda_write,
)

__all__ = [
    "AGGREGATES",
    "AsyncDapClient",
    "CTRL_ERROR_BASE",
    "CTRL_ERROR_SLOTS",
    "DapClient",
    "DapError",
    "DapProtocolError",
    "ERROR_SLOT_LEN",
    "FA_ERROR_BASE",
    "FA_ERROR_SLOTS",
    "POINTS",
    "build_request",
    "code_tables",
    "ctrl_error_slot_addr",
    "decode_value",
    "encode_value",
    "error_code_text",
    "extract_doh_response",
    "fa_error_slot_addr",
    "parse_active_alarm",
    "parse_error_slot",
    "parse_packet",
    "parse_response",
    "parse_write_ack",
    "rda_read",
    "rda_write",
    "read_points_sync",
    "read_signatures",
]
