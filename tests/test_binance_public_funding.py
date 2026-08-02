from __future__ import annotations

import json
import unittest
import urllib.parse

from alpha_engine.binance_public_funding import MAX_GAP_MS, _parse_page, fetch_symbol


class BinancePublicFundingTests(unittest.TestCase):
    def test_fetch_symbol_paginates_without_duplicates(self) -> None:
        start = 1_000_000
        timestamps = [start + index * MAX_GAP_MS for index in range(5)]

        def transport(url: str) -> bytes:
            query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            cursor = int(query["startTime"][0])
            rows = [
                {
                    "symbol": "BTCUSD_PERP",
                    "fundingTime": value,
                    "fundingRate": "0.0001",
                    "markPrice": "100.0",
                }
                for value in timestamps
                if value >= cursor
            ][:2]
            return json.dumps(rows).encode()

        observed, rates, marks, pages = fetch_symbol(
            "BTCUSD_PERP",
            start_ms=start,
            end_ms_exclusive=timestamps[-1] + MAX_GAP_MS,
            transport=transport,
        )
        self.assertEqual(observed.tolist(), timestamps)
        self.assertEqual(rates.tolist(), [0.0001] * 5)
        self.assertEqual(marks.tolist(), [100.0] * 5)
        self.assertEqual(len(pages), 4)

    def test_parse_page_rejects_wrong_symbol(self) -> None:
        raw = json.dumps(
            [
                {
                    "symbol": "ETHUSD_PERP",
                    "fundingTime": 100,
                    "fundingRate": "0.1",
                    "markPrice": "100",
                }
            ]
        ).encode()
        with self.assertRaisesRegex(ValueError, "symbol"):
            _parse_page(raw, "BTCUSD_PERP", 0, 200)

    def test_parse_page_preserves_empty_historical_mark_as_missing(self) -> None:
        raw = json.dumps(
            [
                {
                    "symbol": "BTCUSD_PERP",
                    "fundingTime": 100,
                    "fundingRate": "0.0001",
                    "markPrice": "",
                }
            ]
        ).encode()
        parsed = _parse_page(raw, "BTCUSD_PERP", 0, 200)
        self.assertEqual(parsed[0][:2], (100, 0.0001))
        self.assertNotEqual(parsed[0][2], parsed[0][2])

    def test_fetch_symbol_rejects_interior_gap(self) -> None:
        rows = [
            {
                "symbol": "BTCUSD_PERP",
                "fundingTime": value,
                "fundingRate": "0.0001",
                "markPrice": "100",
            }
            for value in (0, MAX_GAP_MS * 2)
        ]
        def transport(url: str) -> bytes:
            query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            cursor = int(query["startTime"][0])
            return json.dumps(
                [row for row in rows if int(row["fundingTime"]) >= cursor]
            ).encode()

        with self.assertRaisesRegex(ValueError, "incomplete"):
            fetch_symbol(
                "BTCUSD_PERP",
                start_ms=0,
                end_ms_exclusive=MAX_GAP_MS * 3,
                transport=transport,
            )


if __name__ == "__main__":
    unittest.main()
