from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_005_carry_replay import simulate


def panel(days: int, symbols: int, funding_rate: float) -> dict[str, np.ndarray]:
    shape = (days, symbols)
    prices = np.full(shape, 100.0, dtype=np.float64)
    funding = np.full(shape, funding_rate, dtype=np.float64)
    return {
        "spot_open": prices.copy(),
        "spot_low": prices.copy(),
        "perp_open": prices.copy(),
        "perp_high": prices.copy(),
        "funding_total": funding,
        "funding_after_open": funding.copy(),
    }


class Lineage005CarryReplayTests(unittest.TestCase):
    def test_static_basis_positive_funding_reconciles(self) -> None:
        days = np.arange(30, dtype=np.int64) * 86_400_000
        symbols = np.asarray(["BTCUSDT", "ETHUSDT"])
        result, ledger = simulate(
            days=days,
            symbols=symbols,
            panel=panel(30, 2, 0.001),
            transition_cost_bps=0.0,
        )
        self.assertGreater(result["metrics"]["net_pnl"], 0)
        self.assertAlmostEqual(float(np.sum(ledger["net_pnl"])), result["metrics"]["net_pnl"])
        self.assertAlmostEqual(result["components"]["spot_price_pnl"], 0.0)
        self.assertAlmostEqual(result["components"]["perpetual_price_pnl"], 0.0)

    def test_funding_inversion_loses_on_static_basis(self) -> None:
        days = np.arange(30, dtype=np.int64) * 86_400_000
        symbols = np.asarray(["BTCUSDT"])
        result, _ = simulate(
            days=days,
            symbols=symbols,
            panel=panel(30, 1, 0.001),
            transition_cost_bps=0.0,
            funding_multiplier=-1.0,
        )
        self.assertLess(result["metrics"]["net_pnl"], 0)

    def test_basis_change_is_marked_on_both_fixed_quantity_legs(self) -> None:
        days = np.arange(3, dtype=np.int64) * 86_400_000
        symbols = np.asarray(["BTCUSDT"])
        arrays = panel(3, 1, 0.0)
        arrays["spot_open"][:, 0] = [100.0, 110.0, 110.0]
        arrays["perp_open"][:, 0] = [100.0, 105.0, 105.0]
        result, _ = simulate(
            days=days,
            symbols=symbols,
            panel=arrays,
            transition_cost_bps=0.0,
        )
        self.assertAlmostEqual(result["components"]["spot_price_pnl"], 5000.0)
        self.assertAlmostEqual(result["components"]["perpetual_price_pnl"], -2500.0)
        self.assertAlmostEqual(result["metrics"]["net_pnl"], 2500.0)

    def test_adverse_cost_cannot_improve_pnl(self) -> None:
        days = np.arange(30, dtype=np.int64) * 86_400_000
        symbols = np.asarray(["BTCUSDT"])
        arrays = panel(30, 1, 0.001)
        baseline, _ = simulate(
            days=days, symbols=symbols, panel=arrays, transition_cost_bps=18.0
        )
        adverse, _ = simulate(
            days=days, symbols=symbols, panel=arrays, transition_cost_bps=25.0
        )
        self.assertLessEqual(adverse["metrics"]["net_pnl"], baseline["metrics"]["net_pnl"])


if __name__ == "__main__":
    unittest.main()
