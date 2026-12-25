"""Config flow for the Vitocom DAP integration."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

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
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SLOW_FACTOR,
    DOMAIN,
)
from .dap import AsyncDapClient, DapError

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Optional(CONF_PORT, default=DEFAULT_PORT): vol.All(int, vol.Range(min=1, max=65535)),
        vol.Optional(CONF_PARTICIPANT, default=DEFAULT_PARTICIPANT): vol.All(
            int, vol.Range(min=1, max=127)
        ),
        vol.Optional(CONF_ANLAGE, default=DEFAULT_ANLAGE): vol.All(int, vol.Range(min=1, max=255)),
    }
)


async def _probe(hass, host: str, port: int, participant: int, anlage: int) -> None:
    """Check that the module answers and the boiler is reachable."""
    client = AsyncDapClient(
        async_get_clientsession(hass), host, port, participant=participant, anlage=anlage, timeout=30
    )
    value = await client.read("0810", 2)  # boiler temperature
    if value is None:
        raise DapError("boiler did not answer on data point 0x0810")


class VitocomDapConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the UI configuration of the integration."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Ask for the Vitocom address and verify the connection."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = int(user_input[CONF_PORT])
            participant = int(user_input[CONF_PARTICIPANT])
            anlage = int(user_input[CONF_ANLAGE])
            await self.async_set_unique_id("%s:%d" % (host, port))
            self._abort_if_unique_id_configured()
            try:
                await _probe(self.hass, host, port, participant, anlage)
            except DapError as err:
                _LOGGER.warning("Vitocom probe failed: %s", err)
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error while probing Vitocom")
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(
                    title="Viessmann boiler (%s)" % host,
                    data={
                        CONF_HOST: host,
                        CONF_PORT: port,
                        CONF_PARTICIPANT: participant,
                        CONF_ANLAGE: anlage,
                    },
                )
        return self.async_show_form(step_id="user", data_schema=STEP_USER_DATA_SCHEMA, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Return the options flow."""
        return VitocomDapOptionsFlow(config_entry)


class VitocomDapOptionsFlow(config_entries.OptionsFlow):
    """Options: poll interval, slow point factor, batch size."""

    def __init__(self, config_entry) -> None:
        self.config_entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Show and store the polling options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        options = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_SCAN_INTERVAL,
                    default=options.get(
                        CONF_SCAN_INTERVAL,
                        self.config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                    ),
                ): vol.All(int, vol.Range(min=10, max=3600)),
                vol.Optional(
                    CONF_SLOW_FACTOR,
                    default=options.get(CONF_SLOW_FACTOR, DEFAULT_SLOW_FACTOR),
                ): vol.All(int, vol.Range(min=1, max=100)),
                vol.Optional(
                    CONF_BATCH,
                    default=options.get(CONF_BATCH, DEFAULT_BATCH),
                ): vol.All(int, vol.Range(min=1, max=60)),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
