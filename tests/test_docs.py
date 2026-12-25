"""Consistency checks for docs, dashboards and privacy (stdlib only)."""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "custom_components" / "vitocom_dap"))
sys.path.insert(0, str(ROOT / "tools"))

from dap.points import POINTS  # noqa: E402

ENTITY_RE = re.compile(r"\b(?:sensor|binary_sensor|number|select|date)\.[a-z0-9_]+")


class DocsTest(unittest.TestCase):
    def test_entity_table_lists_every_point(self):
        text = (ROOT / "docs" / "ENTITIES.md").read_text(encoding="utf-8")
        missing = [key for key in POINTS if "`%s`" % key not in text]
        self.assertEqual(missing, [])

    def test_dashboards_use_known_entities(self):
        import gen_dashboards as g

        known = {g.entity_id(key) for key in POINTS}
        for name in ("kotel_overview.yaml", "kotel_dash.yaml"):
            text = (ROOT / "dashboards" / name).read_text(encoding="utf-8")
            used = set(ENTITY_RE.findall(text))
            self.assertTrue(used, name)
            self.assertEqual(sorted(used - known), [], name)

    def test_readme_mentions_compatibility(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in ("VScotHO1", "Vitocom 100 LAN1", "Vitocrossal 300 CU3A", "2026.12.3", "2025.1.4"):
            self.assertIn(needle, readme)

    def test_no_personal_data(self):
        """No real LAN addresses, MACs or boiler readings from the author's house."""
        forbidden = ["192.168.0.", "b8:74:24", "B8:74:24", "aimixer", "isdm.ru"]
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts or "__pycache__" in path.parts:
                continue
            if path.resolve() == Path(__file__).resolve():
                continue
            if path.suffix not in {".py", ".md", ".json", ".yaml", ".yml", ".txt", ".ini"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for needle in forbidden:
                self.assertNotIn(needle, text, "%s contains %r" % (path, needle))


if __name__ == "__main__":
    unittest.main()
