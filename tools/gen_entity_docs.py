#!/usr/bin/env python3
"""Generate docs/ENTITIES.md from the data point table (dap/points.py).

Usage::

    python3 tools/gen_entity_docs.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "custom_components" / "vitocom_dap"))

from dap.points import POINTS  # noqa: E402

PLATFORMS = [
    ("sensor", "Сенсоры (только чтение)"),
    ("binary_sensor", "Бинарные сенсоры"),
    ("number", "Числовые уставки (чтение и запись)"),
    ("select", "Перечисления / режимы (чтение и запись)"),
    ("date", "Даты (чтение и запись)"),
]


def platform_of(spec: dict) -> str:
    return spec.get("kind") or spec.get("platform") or "sensor"


def main() -> None:
    lines = [
        "# Сущности интеграции",
        "",
        "Таблица сгенерирована из `custom_components/vitocom_dap/dap/points.py`",
        "(`python3 tools/gen_entity_docs.py`). Всего точек: **%d**." % len(POINTS),
        "",
        "Адрес — адрес точки данных VScotHO1 в шине LON (hex). «Запись» — можно ли",
        "менять значение из Home Assistant.",
        "",
    ]
    for plat, title in PLATFORMS:
        rows = [(k, v) for k, v in POINTS.items() if platform_of(v) == plat]
        if not rows:
            continue
        lines += ["## %s — %d" % (title, len(rows)), ""]
        lines.append("| Ключ | Название (RU) | Name (EN) | Адрес | Байт | Ед. | Запись |")
        lines.append("|---|---|---|---|---:|---|---|")
        for key, spec in rows:
            addr = spec.get("addr") or "—"
            if addr != "—":
                addr = "`0x%s`" % addr
            unit = spec.get("unit") or ""
            writable = "да" if plat != "sensor" else "нет"
            lines.append(
                "| `%s` | %s | %s | %s | %s | %s | %s |"
                % (
                    key,
                    spec["name"]["ru"],
                    spec["name"]["en"],
                    addr,
                    spec.get("len", "—"),
                    unit,
                    writable,
                )
            )
        lines.append("")
    out = ROOT / "docs" / "ENTITIES.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("written", out, len(lines), "lines")


if __name__ == "__main__":
    main()
