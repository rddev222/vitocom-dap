"""Base entity for the Vitocom DAP integration."""
from __future__ import annotations

from typing import Any

from homeassistant.const import EntityCategory
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, MODEL
from .coordinator import VitocomCoordinator
from .dap import POINTS


class VitocomEntity(CoordinatorEntity[VitocomCoordinator]):
    """Common behaviour of all Vitocom DAP entities."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: VitocomCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self.key = key
        self.spec: dict[str, Any] = POINTS[key]
        self._attr_unique_id = "%s_%s" % (coordinator.entry.entry_id, key)
        self._attr_translation_key = key
        self._attr_icon = self.spec.get("icon")
        cat = self.spec.get("cat")
        if cat in ("config", "diagnostic"):
            self._attr_entity_category = EntityCategory(cat)

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.entry.entry_id)},
            name="Viessmann boiler",
            manufacturer=MANUFACTURER,
            model=MODEL,
            configuration_url="http://%s/dap.php" % self.coordinator.host,
        )

    @property
    def available(self) -> bool:
        return super().available and self.key in (self.coordinator.data or {})

    @property
    def _state(self) -> dict[str, Any] | None:
        return (self.coordinator.data or {}).get(self.key)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        state = self._state
        if not state:
            return None
        attrs: dict[str, Any] = {"data_point": self.spec.get("addr")}
        if self.key == "error_last":
            timeline = (self.coordinator.data or {}).get("error_timeline", {}).get("value", [])
            attrs["timeline"] = timeline
        return attrs
