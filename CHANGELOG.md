# Changelog

## 1.0.0 (2026-12-25)

First public release.

- DAP over HTTP client for the Vitocom 100 LAN1 `/dap.php` page (`doh=1`), batched reads (40 packets per request).
- 95 VScotHO1 data points: sensors, binary sensor, numbers, selects, dates.
- Error history: 10 controller slots + 20 burner slots, decoded with the official Viessmann code texts (ru/en).
- Home Assistant config flow, options flow, coordinator with fast/slow polling.
- Standalone Python library and CLI (`tools/vitocom_dap_cli.py`).
- Fake Vitocom module for tests (`tools/fake_vitocom.py`).
- Documentation: README (ru/en), protocol description (`docs/PROTOCOL.md`), entity table (`docs/ENTITIES.md`), example dashboards (`dashboards/`), compatibility notes and disclaimers (`NOTICE.md`).
- Verified on a live Vitocrossal 300 CU3A (VScotHO1, LON `0x20CB`) with Vitocom 100 LAN1, Home Assistant 2026.12.3 and 2025.1.4.
- Expanded README (ru/en): compatibility matrix, quick `curl` check, search keywords, entity tables, automation examples.
