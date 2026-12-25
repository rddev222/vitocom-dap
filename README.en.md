# Vitocom DAP — local control of a Viessmann VScotHO1 boiler for Home Assistant

A Home Assistant custom integration and a standalone Python library that read
and control a **Viessmann** boiler with a **VScotHO1** controller (Vitotronic 200
type HO1/HO1A/HO1B) **locally — no Viessmann cloud, no login, no firmware
update**. Data goes through the undocumented `/dap.php` page of the
**Vitocom 100 LAN1** module, which speaks DAP over HTTP to the boiler's LON bus.

- **No cloud, no login.** `http://<vitocom>/dap.php` with the `doh=1` flag works out of the box.
- **95 boiler data points**: circuit and DHW temperatures, burner, pumps, modes, setpoints, heating curves, holiday dates, error history.
- **Writable setpoints** verified by read-back: operating modes, temperatures, curves, DHW, holidays.
- **Error code descriptions** in English and Russian (108 controller + 61 burner codes from Vitosoft).
- **Fully local**: plain HTTP polling in your LAN, `iot_class: local_polling`, no external dependencies.

> Independent community project. Not affiliated with or endorsed by Viessmann;
> it relies on an undocumented page of the Vitocom module. See [NOTICE.md](NOTICE.md).

## Compatibility

### Verified on live hardware

| Component | Value |
|---|---|
| Boiler controller | **VScotHO1**, LON identification `0x20CB`, LON participant 1 |
| Boiler | **Vitocrossal 300 CU3A** (Vitotronic 200, type HO1B) |
| Communication module | **Vitocom 100 LAN1** (platform `VIE601`), software packages `vclonfw 1.15-2`, `vitocom 3.03-1` |
| Home Assistant | **2026.12.3** (live HAOS 18.4) and **2025.1.4** (automated tests) |
| Python | 3.12 |

### Expected to work

Controllers with LON identification **`0x20CB` (VScotHO1)** — the **Vitotronic 200
type HO1 / HO1A / HO1B** family. These are used on e.g. **Vitocrossal 300 CU3A**,
**Vitodens 200-W B2HA** and other Viessmann boilers with Vitotronic 200 HO1
controls. The exact set of available points differs between boilers and
controller software versions: the integration reads 95 verified points, and
points missing on your controller simply stay `unknown`.

Related controllers **VScotHC1 (`0x20C9`)** and **VScotHC2 (`0x20CA`)** share the
LON bus and similar addresses but were **not tested** — partial operation is
possible.

### Requirements

- A **Vitocom 100 LAN1** module connected to the boiler's LON bus and reachable over HTTP (port 80).
- Free access to `http://<vitocom>/dap.php` (no login required).
- Home Assistant 2024.1 or newer (2025.1+ recommended).

### Not supported

- **Vitogate 200/300**, **Vitocom 100 GSM**, **Vitocom 300** — different web UI and logic.
- Boilers without a LON bus / LON module.
- Viessmann cloud integrations (ViCare/Vitodata) — not used and not required.

## Installation

### HACS (custom repository)

1. HACS → Integrations → ⋮ → *Custom repositories* → add this repository (category *Integration*).
2. Install **Vitocom DAP (Viessmann VScotHO1)** and restart Home Assistant.

### Manual

Copy `custom_components/vitocom_dap` to `<config>/custom_components/` and restart HA.

## Setup

**Settings → Devices & services → Add integration → Vitocom DAP (Viessmann VScotHO1)**.

| Field | Default | Description |
|---|---|---|
| Module address | — | IP address or hostname of the Vitocom 100 LAN1 |
| Port | `80` | Web server port of the module |
| Boiler LON participant | `1` | LON participant number (usually 1 — boiler, 63/99 — the module itself) |
| Plant number (Anlage) | `1` | Plant number used in the LON frames |

The integration probes the link on setup by reading the boiler temperature
(`0x0810`) and reports an error if the module or the boiler does not answer.

