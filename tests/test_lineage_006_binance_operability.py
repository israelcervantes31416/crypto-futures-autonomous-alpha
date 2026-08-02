from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_005_carry_replay import DAY_MS
from alpha_engine.lineage_006_binance_operability import evaluate_operability


def panel(turnover: float) -> tuple[np.ndarray, np.ndarray, dict[str, np.ndarray]]:
    days = np.arange(30, dtype=np.int64) * DAY_MS
    symbols = np.asarray(["BTCUSD_PERP"])
    shape = (days.size, 1)
    price = np.full(shape, 100.0)
    contracts = np.full(shape, turnover / 100.0)
    return days, symbols, {
        "spot_open": price.copy(),
        "spot_turnover_usd": np.full(shape, turnover),
        "inverse_open": price.copy(),
        "inverse_high": np.full(shape, 101.0),
        "inverse_contract_volume": contracts,
        "inverse_base_volume": np.full(shape, turnover / 100.0),
        "funding_total": np.full(shape, 0.0001),
        "funding_after_open": np.full(shape, 0.0001),
    }


class Lineage006BinanceOperabilityTests(unittest.TestCase):
    def test_liquid_market_passes(self) -> None:
        days, symbols, arrays = panel(100_000_000.0)
        result = evaluate_operability(days=days, symbols=symbols, panel=arrays)
        self.assertTrue(result["operability_screen_passed"])

    def test_low_liquidity_fails_without_changing_liquidation(self) -> None:
        days, symbols, arrays = panel(1_000_000.0)
        result = evaluate_operability(days=days, symbols=symbols, panel=arrays)
        self.assertFalse(result["capacity_screen_passed"])
        self.assertTrue(result["liquidation_screen_passed"])


if __name__ == "__main__":
    unittest.main()
