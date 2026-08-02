from __future__ import annotations

import io
import unittest
import zipfile

from alpha_engine.lineage_013_data import archive_url, months, parse_funding, parse_kline


def _zip(text: str) -> bytes:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("fixture.csv", text)
    return output.getvalue()


class Lineage013DataTests(unittest.TestCase):
    def test_boundary_and_allowlist_are_exact(self) -> None:
        self.assertEqual(months()[0], "2024-01")
        self.assertEqual(months()[-1], "2025-12")
        with self.assertRaisesRegex(ValueError, "boundary"):
            archive_url("funding", "BTCUSDT", "2026-01")
        with self.assertRaisesRegex(ValueError, "allowlist"):
            archive_url("funding", "SOLUSDT", "2025-01")

    def test_funding_schema_and_interval_are_preserved(self) -> None:
        raw = _zip("calc_time,funding_interval_hours,last_funding_rate\n1704067200000,8,0.0001\n")
        parsed = parse_funding(raw, "fixture")
        self.assertEqual(parsed["interval_hours"].tolist(), [8])
        self.assertEqual(parsed["rate"].tolist(), [0.0001])

    def test_2026_kline_is_structurally_rejected(self) -> None:
        row = "1767225600000,1,1,1,1,1,0,1,1,1,1,0\n"
        with self.assertRaisesRegex(ValueError, "sealed"):
            parse_kline(_zip(row), "fixture")

    def test_2025_spot_microseconds_are_normalized_before_boundary(self) -> None:
        row = "1735686000000000,1,1,1,1,1,0,1,1,1,1,0\n"
        parsed = parse_kline(_zip(row), "fixture")
        self.assertEqual(parsed["open_time_ms"].tolist(), [1735686000000])


if __name__ == "__main__":
    unittest.main()
