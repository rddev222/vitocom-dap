"""Constants for the Vitocom DAP integration."""
from __future__ import annotations

DOMAIN = "vitocom_dap"
MANUFACTURER = "Viessmann"
MODEL = "VScotHO1 via Vitocom 100 LAN1"

CONF_HOST = "host"
CONF_PORT = "port"
CONF_PARTICIPANT = "participant"
CONF_ANLAGE = "anlage"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_SLOW_FACTOR = "slow_factor"
CONF_BATCH = "batch"

DEFAULT_PORT = 80
DEFAULT_PARTICIPANT = 1
DEFAULT_ANLAGE = 1
DEFAULT_SCAN_INTERVAL = 60
DEFAULT_SLOW_FACTOR = 10
DEFAULT_BATCH = 40
DEFAULT_PATH = "/dap.php"
