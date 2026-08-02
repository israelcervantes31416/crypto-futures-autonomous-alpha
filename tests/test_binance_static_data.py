from __future__ import annotations

import unittest

from alpha_engine.binance_static_data import _month_range, _parse_funding, _parse_kline


class BinanceStaticDataTests(unittest.TestCase):
    def test_month_range_is_end_exclusive(self) -> None:
        self.assertEqual(_month_range("2022-11", "2023-02"), ["2022-11", "2022-12", "2023-01"])

    def test_parse_funding_requires_exact_header(self) -> None:
        rows = [
            ["calc_time", "funding_interval_hours", "last_funding_rate"],
            ["100", "8", "0.0001"],
        ]
        self.assertEqual(_parse_funding(rows, "fixture"), {100: 0.0001})
        with self.assertRaisesRegex(ValueError, "schema"):
            _parse_funding([["bad", "header", "row"]], "fixture")

    def test_parse_kline_rejects_invalid_ohlc(self) -> None:
        valid = [["100", "10", "12", "9", "11", "5", "0", "50", "1", "0", "0", "0"]]
        self.assertIn(100, _parse_kline(valid, "fixture"))
        invalid = [["100", "0", "12", "9", "11", "5", "0", "50", "1", "0", "0", "0"]]
        with self.assertRaisesRegex(ValueError, "invalid"):
            _parse_kline(invalid, "fixture")


if __name__ == "__main__":
    unittest.main()
