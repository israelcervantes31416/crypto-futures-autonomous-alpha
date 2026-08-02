from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_005_account_risk import stress_cross_collateral


def panel(prices: list[float]) -> dict[str, np.ndarray]:
    values = np.asarray(prices, dtype=np.float64)[:, None]
    zero = np.zeros_like(values)
    return {
        "spot_open": values.copy(),
        "spot_low": values.copy(),
        "perp_open": values.copy(),
        "perp_high": values.copy(),
        "funding_total": zero.copy(),
        "funding_after_open": zero.copy(),
    }


def evaluate(
    arrays: dict[str, np.ndarray], haircut: float = 1.0, maintenance: float = 0.01
) -> dict[str, object]:
    days = np.arange(arrays["spot_open"].shape[0], dtype=np.int64) * 86_400_000
    return stress_cross_collateral(
        days=days,
        symbols=np.asarray(["BTCUSDT"]),
        panel=arrays,
        collateral_haircut=haircut,
        maintenance_rate=maintenance,
        transition_cost_bps=0.0,
    )


class Lineage005AccountRiskTests(unittest.TestCase):
    def test_equal_base_pair_preserves_equity_without_haircut(self) -> None:
        result = evaluate(panel([100.0, 200.0, 300.0]))
        self.assertAlmostEqual(result["minimum_slot_equity"], 100_000.0)

    def test_lower_haircut_cannot_improve_buffer(self) -> None:
        arrays = panel([100.0, 200.0, 300.0])
        full = evaluate(arrays, haircut=1.0)
        adverse = evaluate(arrays, haircut=0.8)
        self.assertLessEqual(
            adverse["minimum_account_maintenance_buffer"],
            full["minimum_account_maintenance_buffer"],
        )

    def test_higher_maintenance_cannot_improve_buffer(self) -> None:
        arrays = panel([100.0, 200.0, 300.0])
        low = evaluate(arrays, maintenance=0.01)
        high = evaluate(arrays, maintenance=0.05)
        self.assertLessEqual(
            high["minimum_account_maintenance_buffer"],
            low["minimum_account_maintenance_buffer"],
        )

    def test_positive_funding_is_excluded_and_negative_is_charged(self) -> None:
        positive = panel([100.0, 100.0, 100.0])
        negative = panel([100.0, 100.0, 100.0])
        positive["funding_total"][:] = 0.01
        positive["funding_after_open"][:] = 0.01
        negative["funding_total"][:] = -0.01
        negative["funding_after_open"][:] = -0.01
        self.assertLess(
            evaluate(negative)["minimum_slot_equity"],
            evaluate(positive)["minimum_slot_equity"],
        )

    def test_missing_stress_mark_fails_closed(self) -> None:
        arrays = panel([100.0, 100.0, 100.0])
        del arrays["spot_low"]
        with self.assertRaisesRegex(ValueError, "missing"):
            evaluate(arrays)


if __name__ == "__main__":
    unittest.main()
