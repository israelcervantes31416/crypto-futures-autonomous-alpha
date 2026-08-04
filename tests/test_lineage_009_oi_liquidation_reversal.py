from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_009_oi_liquidation_reversal import (
    BAR_MS,
    END_MS_EXCLUSIVE,
    START_MS,
    _funding_pnl,
    baseline_execution,
    feature_events,
    simulate_symbol,
)


def _panel(days: int = 40) -> dict[str, np.ndarray]:
    count = days * 24 * 12
    grid = START_MS + np.arange(count, dtype=np.int64) * BAR_MS
    close = 100.0 * np.exp(np.arange(count, dtype=np.float64) * 0.000001)
    oi = np.full(count, 1_000_000.0)
    return {
        "grid_ms": grid,
        "open": close.copy(),
        "high": close * 1.001,
        "low": close * 0.999,
        "close": close,
        "quote_volume": np.full(count, 100_000_000.0),
        "open_interest": oi,
        "mark": close.copy(),
        "funding_time_ms": np.asarray([START_MS + 8 * 60 * 60 * 1000], dtype=np.int64),
        "funding_rate": np.asarray([0.0001]),
        "funding_interval_hours": np.asarray([8.0]),
    }


class OILiquidationReversalTests(unittest.TestCase):
    def test_quiet_panel_has_no_events(self) -> None:
        self.assertEqual(feature_events(_panel()), [])

    def test_funding_sign_uses_signed_quantity(self) -> None:
        panel = _panel()
        event = int(panel["funding_time_ms"][0])
        long_pnl, count = _funding_pnl(
            panel, entry_ms=START_MS, exit_ms=event, quantity=2.0
        )
        short_pnl, _ = _funding_pnl(
            panel, entry_ms=START_MS, exit_ms=event, quantity=-2.0
        )
        self.assertEqual(count, 1)
        self.assertLess(long_pnl, 0)
        self.assertAlmostEqual(long_pnl, -short_pnl)

    def test_simulation_fills_only_after_decision_and_holds_four_hours(self) -> None:
        panel = _panel()
        decision = 30 * 24 * 12 + 11
        trades, diagnostics = simulate_symbol(
            symbol="BTCUSDT",
            panel=panel,
            events=[(decision, 1)],
            execution=baseline_execution(),
        )
        self.assertEqual(len(trades), 1)
        self.assertEqual(
            trades[0]["entry_time_ms"], int(panel["grid_ms"][decision + 1])
        )
        self.assertEqual(
            trades[0]["exit_time_ms"] - trades[0]["entry_time_ms"],
            4 * 60 * 60 * 1000,
        )
        self.assertEqual(diagnostics["capacity_breaches"], 0)

    def test_declared_boundary_excludes_b33_selection(self) -> None:
        self.assertEqual(START_MS, int(np.datetime64("2021-12-01", "ms").astype(np.int64)))
        self.assertEqual(END_MS_EXCLUSIVE, int(np.datetime64("2024-01-01", "ms").astype(np.int64)))


if __name__ == "__main__":
    unittest.main()
