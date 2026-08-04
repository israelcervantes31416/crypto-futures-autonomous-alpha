from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_007_reliability import EXPECTED_SYMBOLS, evaluate_ledger


DAY_MS = 86_400_000
START_2021_MS = 1_609_459_200_000


def ledger(days: int = 730, funding_per_symbol: float = 10.0) -> dict[str, np.ndarray]:
    day_values = START_2021_MS + np.arange(days, dtype=np.int64) * DAY_MS
    rows = days * len(EXPECTED_SYMBOLS)
    funding = np.full(rows, funding_per_symbol, dtype=np.float64)
    zeros = np.zeros(rows, dtype=np.float64)
    return {
        "day_ms": np.repeat(day_values, len(EXPECTED_SYMBOLS)),
        "symbol": np.tile(np.asarray(EXPECTED_SYMBOLS), days),
        "active": np.ones(rows, dtype=np.bool_),
        "coin_and_inverse_mark_pnl": zeros.copy(),
        "funding_pnl": funding,
        "funding_sweep_cost_pnl": zeros.copy(),
        "transition_cost_pnl": zeros.copy(),
        "net_pnl": funding.copy(),
    }


class Lineage007ReliabilityTests(unittest.TestCase):
    def test_stable_cash_flows_pass_all_checks(self) -> None:
        result = evaluate_ledger(ledger(), bootstrap_draws=500)
        self.assertTrue(result["passed"])
        self.assertTrue(all(row["passed"] for row in result["checks"].values()))

    def test_five_day_concentration_fails(self) -> None:
        concentrated = ledger(funding_per_symbol=0.0)
        concentrated["funding_pnl"][400 * 3 : 405 * 3 : 3] = 1_000.0
        concentrated["net_pnl"] = concentrated["funding_pnl"].copy()
        result = evaluate_ledger(concentrated, bootstrap_draws=500)
        self.assertFalse(result["passed"])
        self.assertFalse(
            result["checks"]["leave_best_five_days_net_pnl_positive"]["passed"]
        )

    def test_row_reconciliation_is_required(self) -> None:
        broken = ledger()
        broken["net_pnl"][0] += 1.0
        with self.assertRaisesRegex(AssertionError, "does not reconcile"):
            evaluate_ledger(broken, bootstrap_draws=10)

    def test_fixed_symbol_universe_is_required(self) -> None:
        broken = ledger()
        broken["symbol"][0] = "DOGEUSD_PERP"
        with self.assertRaisesRegex(ValueError, "unexpected Lineage-007 symbols"):
            evaluate_ledger(broken, bootstrap_draws=10)


if __name__ == "__main__":
    unittest.main()
