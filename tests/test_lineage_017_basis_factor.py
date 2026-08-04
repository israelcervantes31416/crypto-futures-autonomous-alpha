from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_017_basis_factor import SYMBOLS, basis_weights


def _panel() -> dict[str, np.ndarray]:
    rows = 31
    columns = len(SYMBOLS)
    future = np.tile(np.arange(100.0, 100.0 + columns), (rows, 1))
    spot = future * np.linspace(0.95, 1.05, columns)
    return {
        "spot_close": spot.copy(), "future_close": future.copy(),
        "future_open": future.copy(), "future_high": future * 1.01,
        "future_low": future * 0.99, "future_turnover": np.full((rows, columns), 1e9),
    }


class Lineage017BasisFactorTests(unittest.TestCase):
    def test_high_basis_is_long_and_low_basis_is_short(self) -> None:
        weights, eligible = basis_weights(_panel(), 30)
        self.assertEqual(eligible, len(SYMBOLS))
        self.assertGreater(weights[-1], 0)
        self.assertLess(weights[0], 0)
        self.assertAlmostEqual(float(weights.sum()), 0.0)
        self.assertAlmostEqual(float(np.abs(weights).sum()), 1.0)

    def test_inversion_reverses_every_weight(self) -> None:
        normal, _ = basis_weights(_panel(), 30)
        inverted, _ = basis_weights(_panel(), 30, invert=True)
        np.testing.assert_allclose(inverted, -normal)

    def test_current_close_cannot_change_prior_day_signal(self) -> None:
        panel = _panel()
        before, _ = basis_weights(panel, 30)
        panel["spot_close"][30] *= 100.0
        after, _ = basis_weights(panel, 30)
        np.testing.assert_array_equal(before, after)

    def test_missing_prior_turnover_removes_symbol_without_lookahead(self) -> None:
        panel = _panel()
        panel["future_turnover"][2, 0] = np.nan
        weights, eligible = basis_weights(panel, 30)
        self.assertEqual(eligible, len(SYMBOLS) - 1)
        self.assertEqual(weights[0], 0.0)


if __name__ == "__main__":
    unittest.main()
