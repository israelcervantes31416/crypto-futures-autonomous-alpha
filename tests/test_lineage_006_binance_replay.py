from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_005_carry_replay import DAY_MS
from alpha_engine.lineage_006_binance_replay import (
    _crosscheck_static_funding,
    _daily_funding,
)


class Lineage006BinanceReplayTests(unittest.TestCase):
    def test_static_api_crosscheck_accepts_exact_overlap(self) -> None:
        count = _crosscheck_static_funding(
            np.asarray([100, 200]),
            np.asarray([0.1, -0.2]),
            np.asarray([50, 100, 200, 300]),
            np.asarray([0.0, 0.1, -0.2, 0.3]),
        )
        self.assertEqual(count, 2)

    def test_static_api_crosscheck_rejects_rate_drift(self) -> None:
        with self.assertRaisesRegex(ValueError, "disagreement"):
            _crosscheck_static_funding(
                np.asarray([100]),
                np.asarray([0.1]),
                np.asarray([100]),
                np.asarray([0.2]),
            )

    def test_midnight_jitter_is_not_after_open(self) -> None:
        days = np.asarray([0, DAY_MS], dtype=np.int64)
        timestamps = np.asarray([7, 8 * 60 * 60 * 1000, DAY_MS + 71])
        rates = np.asarray([1.0, 2.0, 3.0])
        totals, after = _daily_funding(timestamps, rates, days)
        np.testing.assert_allclose(totals, [3.0, 3.0])
        np.testing.assert_allclose(after, [2.0, 0.0])


if __name__ == "__main__":
    unittest.main()
