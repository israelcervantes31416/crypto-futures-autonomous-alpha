from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_006_inverse_carry import simulate, stress_inverse_margin


def panel(prices: list[float], funding_rate: float = 0.0) -> dict[str, np.ndarray]:
    values = np.asarray(prices, dtype=np.float64)[:, None]
    funding = np.full_like(values, funding_rate)
    return {
        "spot_open": values.copy(),
        "inverse_open": values.copy(),
        "inverse_high": values.copy(),
        "funding_total": funding,
        "funding_after_open": funding.copy(),
    }


def replay(
    arrays: dict[str, np.ndarray],
    cost_bps: float = 0.0,
    multiplier: float = 1.0,
    sweep_cost_bps: float = 0.0,
) -> dict[str, object]:
    days = np.arange(arrays["spot_open"].shape[0], dtype=np.int64) * 86_400_000
    result, _ = simulate(
        days=days,
        symbols=np.asarray(["BTCUSD"]),
        panel=arrays,
        transition_cost_bps=cost_bps,
        funding_multiplier=multiplier,
        funding_sweep_cost_bps=sweep_cost_bps,
    )
    return result


class Lineage006InverseCarryTests(unittest.TestCase):
    def test_inverse_hedge_preserves_usd_value_across_price_path(self) -> None:
        result = replay(panel([100.0, 200.0, 50.0, 150.0]))
        self.assertAlmostEqual(result["metrics"]["net_pnl"], 0.0)

    def test_positive_funding_is_profitable_for_short(self) -> None:
        arrays = panel([100.0] * 30, 0.001)
        self.assertGreater(replay(arrays)["metrics"]["net_pnl"], 0.0)
        self.assertLess(
            replay(arrays, multiplier=-1.0)["metrics"]["net_pnl"], 0.0
        )

    def test_adverse_cost_cannot_improve_result(self) -> None:
        arrays = panel([100.0] * 30, 0.001)
        self.assertLessEqual(
            replay(arrays, cost_bps=25.0)["metrics"]["net_pnl"],
            replay(arrays, cost_bps=18.0)["metrics"]["net_pnl"],
        )

    def test_funding_sweep_cost_cannot_improve_result(self) -> None:
        arrays = panel([100.0] * 30, 0.001)
        self.assertLessEqual(
            replay(arrays, sweep_cost_bps=50.0)["metrics"]["net_pnl"],
            replay(arrays, sweep_cost_bps=25.0)["metrics"]["net_pnl"],
        )

    def test_inverse_margin_buffer_tracks_inverse_maintenance_rate(self) -> None:
        arrays = panel([100.0, 200.0, 300.0])
        days = np.arange(3, dtype=np.int64) * 86_400_000
        result = stress_inverse_margin(
            days=days,
            symbols=np.asarray(["BTCUSD"]),
            panel=arrays,
            maintenance_rate=0.02,
            transition_cost_bps=0.0,
        )
        self.assertAlmostEqual(result["minimum_sleeve_maintenance_buffer"], 50.0)

    def test_negative_funding_reduces_margin_buffer(self) -> None:
        days = np.arange(3, dtype=np.int64) * 86_400_000
        symbols = np.asarray(["BTCUSD"])
        neutral = stress_inverse_margin(
            days=days,
            symbols=symbols,
            panel=panel([100.0, 100.0, 100.0]),
            maintenance_rate=0.02,
            transition_cost_bps=0.0,
        )
        adverse = stress_inverse_margin(
            days=days,
            symbols=symbols,
            panel=panel([100.0, 100.0, 100.0], -0.01),
            maintenance_rate=0.02,
            transition_cost_bps=0.0,
        )
        self.assertLess(
            adverse["minimum_sleeve_maintenance_buffer"],
            neutral["minimum_sleeve_maintenance_buffer"],
        )


if __name__ == "__main__":
    unittest.main()
