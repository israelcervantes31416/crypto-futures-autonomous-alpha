from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_015_partial_carry import DAY_MS, HOUR_MS, build_schedule, complete_spot_marks


def _spot(days: int = 400) -> dict[str, np.ndarray]:
    start = int(np.datetime64("2020-01-01T00:00:00", "ms").astype(np.int64))
    times = start + np.arange(days * 24, dtype=np.int64) * HOUR_MS
    prices = np.exp(np.arange(days * 24) * 0.0001)
    return {
        "open_time_ms": times,
        "open": prices.copy(), "high": prices.copy(), "low": prices.copy(),
        "close": prices.copy(), "volume": np.ones_like(prices), "quote_volume": np.ones_like(prices),
    }


class Lineage015PartialCarryTests(unittest.TestCase):
    def test_nonsignal_gap_uses_only_prior_close_and_zero_volume(self) -> None:
        spot = _spot(days=2)
        keep = np.ones(spot["open_time_ms"].size, dtype=bool)
        keep[4] = False
        gapped = {key: value[keep] for key, value in spot.items()}
        completed, quality = complete_spot_marks(gapped, end_ms=int(spot["open_time_ms"][-1]))
        self.assertEqual(quality["spot_missing_hours"], 1)
        self.assertEqual(completed["close"][4], spot["close"][3])
        self.assertEqual(completed["quote_volume"][4], 0.0)

    def test_missing_daily_signal_close_fails_closed(self) -> None:
        spot = _spot(days=2)
        keep = np.ones(spot["open_time_ms"].size, dtype=bool)
        keep[23] = False
        gapped = {key: value[keep] for key, value in spot.items()}
        with self.assertRaisesRegex(ValueError, "signal close"):
            complete_spot_marks(gapped, end_ms=int(spot["open_time_ms"][-1]))

    def test_rising_daily_history_creates_monday_entry_after_warmup(self) -> None:
        schedule = build_schedule(_spot())
        entries = [time for time, state in schedule.items() if state]
        self.assertTrue(entries)
        self.assertEqual(entries[0] % DAY_MS, HOUR_MS)

    def test_signal_delay_moves_information_set_by_seven_days(self) -> None:
        spot = _spot()
        normal = build_schedule(spot)
        delayed = build_schedule(spot, delay_days=7)
        self.assertGreaterEqual(min(time for time, state in delayed.items() if state), min(time for time, state in normal.items() if state))

    def test_current_monday_intraday_price_cannot_change_schedule(self) -> None:
        spot = _spot()
        first = build_schedule(spot)
        monday = min(time for time, state in first.items() if state)
        day_start = monday - HOUR_MS
        start = int(np.searchsorted(spot["open_time_ms"], day_start))
        spot["close"][start : start + 24] *= 1000.0
        changed = build_schedule(spot)
        self.assertEqual(first[monday], changed[monday])


if __name__ == "__main__":
    unittest.main()
