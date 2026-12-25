#!/usr/bin/env python3
"""Generate example Lovelace dashboards for the Vitocom DAP integration.

The dashboards use only built-in Home Assistant cards and the entity ids that
the integration creates by default (``<platform>.viessmann_boiler_<slug>``).

Usage::

    python3 tools/gen_dashboards.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "custom_components" / "vitocom_dap"))

from dap.points import POINTS  # noqa: E402

DEVICE_SLUG = "viessmann_boiler"
TRANSLATIONS = json.loads(
    (ROOT / "custom_components" / "vitocom_dap" / "translations" / "en.json").read_text(
        encoding="utf-8"
    )
)["entity"]


def slugify(text: str) -> str:
    text = text.lower().replace("°", "")
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


def platform_of(spec: dict) -> str:
    return spec.get("kind") or spec.get("platform") or "sensor"


def entity_id(key: str) -> str:
    spec = POINTS[key]
    plat = platform_of(spec)
    name = TRANSLATIONS.get(plat, {}).get(key, {}).get("name") or spec["name"]["en"]
    return "%s.%s_%s" % (plat, DEVICE_SLUG, slugify(name))


def tile(key: str, name: str | None = None, **extra) -> dict:
    card = {"type": "tile", "entity": entity_id(key)}
    if name:
        card["name"] = name
    card.update(extra)
    return card


def entities(title: str, keys: list[str], **extra) -> dict:
    card = {"type": "entities", "title": title, "entities": [entity_id(k) for k in keys]}
    card.update(extra)
    return card


def history(title: str, keys: list[str], hours: int = 24) -> dict:
    return {
        "type": "history-graph",
        "title": title,
        "hours_to_show": hours,
        "entities": [{"entity": entity_id(k)} for k in keys],
    }


def section(cards: list[dict], title: str | None = None) -> dict:
    sec: dict = {"type": "grid", "cards": cards}
    if title:
        sec["title"] = title
    return sec


def dump(obj) -> str:
    """Tiny YAML dumper (dict/list/str/int/bool) — avoids a PyYAML dependency."""
    lines: list[str] = []

    def emit(value, indent: int) -> None:
        pad = " " * indent
        if isinstance(value, dict):
            for k, v in value.items():
                if isinstance(v, (dict, list)) and v:
                    lines.append("%s%s:" % (pad, k))
                    emit(v, indent + 2)
                else:
                    lines.append("%s%s: %s" % (pad, k, scalar(v)))
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    first = True
                    for k, v in item.items():
                        prefix = "%s- " % pad if first else "%s  " % pad
                        first = False
                        if isinstance(v, (dict, list)) and v:
                            lines.append("%s%s:" % (prefix, k))
                            emit(v, indent + 4)
                        else:
                            lines.append("%s%s: %s" % (prefix, k, scalar(v)))
                else:
                    lines.append("%s- %s" % (pad, scalar(item)))

    def scalar(v) -> str:
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, (int, float)):
            return str(v)
        text = str(v)
        if text == "" or re.search(r"[:#\-{}\[\],&*?|>!%@`\"']", text) or text.strip() != text:
            return json.dumps(text, ensure_ascii=False)
        return text

    emit(obj, 0)
    return "\n".join(lines) + "\n"


def overview_dashboard() -> dict:
    """Compact view for the main dashboard: the boiler menu at a glance."""
    return {
        "title": "Котёл — обзор",
        "views": [
            {
                "title": "Котёл",
                "path": "kotel",
                "icon": "mdi:fire",
                "type": "sections",
                "max_columns": 3,
                "sections": [
                    section(
                        [
                            tile("boiler_status", "Статус котла"),
                            tile("boiler_fault", "Авария котла"),
                            tile("error_last", "Последняя ошибка"),
                            tile("burner_flame", "Пламя горелки"),
                            tile("burner_modulation", "Мощность горелки"),
                            tile("boiler_temp", "Температура котла"),
                        ],
                        "Состояние и ошибки",
                    ),
                    section(
                        [
                            tile("flow_temp_m1", "Подача — Контур 1"),
                            tile("flow_temp_m2", "Подача — Контур 2"),
                            tile("room_temp_m2", "Комната — Контур 2"),
                            tile("outside_temp", "Улица"),
                            tile("dhw_temp", "Горячая вода"),
                            tile("exhaust_temp", "Дымовые газы"),
                        ],
                        "Температуры по контурам",
                    ),
                    section(
                        [
                            tile("betriebsart_m1", "Режим — Контур 1"),
                            tile("room_setpoint_m1", "Желаемая темп. — Контур 1"),
                            tile("room_setpoint_red_m1", "Экономная темп. — Контур 1"),
                            tile("betriebsart_m2", "Режим — Контур 2"),
                            tile("room_setpoint_m2", "Желаемая темп. — Контур 2"),
                            tile("room_setpoint_red_m2", "Экономная темп. — Контур 2"),
                            tile("dhw_setpoint", "Желаемая темп. ГВС"),
                        ],
                        "Управление",
                    ),
                    section(
                        [
                            history(
                                "Температуры за 24 часа",
                                ["boiler_temp", "flow_temp_m1", "flow_temp_m2", "dhw_temp", "outside_temp"],
                            )
                        ],
                        "График",
                    ),
                ],
            }
        ],
    }


def detailed_dashboard() -> dict:
    """Full section: summary, control, all sensors, errors and logbook."""
    views = [
        {
            "title": "Сводка",
            "path": "overview",
            "icon": "mdi:home-thermometer",
            "type": "sections",
            "max_columns": 3,
            "sections": [
                section(
                    [
                        tile("boiler_status", "Статус котла"),
                        tile("boiler_fault", "Авария котла"),
                        tile("error_count", "Ошибок в истории"),
                        tile("error_last", "Последняя ошибка"),
                    ],
                    "Состояние",
                ),
                section(
                    [
                        tile("boiler_temp", "Температура котла"),
                        tile("boiler_setpoint", "Заданная температура котла"),
                        tile("flow_temp_m1", "Подача — Контур 1"),
                        tile("flow_temp_m2", "Подача — Контур 2"),
                        tile("dhw_temp", "Горячая вода"),
                        tile("outside_temp", "Улица"),
                        tile("exhaust_temp", "Дымовые газы"),
                        tile("room_temp_m2", "Комната — Контур 2"),
                    ],
                    "Температуры",
                ),
                section(
                    [
                        tile("burner_flame", "Пламя горелки"),
                        tile("burner_modulation", "Мощность горелки"),
                        tile("internal_pump_pct", "Внутренний насос котла"),
                        tile("pump_state_m1", "Насос — Контур 1"),
                        tile("pump_state_m2", "Насос — Контур 2"),
                        tile("dhw_status", "Статус нагрева ГВС"),
                        tile("valve_state", "Трёхходовой клапан"),
                    ],
                    "Горелка и насосы",
                ),
                section(
                    [
                        history(
                            "Температуры за 24 часа",
                            ["boiler_temp", "flow_temp_m1", "flow_temp_m2", "dhw_temp", "outside_temp"],
                        ),
                        history(
                            "Горелка и мощность за 24 часа",
                            ["burner_flame", "burner_modulation"],
                        ),
                    ],
                    "Графики",
                ),
            ],
        },
        {
            "title": "Управление",
            "path": "control",
            "icon": "mdi:tune",
            "type": "sections",
            "max_columns": 3,
            "sections": [
                section(
                    [
                        tile("betriebsart_m1", "Режим работы"),
                        tile("room_setpoint_m1", "Желаемая темп."),
                        tile("room_setpoint_red_m1", "Экономная темп."),
                        tile("party_setpoint_m1", "Темп. вечеринки"),
                        tile("spar_m1", "Экономный режим"),
                        tile("party_m1", "Режим вечеринки"),
                        tile("heating_curve_slope_m1", "Наклон кривой"),
                        tile("heating_curve_level_m1", "Смещение кривой"),
                        tile("holiday_begin_m1", "Начало отпуска"),
                        tile("holiday_end_m1", "Конец отпуска"),
                    ],
                    "Контур 1",
                ),
                section(
                    [
                        tile("betriebsart_m2", "Режим работы"),
                        tile("room_setpoint_m2", "Желаемая темп."),
                        tile("room_setpoint_red_m2", "Экономная темп."),
                        tile("party_setpoint_m2", "Темп. вечеринки"),
                        tile("spar_m2", "Экономный режим"),
                        tile("party_m2", "Режим вечеринки"),
                        tile("heating_curve_slope_m2", "Наклон кривой"),
                        tile("heating_curve_level_m2", "Смещение кривой"),
                        tile("holiday_begin_m2", "Начало отпуска"),
                        tile("holiday_end_m2", "Конец отпуска"),
                    ],
                    "Контур 2",
                ),
                section(
                    [
                        tile("dhw_setpoint", "Желаемая темп. ГВС"),
                        tile("max_boiler_temp", "Макс. температура котла"),
                    ],
                    "Горячая вода и котёл",
                ),
            ],
        },
        {
            "title": "Все датчики",
            "path": "sensors",
            "icon": "mdi:thermometer-lines",
            "type": "sections",
            "max_columns": 3,
            "sections": [
                section(
                    [
                        entities(
                            "Температуры",
                            [
                                "boiler_temp",
                                "boiler_setpoint",
                                "flow_temp_m1",
                                "flow_temp_m2",
                                "flow_setpoint_m1",
                                "flow_setpoint_m2",
                                "dhw_temp",
                                "dhw_setpoint_actual",
                                "outside_temp",
                                "outside_temp_mix",
                                "exhaust_temp",
                                "room_temp_m2",
                                "room_temp_m1",
                                "supply_temp",
                                "storage_temp",
                                "hydraulic_switch",
                            ],
                        )
                    ]
                ),
                section(
                    [
                        entities(
                            "Горелка, насосы, клапаны",
                            [
                                "burner_flame",
                                "burner_modulation",
                                "burner_lock",
                                "burner_flame_gwg",
                                "internal_pump_pct",
                                "internal_pump_rpm",
                                "pump_state_m1",
                                "pump_state_m2",
                                "pump_cmd_m1",
                                "pump_cmd_m2",
                                "dhw_status",
                                "dhw_charge_pump",
                                "circulation_pump",
                                "valve_state",
                                "ww_release_m1",
                                "ww_release_m2",
                            ],
                        )
                    ]
                ),
                section(
                    [
                        entities(
                            "Режимы и состояние контуров",
                            [
                                "mode_m1",
                                "mode_m2",
                                "betriebsart_m1",
                                "betriebsart_m2",
                                "spar_m1",
                                "spar_m2",
                                "party_m1",
                                "party_m2",
                                "vt_setpoint_m1",
                                "vt_setpoint_m2",
                                "room_setpoint_act_m1",
                                "room_setpoint_act_m2",
                                "frost_m1",
                                "frost_m2",
                                "holiday_active_m1",
                                "holiday_active_m2",
                            ],
                        )
                    ]
                ),
                section(
                    [
                        entities(
                            "Счётчики и часы",
                            [
                                "burner_hours",
                                "burner_hours_service",
                                "burner_starts",
                                "boiler_clock",
                                "ext_flow_setpoint",
                            ],
                        )
                    ]
                ),
            ],
        },
        {
            "title": "Ошибки и журнал",
            "path": "errors",
            "icon": "mdi:alert-circle-outline",
            "type": "sections",
            "max_columns": 3,
            "sections": [
                section(
                    [
                        tile("boiler_fault", "Авария котла"),
                        tile("active_fault_code", "Текущая неисправность"),
                        tile("relay_fault", "Реле общей неисправности"),
                        tile("error_count", "Ошибок в истории"),
                        tile("error_last", "Последняя ошибка"),
                    ],
                    "Текущее состояние",
                ),
                section(
                    [
                        entities(
                            "История ошибок топочного автомата (20 ячеек)",
                            ["error_history_%d" % i for i in range(1, 21)],
                        )
                    ],
                    "История ошибок",
                ),
                section(
                    [
                        history(
                            "Температура котла и подачи за 7 дней",
                            ["boiler_temp", "flow_temp_m1", "dhw_temp"],
                            hours=168,
                        ),
                        {
                            "type": "logbook",
                            "title": "Журнал событий за 24 часа",
                            "hours_to_show": 24,
                            "entities": [
                                entity_id(k)
                                for k in [
                                    "boiler_status",
                                    "boiler_fault",
                                    "burner_flame",
                                    "pump_state_m1",
                                    "pump_state_m2",
                                    "betriebsart_m1",
                                    "betriebsart_m2",
                                ]
                            ],
                        },
                    ],
                    "Журнал",
                ),
            ],
        },
    ]
    return {"title": "Котёл", "views": views}


def main() -> None:
    out = ROOT / "dashboards"
    out.mkdir(exist_ok=True)
    (out / "kotel_overview.yaml").write_text(dump(overview_dashboard()), encoding="utf-8")
    (out / "kotel_dash.yaml").write_text(dump(detailed_dashboard()), encoding="utf-8")
    print("written", out / "kotel_overview.yaml", out / "kotel_dash.yaml")


if __name__ == "__main__":
    main()
