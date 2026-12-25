"""Sensor platform for the Vitocom DAP integration."""
from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import VitocomCoordinator
from .dap import POINTS
from .entity import VitocomEntity

TEXT_CONVS = {"ErrHis", "AlarmActive", "DateBCD", "DateTimeBCD", "Hex"}


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    """Create all read-only data point sensors."""
    coordinator: VitocomCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        VitocomSensor(coordinator, key)
        for key, spec in POINTS.items()
        if spec.get("kind", "sensor") == "sensor"
    ]
    async_add_entities(entities)


class VitocomSensor(VitocomEntity, SensorEntity):
    """A read-only data point of the boiler."""

    def __init__(self, coordinator: VitocomCoordinator, key: str) -> None:
        super().__init__(coordinator, key)
        spec = self.spec
        if spec.get("unit"):
            self._attr_native_unit_of_measurement = spec["unit"]
        if spec.get("dcls"):
            self._attr_device_class = spec["dcls"]
        if spec.get("scls"):
            self._attr_state_class = spec["scls"]
        elif (
            spec.get("conv") not in TEXT_CONVS
            and spec.get("conv") != "Agg"
            and not spec.get("labels")
        ):
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> Any:
        state = self._state
        if not state:
            return None
        value = state.get("value")
        if isinstance(value, dict):  # error history slot
            if not value.get("is_error"):
                return None
            return state.get("display")
        if isinstance(value, bool):
            return state.get("display")
        return value

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        attrs = super().extra_state_attributes
        state = self._state
        if attrs is not None and state and isinstance(state.get("value"), dict):
            slot = state["value"]
            attrs.update(
                {
                    "code": slot.get("code"),
                    "code_hex": slot.get("hex"),
                    "error_time": slot["dt"].isoformat() if slot.get("dt") else None,
                    "description": slot.get("desc"),
                    "is_error": slot.get("is_error"),
                }
            )
        return attrs
