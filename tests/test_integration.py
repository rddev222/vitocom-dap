"""Home Assistant integration tests (need pytest-homeassistant-custom-component).

Run with::

    pytest -q tests/test_integration.py
"""
from __future__ import annotations

import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import fake_vitocom  # noqa: E402

DOMAIN = "vitocom_dap"


@pytest.fixture
async def fake_module(hass):
    """Start the fake Vitocom module on a free port (sockets allowed)."""
    import pytest_socket

    pytest_socket.enable_socket()
    state = fake_vitocom.FakeState()
    server = fake_vitocom.serve(0, state)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield {"port": port, "state": state}
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)
    # close the shared aiohttp connector so the pycares resolver thread stops
    from homeassistant.helpers.aiohttp_client import async_get_clientsession

    connector = async_get_clientsession(hass).connector
    resolver = getattr(connector, "_resolver", None)
    await connector.close()
    if resolver is not None:
        close = getattr(resolver, "close", None)
        if close is not None:
            res = close()
            if hasattr(res, "__await__"):
                await res



async def _setup(hass, port):
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"host": "127.0.0.1", "port": port, "participant": 1, "anlage": 1},
        options={"scan_interval": 3600, "slow_factor": 10, "batch": 40},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_setup_and_entities(hass, fake_module):
    """The integration sets up and creates entities for the fake boiler."""
    entry = await _setup(hass, fake_module["port"])
    assert entry.state.name == "LOADED"

    states = hass.states.async_all()
    assert len(states) > 60

    boiler = hass.states.get("sensor.viessmann_boiler_boiler_temperature")
    assert boiler is not None
    assert float(boiler.state) == 70.0

    fault = hass.states.get("binary_sensor.viessmann_boiler_boiler_fault")
    assert fault is not None
    assert fault.state == "off"


async def test_write_number_and_select(hass, fake_module):
    """Numbers and selects write to the boiler and read back."""
    await _setup(hass, fake_module["port"])

    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.viessmann_boiler_setpoint_temperature_circuit_1", "value": 21},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert ("2306", bytes([21])) in fake_module["state"].writes

    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.viessmann_boiler_operating_mode_circuit_1", "option": "DHW only"},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert ("2323", bytes([1])) in fake_module["state"].writes


async def test_error_history(hass, fake_module):
    """Error history slots are decoded and summarised."""
    await _setup(hass, fake_module["port"])

    count = hass.states.get("sensor.viessmann_boiler_errors_in_history")
    assert count is not None
    assert count.state == "1"

    last = hass.states.get("sensor.viessmann_boiler_last_error_in_history")
    assert last is not None
    assert "0x5A" in last.state
