from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_006_capacity import evaluate_capacity


def panel(turnover: float) -> dict[str, np.ndarray]:
    shape = (30, 1)
    prices = np.full(shape, 100.0)
    funding = np.full(shape, 0.001)
    liquidity = np.full(shape, turnover)
    return {
        "spot_open": prices.copy(),
        "inverse_open": prices.copy(),
        "spot_turnover_usd": liquidity.copy(),
        "inverse_volume_usd": liquidity.copy(),
        "funding_total": funding,
        "funding_after_open": funding.copy(),
    }


class Lineage006CapacityTests(unittest.TestCase):
    def test_high_liquidity_passes(self) -> None:
        result = evaluate_capacity(
            symbols=np.asarray(["BTCUSD"]), panel=panel(100_000_000.0)
        )
        self.assertTrue(result["capacity_screen_passed"])

    def test_low_liquidity_fails(self) -> None:
        result = evaluate_capacity(
            symbols=np.asarray(["BTCUSD"]), panel=panel(1_000_000.0)
        )
        self.assertFalse(result["capacity_screen_passed"])

    def test_participation_scales_with_capital(self) -> None:
        arrays = panel(100_000_000.0)
        low = evaluate_capacity(
            symbols=np.asarray(["BTCUSD"]), panel=arrays, reference_capital=100_000.0
        )
        high = evaluate_capacity(
            symbols=np.asarray(["BTCUSD"]), panel=arrays, reference_capital=200_000.0
        )
        self.assertAlmostEqual(
            high["by_symbol"][0]["p95_entry_participation"],
            2.0 * low["by_symbol"][0]["p95_entry_participation"],
        )


if __name__ == "__main__":
    unittest.main()
