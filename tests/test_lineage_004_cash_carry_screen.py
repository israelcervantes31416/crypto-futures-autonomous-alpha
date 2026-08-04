from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_004_cash_carry_screen import CashCarryConfig, passes_screen, simulate


class Lineage004CashCarryScreenTests(unittest.TestCase):
    @staticmethod
    def _passing_row(net_pnl: float) -> dict[str, object]:
        return {
            "metrics": {
                "net_pnl": net_pnl,
                "positive_chronological_halves": 2,
                "positive_years": 5,
                "leave_best_symbol_pnl": 1.0,
                "leave_best_month_pnl": 1.0,
                "max_single_symbol_share": 0.20,
            }
        }

    def test_positive_time_permutation_forces_screen_failure(self) -> None:
        best = self._passing_row(10.0)
        adverse = self._passing_row(5.0)
        placebo = self._passing_row(1.0)
        self.assertFalse(
            passes_screen(
                positive_configurations=27,
                best=best,
                adverse=adverse,
                placebo=placebo,
            )
        )

    def test_persistent_positive_funding_pays_carry_and_inversion_loses(self) -> None:
        days = np.arange(60, dtype=np.int64) * 86_400_000
        symbols = np.asarray(["BTCUSDT", "ETHUSDT"])
        funding = np.full((60, 2), 0.001, dtype=np.float64)
        config = CashCarryConfig(1, 1, 0.0)
        carry = simulate(
            days=days, symbols=symbols, funding=funding, config=config,
            transition_cost_bps=0.0,
        )
        inverted = simulate(
            days=days, symbols=symbols, funding=funding, config=config,
            transition_cost_bps=0.0, invert=True,
        )
        self.assertGreater(carry["metrics"]["net_pnl"], 0)
        self.assertLess(inverted["metrics"]["net_pnl"], 0)

    def test_same_day_positive_shock_cannot_trigger_entry(self) -> None:
        days = np.arange(20, dtype=np.int64) * 86_400_000
        symbols = np.asarray(["BTCUSDT"])
        funding = np.zeros((20, 1), dtype=np.float64)
        funding[10, 0] = 0.01
        result = simulate(
            days=days,
            symbols=symbols,
            funding=funding,
            config=CashCarryConfig(1, 1, 1.0),
            transition_cost_bps=0.0,
        )
        self.assertEqual(result["gross_funding_pnl"], 0.0)

    def test_negative_forecast_stays_flat(self) -> None:
        days = np.arange(20, dtype=np.int64) * 86_400_000
        symbols = np.asarray(["BTCUSDT"])
        funding = np.full((20, 1), -0.001, dtype=np.float64)
        result = simulate(
            days=days,
            symbols=symbols,
            funding=funding,
            config=CashCarryConfig(1, 1, 0.0),
            transition_cost_bps=0.0,
        )
        self.assertEqual(result["active_symbol_days"], 0)
        self.assertEqual(result["metrics"]["net_pnl"], 0.0)

    def test_higher_cost_cannot_improve_net_pnl(self) -> None:
        days = np.arange(60, dtype=np.int64) * 86_400_000
        symbols = np.asarray(["BTCUSDT"])
        funding = np.resize(np.asarray([0.001, 0.001, -0.001]), (60, 1))
        config = CashCarryConfig(1, 1, 0.0)
        baseline = simulate(
            days=days, symbols=symbols, funding=funding, config=config,
            transition_cost_bps=18.0,
        )
        adverse = simulate(
            days=days, symbols=symbols, funding=funding, config=config,
            transition_cost_bps=25.0,
        )
        self.assertLessEqual(adverse["metrics"]["net_pnl"], baseline["metrics"]["net_pnl"])


if __name__ == "__main__":
    unittest.main()