The **Configure** button opens polling options:

| Option | Default | Description |
|---|---|---|
| Scan interval | `60` s | How often fast points are polled (10–3600 s) |
| Slow point factor | `10` | Counters, clock, error history and holidays are read every N cycles |
| Batch size | `40` | Points per HTTP request (1–60) |

## Entities

All entities belong to one device **Viessmann boiler** and have Russian and
English names, icons and `config`/`diagnostic` categories.

| Platform | Count | Examples |
|---|---:|---|
| `sensor` | 72 | Boiler temperature, flow temperatures, DHW, outdoor, flue gas, burner modulation, burner hours/starts, boiler clock, 20 error history slots, "Boiler status", "Last error" |
| `binary_sensor` | 1 | **Boiler fault** (`device_class: problem`) |
| `number` | 12 | Normal/reduced/party room temperatures, DHW setpoint, max boiler temperature, heating curve slope and shift |
| `select` | 6 | Operating mode (Off / DHW only / Heating and DHW / Constant reduced / Constant normal), economy mode, party mode |
| `date` | 4 | Holiday start and end for circuits 1 and 2 |

The full table of all 95 points (LON addresses, units, writability) is in
[docs/ENTITIES.md](docs/ENTITIES.md) (generated from the code).

### Example dashboards

Russian-language example dashboards are included:

- `dashboards/kotel_dash.yaml` — detailed section: summary, control, sensors, errors and logbook;
- `dashboards/kotel_overview.yaml` — compact card for the main dashboard.

## Standalone library and CLI

`custom_components/vitocom_dap/dap` is pure Python (standard library only):

```python
from dap import DapClient, POINTS, decode_value

client = DapClient("192.168.1.100")
raw = client.read("0810", 2)
print(decode_value(raw, POINTS["boiler_temp"]))   # 70.0
client.write("6300", 1, bytes([52]))              # DHW setpoint 52 °C
```

CLI: `python3 tools/vitocom_dap_cli.py --host 192.168.1.100 all`.

## How it works

```mermaid
flowchart TD
    A["Home Assistant"] -->|"coordinator, 60 s poll"| B["vitocom_dap integration"]
    B -->|"HTTP POST hexstr + doh=1"| C["/dap.php on Vitocom 100 LAN1"]
    C -->|"DAP over HTTP"| D["LON bus: module (TN 63), boiler (TN 1)"]
    D -->|"LDA 00 01 addr len"| E["VScotHO1 controller"]
    E -->|"answer 10 8A ..."| D
```

DAP over HTTP header (8 bytes): protocol version (1), request id (BE), flags,
timeout (BE), packet count, length of the first packet; then packet 1 and, for
every further packet, a length byte followed by the packet. A packet is a LON
frame `10 0A <plant> <participant> 01 <len> | <LDA>`; read is
`00 01 <addr_hi> <addr_lo> <len>`, write is `00 02 <addr_hi> <addr_lo> <len> <value>`.
One HTTP request carries 40–60 packets, so a full poll takes seconds.

See [docs/PROTOCOL.md](docs/PROTOCOL.md) for the full protocol description.

## Known controller quirks

- Operating modes are written to `0x2323` / `0x3323` (`BedienteilBA_GWGA1/M2`).
- The party flag (`0x2303`) acknowledges a write but reads back `00`; the internal flow setpoint does change.
- Error history lives in two non-volatile memories: 10 controller slots (`0x7507…0x7558`) and 20 burner slots (`0x7590…0x763B`), 9 bytes each (code + BCD date). Both are read.

## Tests

```bash
python3 tests/test_protocol.py
python3 tests/test_client.py
python3 tools/fake_vitocom.py --port 8089
pip install pytest pytest-asyncio pytest-homeassistant-custom-component
pytest -q          # all 31 tests, including 3 Home Assistant tests
```

## License

MIT — see [LICENSE](LICENSE). Notes and disclaimers — [NOTICE.md](NOTICE.md).
