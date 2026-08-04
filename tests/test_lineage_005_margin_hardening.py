from __future__ import annotations

import unittest

from alpha_engine.lineage_005_margin_hardening import economically_feasible


class Lineage005MarginHardeningTests(unittest.TestCase):
    def test_margin_gate_rejects_large_short_leg_excursion(self) -> None:
        result = {
            "metrics": {
                "net_pnl": 1.0,
                "positive_chronological_halves": 2,
                "positive_years": 5,
            },
            "max_standalone_perpetual_loss_to_initial_margin": 0.51,
        }
        self.assertFalse(economically_feasible(result))

    def test_margin_gate_accepts_positive_stable_bounded_path(self) -> None:
        result = {
            "metrics": {
                "net_pnl": 1.0,
                "positive_chronological_halves": 2,
                "positive_years": 3,
            },
            "max_standalone_perpetual_loss_to_initial_margin": 0.50,
        }
        self.assertTrue(economically_feasible(result))


if __name__ == "__main__":
    unittest.main()
