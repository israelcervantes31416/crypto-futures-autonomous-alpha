from __future__ import annotations

import unittest

import numpy as np

from alpha_engine import lineage_018_momentum as module


class Lineage018MomentumTests(unittest.TestCase):
    def test_candidate_identity_is_frozen(self) -> None:
        self.assertEqual(module.CANDIDATE.candidate_id, "MH-a8b70571daec")
        self.assertEqual(module.CANDIDATE.lookback_days, 7)
        self.assertEqual(module.CANDIDATE.hold_days, 14)
        self.assertEqual(module.CANDIDATE.legs_per_side, 4)

    def test_funding_event_order_splits_boundary_from_after_entry(self) -> None:
        old_start, old_end = module.START_MS, module.END_MS
        try:
            module.START_MS = 0
            module.END_MS = 2 * module.DAY_MS
            times = np.arange(0, module.END_MS, module.HOUR_MS, dtype=np.int64)
            price = np.full(times.size, 100.0)
            hourly = {
                "open_time_ms": times, "open": price, "high": price,
                "low": price, "close": price, "turnover": np.full(times.size, 1000.0),
            }
            funding = {
                "timestamp_ms": np.asarray([0, 8 * module.HOUR_MS, 16 * module.HOUR_MS, module.DAY_MS]),
                "funding_rate": np.asarray([0.001, 0.002, 0.003, 0.004]),
            }
            result = module.aggregate_symbol(hourly, funding)
            self.assertAlmostEqual(result["funding_cash_before_exit_per_unit"][0], -0.1)
            self.assertAlmostEqual(result["funding_cash_after_entry_per_unit"][0], -0.5)
            self.assertAlmostEqual(result["funding_cash_full_per_unit"][0], -0.6)
            self.assertEqual(result["execution_open"][0], 100.0)
        finally:
            module.START_MS, module.END_MS = old_start, old_end


if __name__ == "__main__":
    unittest.main()
