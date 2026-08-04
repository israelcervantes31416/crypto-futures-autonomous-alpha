from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_013_funding_spread import HOUR_MS, aligned_funding, build_schedule


class Lineage013FundingSpreadTests(unittest.TestCase):
    def test_positive_usdt_minus_usdc_spread_shorts_usdt_after_event(self) -> None:
        events = np.arange(30, dtype=np.int64) * 8 * HOUR_MS
        usdt = np.full(30, 0.0002)
        usdc = np.zeros(30)
        schedule = build_schedule(events, usdt, usdc)
        first_fill = min(schedule)
        self.assertEqual(first_fill, int(events[20]) + HOUR_MS)
        self.assertEqual(schedule[first_fill], -1)

    def test_current_event_only_affects_next_hour_not_same_settlement(self) -> None:
        events = np.arange(30, dtype=np.int64) * 8 * HOUR_MS
        usdt = np.zeros(30)
        usdc = np.zeros(30)
        usdt[20] = 0.003
        schedule = build_schedule(events, usdt, usdc)
        self.assertNotIn(int(events[20]), schedule)
        self.assertIn(int(events[20]) + HOUR_MS, schedule)

    def test_inversion_reverses_direction_without_changing_time(self) -> None:
        events = np.arange(30, dtype=np.int64) * 8 * HOUR_MS
        usdt = np.full(30, 0.0002)
        usdc = np.zeros(30)
        normal = build_schedule(events, usdt, usdc)
        inverted = build_schedule(events, usdt, usdc, invert=True)
        first = min(normal)
        self.assertEqual(normal[first], -inverted[first])

    def test_one_day_delay_cannot_use_latest_three_events(self) -> None:
        events = np.arange(30, dtype=np.int64) * 8 * HOUR_MS
        usdt = np.zeros(30)
        usdc = np.zeros(30)
        usdt[18:21] = 0.001
        current = build_schedule(events, usdt, usdc)
        delayed = build_schedule(events, usdt, usdc, delay_hours=24)
        self.assertTrue(current)
        self.assertEqual(min(delayed) - min(current), 24 * HOUR_MS)

    def test_one_millisecond_archive_jitter_is_canonicalized(self) -> None:
        timestamps = np.arange(30, dtype=np.int64) * 8 * HOUR_MS + 16
        series = {
            "timestamp_ms": timestamps,
            "rate": np.full(30, 0.0001),
            "interval_hours": np.full(30, 8),
        }
        common, _, _ = aligned_funding("BTC", {"BTCUSDT": series, "BTCUSDC": series})
        self.assertEqual(int(common[0]), 0)
        self.assertTrue(np.all(np.diff(common) == 8 * HOUR_MS))


if __name__ == "__main__":
    unittest.main()
