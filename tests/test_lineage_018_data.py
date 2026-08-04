from __future__ import annotations

import unittest
from unittest.mock import patch

import numpy as np

from alpha_engine import lineage_018_data


class Lineage018DataTests(unittest.TestCase):
    def test_frozen_boundary_excludes_2026(self) -> None:
        self.assertEqual(str(np.datetime64(lineage_018_data.START_MS, "ms")), "2021-12-01T00:00:00.000")
        self.assertEqual(str(np.datetime64(lineage_018_data.END_MS, "ms")), "2025-12-08T00:00:00.000")

    def test_symbol_allowlist_fails_closed(self) -> None:
        with self.assertRaisesRegex(ValueError, "allowlist"):
            lineage_018_data.fetch_symbol("NOTUSDT")

    def test_fetch_uses_hourly_linear_identity(self) -> None:
        start = lineage_018_data.START_MS
        end = lineage_018_data.END_MS
        original_start, original_end = start, end
        try:
            lineage_018_data.START_MS = 0
            lineage_018_data.END_MS = 3 * lineage_018_data.HOUR_MS

            def fake_request(params: dict[str, str | int]) -> dict[str, object]:
                self.assertEqual(params["category"], "linear")
                self.assertEqual(params["interval"], "60")
                rows = [
                    [str(2 * lineage_018_data.HOUR_MS), "1", "2", "0.5", "1.5", "10", "15"],
                    [str(lineage_018_data.HOUR_MS), "1", "2", "0.5", "1.5", "10", "15"],
                    ["0", "1", "2", "0.5", "1.5", "10", "15"],
                ]
                return {"retCode": 0, "result": {"category": "linear", "symbol": "BTCUSDT", "list": rows}}

            with patch.object(lineage_018_data, "_request", side_effect=fake_request):
                arrays, requests = lineage_018_data.fetch_symbol("BTCUSDT")
            self.assertEqual(requests, 1)
            np.testing.assert_array_equal(arrays["open_time_ms"], [0, lineage_018_data.HOUR_MS, 2 * lineage_018_data.HOUR_MS])
        finally:
            lineage_018_data.START_MS = original_start
            lineage_018_data.END_MS = original_end


if __name__ == "__main__":
    unittest.main()
