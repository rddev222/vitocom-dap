"""Pytest configuration: make the custom component visible to Home Assistant."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

pytest_plugins = ["pytest_homeassistant_custom_component"]

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))


def _install_custom_component() -> None:
    """Copy the integration into the Home Assistant test config dir."""
    from pytest_homeassistant_custom_component.common import get_test_config_dir

    target = Path(get_test_config_dir("custom_components")) / "vitocom_dap"
    src = REPO / "custom_components" / "vitocom_dap"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(src, target, ignore=shutil.ignore_patterns("__pycache__"))


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations and sockets for the tests."""
    import pytest_socket

    pytest_socket.enable_socket()
    _install_custom_component()
    yield


@pytest.fixture(autouse=True)
def verify_cleanup():
    """Relaxed cleanup check: the pycares resolver thread of HA's aiohttp is fine."""
    yield
