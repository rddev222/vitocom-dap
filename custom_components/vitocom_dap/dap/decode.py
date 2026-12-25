"""Decoding and encoding of VScotHO1 data point values."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Mapping

from . import codes_en, codes_ru

CODE_TABLES = {"en": codes_en, "ru": codes_ru}


def _bcd(b: int) -> int:
    return (b >> 4) * 10 + (b & 0x0F)


def _to_bcd(n: int) -> int:
    return ((n // 10) << 4) | (n % 10)


def code_tables(language: str) -> tuple[dict[int, str], dict[int, str]]:
    """Return (controller_codes, burner_codes) for a language."""
    mod = CODE_TABLES.get(language, codes_en)
    return mod.CONTROLLER_CODES, mod.BURNER_CODES


def error_code_text(code: int, language: str = "en", burner: bool = False) -> str:
    """Human readable description of an error code."""
    ctrl, fa = code_tables(language)
    if burner:
        return fa.get(code) or ctrl.get(code) or ("Unknown code 0x%02X" % code)
    return ctrl.get(code) or fa.get(code) or ("Unknown code 0x%02X" % code)


def parse_error_slot(value: bytes | None, language: str = "en", burner: bool = True) -> dict[str, Any]:
    """Parse one 9 byte error history slot (FehlerHis / FehlerHisFA)."""
    if not value or len(value) < 9:
        return {"code": 0, "hex": "", "dt": None, "desc": "", "is_error": False}
    code = value[0]
    year = _bcd(value[1]) * 100 + _bcd(value[2])
    month, day = _bcd(value[3]), _bcd(value[4])
    hour, minute, second = _bcd(value[6]), _bcd(value[7]), _bcd(value[8])
    valid = (
        2000 <= year <= 2099
        and 1 <= month <= 12
        and 1 <= day <= 31
        and hour <= 23
        and minute <= 59
        and second <= 59
    )
    dt = datetime(year, month, day, hour, minute, second) if valid else None
    if code == 0:
        return {"code": 0, "hex": "00", "dt": dt, "desc": "", "is_error": False}
    return {
        "code": code,
        "hex": "%02X" % code,
        "dt": dt,
        "desc": error_code_text(code, language, burner=burner),
        "is_error": True,
    }


def parse_active_alarm(value: bytes | None, language: str = "en") -> int:
    """Active controller fault code from the 29 byte nvoAlarm (A132)."""
    if not value or len(value) < 29:
        return 0
    return value[28]


def decode_value(value: bytes, spec: Mapping[str, Any], language: str = "en") -> Any:
    """Decode raw bytes of a data point into a Python value.

    Returns ``int``/``float`` for numeric points, ``str`` for text points,
    ``dict`` for error history slots and ``bool`` for bit points.
    """
    conv = spec.get("conv", "NoConversion")
    if conv == "ErrHis":
        return parse_error_slot(value, language, burner=spec.get("burner", True))
    if conv == "AlarmActive":
        code = parse_active_alarm(value, language)
        if code == 0:
            return None
        return "0x%02X — %s" % (code, error_code_text(code, language))
    if conv == "Hex":
        return value.hex()
    if conv == "DateBCD":
        if len(value) < 4:
            return None
        year = _bcd(value[0]) * 100 + _bcd(value[1])
        month, day = _bcd(value[2]), _bcd(value[3])
        if not (1900 <= year <= 2099 and 1 <= month <= 12 and 1 <= day <= 31):
            return None
        return "%04d-%02d-%02d" % (year, month, day)
    if conv == "DateTimeBCD":
        if len(value) < 8:
            return None
        year = _bcd(value[0]) * 100 + _bcd(value[1])
        month, day = _bcd(value[2]), _bcd(value[3])
        hour, minute, second = _bcd(value[5]), _bcd(value[6]), _bcd(value[7])
        if not (
            2000 <= year <= 2099
            and 1 <= month <= 12
            and 1 <= day <= 31
            and hour <= 23
            and minute <= 59
            and second <= 59
        ):
            return None
        return "%04d-%02d-%02d %02d:%02d:%02d" % (year, month, day, hour, minute, second)
    if conv == "Int8":
        return int.from_bytes(value[:1], "little", signed=True)
    if conv.startswith("Bit@"):
        n = int(conv.split("@")[1])
        idx = n // 8
        return bool(value[idx] >> (n % 8) & 1) if idx < len(value) else False
    if conv.startswith("Byte@"):
        part = conv.split("@")[1]
        idx = int(part.split("/")[0])
        raw = value[idx] if idx < len(value) else 0
        if "/" in part:
            div = float(part.split("/")[1])
            v = round(raw / div, 1)
            return int(v) if v == int(v) else v
        return raw
    if conv.startswith("U16@"):
        part = conv.split("@")[1]
        idx = int(part.split("/")[0])
        div = float(part.split("/")[1]) if "/" in part else 1.0
        raw = int.from_bytes(value[idx : idx + 2], "little") / div
        return int(raw) if raw == int(raw) else raw
    raw = int.from_bytes(value, "little")
    if conv == "Div10":
        raw = raw / 10
    elif conv == "Div100":
        raw = raw / 100
    elif conv == "Div2":
        raw = raw / 2
    elif conv == "Sec2Hour":
        raw = round(raw / 3600, 2)
    elif conv == "Mult2":
        raw = raw * 2
    elif conv == "Mult100":
        raw = raw * 100
    if isinstance(raw, float) and raw == int(raw):
        raw = int(raw)
    return raw


def encode_value(spec: Mapping[str, Any], payload: Any) -> bytes:
    """Encode a value coming from Home Assistant into raw bytes for a write."""
    conv = spec.get("conv", "NoConversion")
    length = int(spec.get("len", 1))
    if conv == "DateBCD":
        text = str(payload)
        m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", text)
        if not m:
            raise ValueError("bad date %r" % payload)
        year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return bytes(
            [_to_bcd(year // 100), _to_bcd(year % 100), _to_bcd(month), _to_bcd(day), 0, 0, 0, 0]
        )
    if conv == "Int8":
        raw = int(round(float(payload)))
        if not -128 <= raw <= 127:
            raise ValueError("value out of int8 range")
        return raw.to_bytes(1, "little", signed=True)
    if conv.startswith("Bit@"):
        return bytes([1 if payload else 0])
    value = float(payload)
    scale = 10 if conv in ("Div10", "U16@6/10") else 1
    raw = int(round(value * scale))
    if length == 1:
        if not 0 <= raw <= 255:
            raise ValueError("value out of byte range")
        return bytes([raw])
    return raw.to_bytes(length, "little")
