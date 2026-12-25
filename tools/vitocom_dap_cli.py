#!/usr/bin/env python3
"""Command line tool for a Vitocom 100 LAN1 (DAP over HTTP, no cloud).

Examples::

    python3 tools/vitocom_dap_cli.py --host 192.168.1.100 list
    python3 tools/vitocom_dap_cli.py --host 192.168.1.100 read boiler_temp dhw_temp
    python3 tools/vitocom_dap_cli.py --host 192.168.1.100 all
    python3 tools/vitocom_dap_cli.py --host 192.168.1.100 write dhw_setpoint 52
    python3 tools/vitocom_dap_cli.py --host 192.168.1.100 write betriebsart_m1 "Отопление и ГВС"
    python3 tools/vitocom_dap_cli.py --host 192.168.1.100 errors
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "vitocom_dap"))

from dap import (  # noqa: E402
    DapClient,
    POINTS,
    ctrl_error_slot_addr,
    decode_value,
    encode_value,
    parse_error_slot,
    read_signatures,
)


def _display(spec, value, lang):
    if isinstance(value, dict) and "is_error" in value:
        if not value["is_error"]:
            return "—"
        dt = value["dt"].strftime("%d.%m.%Y %H:%M:%S") if value["dt"] else ""
        return "%s · 0x%s — %s" % (dt, value["hex"], value["desc"])
    labels = spec.get("labels")
    if labels and isinstance(value, (bool, int)):
        entry = labels.get(int(value))
        if isinstance(entry, dict):
            return entry.get(lang) or entry.get("en")
    if isinstance(value, bool):
        return "Вкл." if value else "Выкл."
    return str(value)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", required=True, help="Vitocom 100 LAN1 address")
    ap.add_argument("--port", type=int, default=80)
    ap.add_argument("--participant", type=int, default=1, help="LON participant of the boiler")
    ap.add_argument("--lang", default="ru", choices=["ru", "en"])
    ap.add_argument("--batch", type=int, default=40)
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="list all known data points")
    p_read = sub.add_parser("read", help="read the given data points")
    p_read.add_argument("keys", nargs="+")
    sub.add_parser("all", help="read every fast data point")
    p_write = sub.add_parser("write", help="write a value to a data point")
    p_write.add_argument("key")
    p_write.add_argument("value")
    sub.add_parser("errors", help="show the error history memories")

    args = ap.parse_args()
    client = DapClient(args.host, args.port, participant=args.participant, batch=args.batch)

    if args.cmd == "list":
        for key, spec in POINTS.items():
            kind = spec.get("kind", "sensor")
            print("%-26s %-6s %-6s %-10s %s" % (key, spec.get("addr") or "-", kind, spec.get("unit", ""), spec["name"][args.lang]))
        return 0

    if args.cmd == "read":
        for key in args.keys:
            spec = POINTS[key]
            raw = client.read(spec["addr"], spec["len"])
            if raw is None:
                print("%-26s нет данных" % key)
                continue
            value = decode_value(raw, spec, args.lang)
            print("%-26s %s %s" % (key, _display(spec, value, args.lang), spec.get("unit", "")))
        return 0

    if args.cmd == "all":
        raw = client.read_many(read_signatures(slow=False))
        for key, spec in POINTS.items():
            if spec.get("conv") == "Agg" or spec.get("slow"):
                continue
            value = raw.get((spec["addr"], spec["len"]))
            if value is None:
                continue
            print("%-26s %s %s" % (key, _display(spec, decode_value(value, spec, args.lang), args.lang), spec.get("unit", "")))
        return 0

    if args.cmd == "write":
        spec = POINTS[args.key]
        payload = args.value
        w = spec.get("w") or {}
        if w.get("kind") == "select":
            options = [o.get(args.lang) or o.get("en") for o in spec.get("options", [])]
            if payload in options:
                payload = options.index(payload)
        raw = encode_value(spec, payload)
        ok = client.write(spec["addr"], spec["len"], raw)
        print("write %s = %s -> %s" % (args.key, args.value, "ok" if ok else "FAILED"))
        return 0 if ok else 1

    if args.cmd == "errors":
        sigs = [(ctrl_error_slot_addr(i), 9) for i in range(10)]
        sigs += [("7590" if False else "%04X" % (0x7590 + 9 * i), 9) for i in range(20)]
        raw = client.read_many(sigs)
        for i in range(10):
            info = parse_error_slot(raw.get(sigs[i]), args.lang, burner=False)
            if info["is_error"]:
                print("контроллер #%d: %s 0x%s — %s" % (i + 1, info["dt"], info["hex"], info["desc"]))
        for i in range(20):
            info = parse_error_slot(raw.get(sigs[10 + i]), args.lang, burner=True)
            if info["is_error"]:
                print("горелка    #%d: %s 0x%s — %s" % (i + 1, info["dt"], info["hex"], info["desc"]))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
