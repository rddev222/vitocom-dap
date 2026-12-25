"""Number platform (setpoints) for the Vitocom DAP integration."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import VitocomCoordinator
from .dap import POINTS
from .entity import VitocomEntity


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    """Create all writable numeric setpoints."""
    coordinator: VitocomCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        VitocomNumber(coordinator, key)
        for key, spec in POINTS.items()
        if spec.get("kind") == "number"
    ]
    async_add_entities(entities)


class VitocomNumber(VitocomEntity, NumberEntity):
    """A writable numeric setpoint of the boiler."""

    def __init__(self, coordinator: VitocomCoordinator, key: str) -> None:
        super().__init__(coordinator, key)
        spec = self.spec
        self._attr_native_min_value = spec["min"]
        self._attr_native_max_value = spec["max"]
        self._attr_native_step = spec["step"]
        self._attr_mode = NumberMode.BOX
        if spec.get("unit"):
            self._attr_native_unit_of_measurement = spec["unit"]
        if spec.get("dcls"):
            self._attr_device_class = spec["dcls"]

    @property
    def native_value(self) -> float | None:
        state = self._state
        if not state:
            return None
        value = state.get("value")
        return float(value) if isinstance(value, (int, float)) else None

    async def async_set_native_value(self, value: float) -> None:
        """Write the new setpoint to the boiler."""
        payload: float | int = int(round(value)) if float(self._attr_native_step).is_integer() else value
        await self.coordinator.async_write(self.key, payload)
