from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_003_funding_screen import ScreenConfig, simulate


class Lineage003FundingScreenTests(unittest.TestCase):
    def test_persistent_lagged_spread_is_positive_and_inversion_is_negative(self) -> None:
        days = np.arange(30, dtype=np.int64) * 86_400_000
        symbols = np.asarray(["BTCUSDT", "ETHUSDT"])
        spreads = np.full((30, 2), 0.001, dtype=np.float64)
        config = ScreenConfig(lookback_days=1, minimum_hold_days=1, threshold_bps=0.0)
        causal = simulate(
            days=days,
            symbols=symbols,
            spreads=spreads,
            config=config,
            transition_cost_bps=0.0,
        )
        inverted = simulate(
            days=days,
            symbols=symbols,
            spreads=spreads,
            config=config,
            transition_cost_bps=0.0,
            invert=True,
        )
        self.assertGreater(causal["metrics"]["net_pnl"], 0)
        self.assertLess(inverted["metrics"]["net_pnl"], 0)

    def test_same_day_spread_shock_cannot_create_foreknowledge_profit(self) -> None:
        days = np.arange(20, dtype=np.int64) * 86_400_000
        symbols = np.asarray(["BTCUSDT"])
        spreads = np.zeros((20, 1), dtype=np.float64)
        spreads[10, 0] = 0.01
        result = simulate(
            days=days,
            symbols=symbols,
            spreads=spreads,
            config=ScreenConfig(1, 1, 1.0),
            transition_cost_bps=0.0,
        )
        self.assertEqual(result["gross_funding_pnl"], 0.0)

    def test_higher_transition_cost_cannot_improve_net_pnl(self) -> None:
        days = np.arange(30, dtype=np.int64) * 86_400_000
        symbols = np.asarray(["BTCUSDT"])
        spreads = np.resize(np.asarray([0.001, -0.001]), (30, 1))
        config = ScreenConfig(1, 1, 0.0)
        baseline = simulate(
            days=days,
            symbols=symbols,
            spreads=spreads,
            config=config,
            transition_cost_bps=18.0,
        )
        adverse = simulate(
            days=days,
            symbols=symbols,
            spreads=spreads,
            config=config,
            transition_cost_bps=25.0,
        )
        self.assertLessEqual(adverse["metrics"]["net_pnl"], baseline["metrics"]["net_pnl"])


if __name__ == "__main__":
    unittest.main()
