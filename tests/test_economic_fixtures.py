from __future__ import annotations

import json
import unittest
from pathlib import Path

from alpha_engine.fixture_runner import evaluate_fixture


class EconomicFixtureTests(unittest.TestCase):
    def test_all_declared_fixtures(self) -> None:
        manifest_path = Path("fixtures/economic/manifest.json")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["fixture_count"], 30)
        for entry in manifest["fixtures"]:
            with self.subTest(fixture=entry["id"]):
                fixture = json.loads(
                    (manifest_path.parent / entry["file"]).read_text(encoding="utf-8")
                )
                result = evaluate_fixture(fixture)
                self.assertEqual(result["fixture_id"], entry["id"])


if __name__ == "__main__":
    unittest.main()
