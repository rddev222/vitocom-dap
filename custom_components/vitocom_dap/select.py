"""Select platform (modes) for the Vitocom DAP integration."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import VitocomCoordinator
from .dap import POINTS
from .entity import VitocomEntity


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    """Create all writable enumerations."""
    coordinator: VitocomCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        VitocomSelect(coordinator, key)
        for key, spec in POINTS.items()
        if spec.get("kind") == "select"
    ]
    async_add_entities(entities)


class VitocomSelect(VitocomEntity, SelectEntity):
    """A writable enumeration (operating mode, economy/party mode)."""

    def __init__(self, coordinator: VitocomCoordinator, key: str) -> None:
        super().__init__(coordinator, key)
        self._options = self.spec.get("options", [])
        self._attr_options = [self._label(opt) for opt in self._options]

    def _label(self, opt) -> str:
        if isinstance(opt, dict):
            return opt.get(self.coordinator.language) or opt.get("en")
        return str(opt)

    @property
    def current_option(self) -> str | None:
        state = self._state
        if not state:
            return None
        value = state.get("value")
        if isinstance(value, int) and 0 <= value < len(self._options):
            return self._label(self._options[value])
        return None

    async def async_select_option(self, option: str) -> None:
        """Write the selected option index to the boiler."""
        for idx, opt in enumerate(self._options):
            if self._label(opt) == option:
                await self.coordinator.async_write(self.key, idx)
                return
        raise ValueError("unknown option %r" % option)
