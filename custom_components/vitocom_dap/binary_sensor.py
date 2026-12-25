"""Binary sensor platform for the Vitocom DAP integration."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import VitocomCoordinator
from .dap import POINTS
from .entity import VitocomEntity


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    """Create the binary sensors (boiler fault)."""
    coordinator: VitocomCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        VitocomBinarySensor(coordinator, key)
        for key, spec in POINTS.items()
        if spec.get("kind") == "binary_sensor"
    ]
    async_add_entities(entities)


class VitocomBinarySensor(VitocomEntity, BinarySensorEntity):
    """A boolean state of the boiler (e.g. boiler fault)."""

    def __init__(self, coordinator: VitocomCoordinator, key: str) -> None:
        super().__init__(coordinator, key)
        if self.spec.get("dcls"):
            self._attr_device_class = self.spec["dcls"]

    @property
    def is_on(self) -> bool | None:
        state = self._state
        if not state:
            return None
        return bool(state.get("value"))
