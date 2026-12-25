"""Data update coordinator for the Vitocom DAP integration."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_ANLAGE,
    CONF_BATCH,
    CONF_HOST,
    CONF_PARTICIPANT,
    CONF_PORT,
    CONF_SCAN_INTERVAL,
    CONF_SLOW_FACTOR,
    DEFAULT_ANLAGE,
    DEFAULT_BATCH,
    DEFAULT_PARTICIPANT,
    DEFAULT_PATH,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SLOW_FACTOR,
    DOMAIN,
)
from .dap import (
    AsyncDapClient,
    DapError,
    POINTS,
    ctrl_error_slot_addr,
    decode_value,
    encode_value,
    parse_error_slot,
    read_signatures,
)

_LOGGER = logging.getLogger(__name__)

TEXTS = {
    "en": {
        "no_error": "No error",
        "on": "On",
        "off": "Off",
        "status_fault_code": "Fault",
        "status_lock": "Burner lockout",
        "status_fault": "Boiler fault",
        "status_dhw": "DHW charging",
        "status_burning": "Burner running",
        "status_overrun": "DHW pump overrun",
        "status_idle": "Idle (no heat demand)",
        "status_standby": "Standby",
    },
    "ru": {
        "no_error": "Ошибок нет",
        "on": "Вкл.",
        "off": "Выкл.",
        "status_fault_code": "Авария",
        "status_lock": "Блокировка горелки",
        "status_fault": "Неисправность котла",
        "status_dhw": "Нагрев ГВС",
        "status_burning": "Горелка работает",
        "status_overrun": "Выбег насоса ГВС",
        "status_idle": "Ожидание (нагрев не требуется)",
        "status_standby": "Дежурный режим",
    },
}


class VitocomCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Polls the boiler through the Vitocom DAP over HTTP page."""

    def __init__(self, hass: HomeAssistant, entry: Any) -> None:
        self.entry = entry
        self.host: str = entry.data[CONF_HOST]
        self.port: int = int(entry.data.get(CONF_PORT, DEFAULT_PORT))
        self.participant: int = int(entry.data.get(CONF_PARTICIPANT, DEFAULT_PARTICIPANT))
        self.anlage: int = int(entry.data.get(CONF_ANLAGE, DEFAULT_ANLAGE))
        self.batch: int = int(entry.options.get(CONF_BATCH, DEFAULT_BATCH))
        self.slow_factor: int = max(1, int(entry.options.get(CONF_SLOW_FACTOR, DEFAULT_SLOW_FACTOR)))
        interval = int(
            entry.options.get(
                CONF_SCAN_INTERVAL, entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            )
        )

        self.client = AsyncDapClient(
            async_get_clientsession(hass),
            self.host,
            self.port,
            DEFAULT_PATH,
            self.participant,
            self.anlage,
            batch=self.batch,
        )
        self._cycle = 0
        self._raw: dict[str, bytes] = {}
        self._slow_signatures = read_signatures(slow=True)
        self._fast_signatures = read_signatures(slow=False)
        self.language: str = hass.config.language if hass.config.language in TEXTS else "en"

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=interval),
            config_entry=entry,
        )

    # ------------------------------------------------------------------ poll
    async def _async_update_data(self) -> dict[str, Any]:
        try:
            raw = await self.client.read_many(self._fast_signatures)
            if self._cycle % self.slow_factor == 0:
                raw.update(await self.client.read_many(self._slow_signatures))
                await self._read_error_memories()
        except DapError as err:
            raise UpdateFailed(str(err)) from err
        except (aiohttp.ClientError, TimeoutError, OSError) as err:
            raise UpdateFailed("Vitocom is not reachable: %s" % err) from err

        self._cycle += 1
        for key, spec in POINTS.items():
            if spec.get("conv") == "Agg":
                continue
            sig = (spec.get("addr"), spec.get("len"))
            if sig in raw:
                self._raw[key] = raw[sig]

        data: dict[str, Any] = {}
        for key, spec in POINTS.items():
            if spec.get("conv") == "Agg":
                continue
            value = self._raw.get(key)
            if value is None:
                continue
            data[key] = self._decode(key, spec, value)
        data.update(self._aggregates())
        return data

    async def _read_error_memories(self) -> None:
        """Read the 10 controller error slots (the 20 burner slots are normal points)."""
        sigs = [(ctrl_error_slot_addr(i), 9) for i in range(10)]
        try:
            extra = await self.client.read_many(sigs)
        except DapError as err:  # pragma: no cover - non fatal
            _LOGGER.debug("controller error memory read failed: %s", err)
            return
        for i, sig in enumerate(sigs):
            if sig in extra:
                self._raw["ctrl_error_%d" % i] = extra[sig]

    # ---------------------------------------------------------------- decode
    def _decode(self, key: str, spec: dict[str, Any], value: bytes) -> dict[str, Any]:
        decoded = decode_value(value, spec, self.language)
        return {"raw": value, "value": decoded, "display": self.display_value(spec, decoded)}

    def _t(self, key: str, default: str) -> str:
        return TEXTS.get(self.language, TEXTS["en"]).get(key, default)

    def display_value(self, spec: dict[str, Any], decoded: Any) -> str:
        """Human readable text for a decoded value (translated labels/options)."""
        if isinstance(decoded, dict) and "is_error" in decoded:  # error history slot
            if not decoded.get("is_error"):
                return self._t("no_error", "No error")
            dt = decoded.get("dt")
            when = dt.strftime("%d.%m.%Y %H:%M:%S") if dt else ""
            return ("%s · 0x%s — %s" % (when, decoded["hex"], decoded["desc"])).strip(" ·—")
        labels = spec.get("labels")
        if labels and isinstance(decoded, (bool, int)):
            entry = labels.get(int(decoded))
            if isinstance(entry, dict):
                return entry.get(self.language) or entry.get("en") or str(decoded)
            if isinstance(entry, str):
                return entry
        if isinstance(decoded, bool):
            return self._t("on", "On") if decoded else self._t("off", "Off")
        if decoded is None:
            return ""
        return str(decoded)

    # ------------------------------------------------------------ aggregates
    def _aggregates(self) -> dict[str, Any]:
        fault_code = 0
        raw_alarm = self._raw.get("active_fault_code")
        if raw_alarm and len(raw_alarm) >= 29:
            fault_code = raw_alarm[28]
        raw_lock = self._raw.get("burner_lock")
        lock = bool(raw_lock and len(raw_lock) > 41 // 8 and raw_lock[41 // 8] >> (41 % 8) & 1)
        raw_relay = self._raw.get("relay_fault")
        relay = bool(raw_relay and len(raw_relay) >= 2 and raw_relay[1] >> 7 & 1)
        is_fault = bool(fault_code or lock or relay)

        raw_flame = self._raw.get("burner_flame")
        flame = bool(raw_flame and raw_flame[0] >> 2 & 1)
        modulation = None
        if self._raw.get("burner_modulation"):
            modulation = round(self._raw["burner_modulation"][0] / 2.0)
        dhw_status = self._raw["dhw_status"][0] if self._raw.get("dhw_status") else 0
        raw_m1 = self._raw.get("mode_m1")
        raw_m2 = self._raw.get("mode_m2")
        m1 = raw_m1[1] if raw_m1 and len(raw_m1) > 1 else 0
        m2 = raw_m2[1] if raw_m2 and len(raw_m2) > 1 else 0

        if is_fault:
            if fault_code:
                status = "%s 0x%02X" % (self._t("status_fault_code", "Fault"), fault_code)
            elif lock:
                status = self._t("status_lock", "Burner lockout")
            else:
                status = self._t("status_fault", "Boiler fault")
        elif flame:
            mod = " · %d%%" % modulation if modulation else ""
            if dhw_status == 1:
                status = self._t("status_dhw", "DHW charging") + mod
            else:
                status = self._t("status_burning", "Burner running") + mod
        elif dhw_status == 2:
            status = self._t("status_overrun", "DHW pump overrun")
        elif m1 in (1, 2, 3) or m2 in (1, 2, 3):
            status = self._t("status_idle", "Idle (no heat demand)")
        else:
            status = self._t("status_standby", "Standby")

        fa_slots = []
        for i in range(1, 21):
            info = parse_error_slot(self._raw.get("error_history_%d" % i), self.language, burner=True)
            info["slot"] = i
            info["source"] = "burner"
            fa_slots.append(info)
        ctrl_slots = []
        for i in range(10):
            info = parse_error_slot(self._raw.get("ctrl_error_%d" % i), self.language, burner=False)
            info["slot"] = i + 1
            info["source"] = "controller"
            ctrl_slots.append(info)
        real = [s for s in ctrl_slots if s["is_error"]] + [s for s in fa_slots if s["is_error"]]

        timeline: list[dict[str, Any]] = []
        for s in ctrl_slots:
            if s["is_error"]:
                timeline.append(self._slot_dict(s))
        for idx, s in enumerate(fa_slots):
            if s["is_error"]:
                timeline.append(self._slot_dict(s))
            elif s["dt"] and idx + 1 < len(fa_slots) and fa_slots[idx + 1]["is_error"]:
                d = self._slot_dict(s)
                d["cleared_after"] = fa_slots[idx + 1]["hex"]
                timeline.append(d)

        if real:
            top = real[0]
            when = top["dt"].strftime("%d.%m.%Y %H:%M:%S") if top["dt"] else ""
            last_error = "%s · 0x%s — %s" % (when, top["hex"], top["desc"])
        else:
            last_error = self._t("no_error", "No error")

        return {
            "boiler_fault": {
                "raw": None,
                "value": is_fault,
                "display": self._t("on", "On") if is_fault else self._t("off", "Off"),
            },
            "boiler_status": {"raw": None, "value": status, "display": status},
            "error_count": {"raw": None, "value": len(real), "display": str(len(real))},
            "error_last": {"raw": None, "value": last_error, "display": last_error},
            "error_timeline": {"raw": None, "value": timeline, "display": str(len(timeline))},
        }

    @staticmethod
    def _slot_dict(slot: dict[str, Any]) -> dict[str, Any]:
        dt = slot.get("dt")
        return {
            "slot": slot.get("slot"),
            "source": slot.get("source"),
            "code": slot.get("code"),
            "hex": slot.get("hex"),
            "dt": dt.strftime("%d.%m.%Y %H:%M:%S") if dt else None,
            "desc": slot.get("desc"),
        }

    # ----------------------------------------------------------------- write
    async def async_write(self, key: str, payload: Any) -> None:
        """Write a value to the boiler and refresh the state."""
        spec = POINTS[key]
        raw = encode_value(spec, payload)
        ok = await self.client.write(spec["addr"], spec["len"], raw)
        if not ok:
            raise DapError("boiler did not acknowledge the write of %s" % key)
        self._raw[key] = raw
        new_val = await self.client.read(spec["addr"], spec["len"])
        if new_val is not None:
            self._raw[key] = new_val
        data = dict(self.data or {})
        data[key] = self._decode(key, spec, self._raw[key])
        data.update(self._aggregates())
        self.async_set_updated_data(data)
