from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_012_slow_reversal import DAY_MS, cohort_weights, replay


def _panel(days: int = 500, symbols: int = 12) -> dict[str, np.ndarray]:
    day_ms = np.arange(days, dtype=np.int64) * DAY_MS
    slopes = np.linspace(-0.0015, 0.0015, symbols)
    close = 100.0 * np.exp(np.arange(days)[:, None] * slopes[None, :])
    volume = np.full_like(close, 100_000_000.0)
    zero = np.zeros_like(close)
    return {
        "day_ms": day_ms,
        "symbols": np.asarray([f"S{index:02d}" for index in range(symbols)]),
        "membership": np.ones_like(close, dtype=np.bool_),
        "execution_open": close.copy(),
        "close": close,
        "quote_volume": volume,
        "funding_cash_full_per_unit": zero.copy(),
        "funding_cash_after_entry_per_unit": zero.copy(),
        "funding_cash_before_exit_per_unit": zero.copy(),
    }


class Lineage012SlowReversalTests(unittest.TestCase):
    def test_reversal_longs_losers_and_shorts_winners(self) -> None:
        data = _panel()
        weights, diagnostic = cohort_weights(data, 200, np.zeros(12))
        self.assertGreater(diagnostic["selected"], 0)
        returns = data["close"][192] / data["close"][136] - 1.0
        self.assertLess(float(np.mean(returns[weights > 0])), float(np.mean(returns[weights < 0])))
        self.assertAlmostEqual(float(weights.sum()), 0.0, places=12)

    def test_inversion_exactly_reverses_uncapped_new_cohort(self) -> None:
        data = _panel()
        normal, _ = cohort_weights(data, 200, np.zeros(12))
        inverted, _ = cohort_weights(data, 200, np.zeros(12), invert=True)
        np.testing.assert_allclose(inverted, -normal)

    def test_current_close_cannot_change_frozen_signal(self) -> None:
        data = _panel()
        first, _ = cohort_weights(data, 200, np.zeros(12))
        data["close"][200] *= np.linspace(0.1, 10.0, 12)
        second, _ = cohort_weights(data, 200, np.zeros(12))
        np.testing.assert_allclose(first, second)

    def test_all_in_cost_is_monotonic_for_same_positions(self) -> None:
        data = _panel(days=1827)
        # Align fixture to the engine's absolute 2020-2024 day axis.
        start = int(np.datetime64("2020-01-01", "ms").astype(np.int64))
        data["day_ms"] = start + np.arange(1827, dtype=np.int64) * DAY_MS
        low = replay(data, cost_bps=10.0)
        high = replay(data, cost_bps=20.0)
        self.assertLessEqual(high["net_pnl_usd"], low["net_pnl_usd"])
        self.assertAlmostEqual(
            low["net_pnl_usd"] - high["net_pnl_usd"], low["cost_usd"], places=6
        )

    def test_live_missing_next_open_fails_instead_of_using_future_price(self) -> None:
        data = _panel(days=1827)
        start = int(np.datetime64("2020-01-01", "ms").astype(np.int64))
        data["day_ms"] = start + np.arange(1827, dtype=np.int64) * DAY_MS
        # A symbol selected by the rule later loses its executable next open.
        data["execution_open"][501, :] = np.nan
        with self.assertRaisesRegex(ValueError, "missing next execution price"):
            replay(data, cost_bps=10.0)


if __name__ == "__main__":
    unittest.main()
