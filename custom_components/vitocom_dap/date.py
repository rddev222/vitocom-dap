"""Date platform (holiday dates) for the Vitocom DAP integration."""
from __future__ import annotations

from datetime import date

from homeassistant.components.date import DateEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import VitocomCoordinator
from .dap import POINTS
from .entity import VitocomEntity


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    """Create the holiday date entities."""
    coordinator: VitocomCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        VitocomDate(coordinator, key)
        for key, spec in POINTS.items()
        if spec.get("kind") == "date"
    ]
    async_add_entities(entities)


class VitocomDate(VitocomEntity, DateEntity):
    """A writable date (holiday start/end)."""

    @property
    def native_value(self) -> date | None:
        state = self._state
        if not state:
            return None
        value = state.get("value")
        if isinstance(value, str):
            try:
                return date.fromisoformat(value)
            except ValueError:
                return None
        return None

    async def async_set_value(self, value: date) -> None:
        """Write the date to the boiler."""
        await self.coordinator.async_write(self.key, value.isoformat())
