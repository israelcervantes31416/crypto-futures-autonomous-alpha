from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from alpha_engine.multi_horizon import Candidate, simulate
from alpha_engine.portfolio import SELECTION_FLOORS, SLEEVES, WEIGHTS
from alpha_engine.b24_data import derive_daily
from alpha_engine.b10_data import derive_b10_daily
from alpha_engine.lineage_002 import CANDIDATE as LINEAGE_002_CANDIDATE
from alpha_engine.lineage_002_selection import _check, build_validation_context


def _synthetic_panel(days: int = 80) -> dict[str, np.ndarray]:
    day_ms = np.arange(days, dtype=np.int64) * 86_400_000
    slope = np.asarray([-0.20, -0.05, 0.10, 0.30])
    close = 100.0 + np.arange(days)[:, None] * slope[None, :]
    execution_volume = np.full((days, 4), 1_000_000.0)
    execution_volume[:, 3] = 100_000.0
    zeros = np.zeros_like(close)
    return {
        "day_ms": day_ms,
        "symbols": np.asarray(["A", "B", "C", "D"]),
        "membership": np.ones_like(close, dtype=np.bool_),
        "execution_open": close.copy(),
        "execution_quote_volume": execution_volume,
        "high": close.copy(),
        "low": close.copy(),
        "close": close,
        "quote_volume": np.full_like(close, 10_000_000.0),
        "funding_rate": zeros.copy(),
        "funding_cash_full_per_unit": zeros.copy(),
        "funding_cash_after_entry_per_unit": zeros.copy(),
        "funding_cash_before_exit_per_unit": zeros.copy(),
        "premium_close": zeros.copy(),
        "taker_imbalance": zeros.copy(),
    }


class MultiHorizonTests(unittest.TestCase):
    def test_common_capacity_bound_preserves_entry_neutrality(self) -> None:
        panel = _synthetic_panel()
        candidate = Candidate("TEST", "MOMENTUM", 3, 3, 1)
        ledger: list[dict[str, object]] = []
        result = simulate(candidate, panel, ledger_output=ledger)
        self.assertGreater(len(ledger), 0)
        campaigns: dict[int, list[dict[str, object]]] = {}
        for row in ledger:
            campaigns.setdefault(int(row["campaign_entry_day_ms"]), []).append(row)
        for rows in campaigns.values():
            self.assertEqual(len(rows), 2)
            self.assertEqual({int(row["side"]) for row in rows}, {-1, 1})
            reference_notionals = [
                abs(float(row["quantity"])) * float(row["entry_reference"])
                for row in rows
            ]
            self.assertAlmostEqual(reference_notionals[0], reference_notionals[1])
        self.assertEqual(result["execution"]["capacity_breaches"], 0)

    def test_ledger_and_daily_path_reconcile(self) -> None:
        panel = _synthetic_panel()
        candidate = Candidate("TEST", "MOMENTUM", 3, 7, 1)
        ledger: list[dict[str, object]] = []
        daily = np.zeros(panel["day_ms"].size)
        result = simulate(candidate, panel, daily, ledger_output=ledger)
        ledger_net = sum(float(row["net_pnl"]) for row in ledger)
        self.assertAlmostEqual(ledger_net, float(daily.sum()), places=7)
        self.assertAlmostEqual(ledger_net, result["metrics"]["net_pnl"], places=7)
        for row in ledger:
            self.assertAlmostEqual(
                float(row["net_pnl"]), float(row["daily_reconciled_pnl"]), places=7
            )

    def test_trade_start_blocks_warmup_entries_without_blocking_signal_data(self) -> None:
        panel = _synthetic_panel()
        start = int(panel["day_ms"][40])
        panel["trade_start_ms"] = np.asarray(start, dtype=np.int64)
        ledger: list[dict[str, object]] = []
        simulate(Candidate("TEST", "MOMENTUM", 3, 3, 1), panel, ledger_output=ledger)
        self.assertGreater(len(ledger), 0)
        self.assertTrue(
            all(int(row["campaign_entry_day_ms"]) >= start for row in ledger)
        )

    def test_undefined_selection_metric_fails_floor_without_exception(self) -> None:
        self.assertFalse(_check(None, {"op": "<=", "value": 0.35}))
        self.assertFalse(_check(float("nan"), {"op": ">=", "value": 0.75}))

    def test_frozen_portfolio_contract_is_deterministic(self) -> None:
        self.assertAlmostEqual(sum(WEIGHTS.values()), 1.0)
        self.assertEqual(set(WEIGHTS), set(SLEEVES))
        self.assertEqual(len({row.candidate_hash for row in SLEEVES.values()}), 3)
        self.assertEqual(SELECTION_FLOORS["capacity_breaches"]["value"], 0)
        self.assertEqual(
            SELECTION_FLOORS["unauthorized_sealed_files_opened"]["value"], 0
        )

    def test_sealed_splits_fail_closed_before_filesystem_access(self) -> None:
        nonexistent = Path("this-path-must-not-be-resolved")
        with self.assertRaises(PermissionError):
            derive_daily(
                dataset_root=nonexistent,
                output=nonexistent / "validation.npz",
                split="VALIDATION",
            )
        with self.assertRaises(PermissionError):
            derive_daily(
                dataset_root=nonexistent,
                output=nonexistent / "test.npz",
                split="TEST",
                sealed_validation_authorized=True,
            )

    def test_b10_sealed_splits_fail_closed_before_filesystem_access(self) -> None:
        nonexistent = Path("this-b10-path-must-not-be-resolved")
        with self.assertRaises(PermissionError):
            derive_b10_daily(
                root=nonexistent,
                output=nonexistent / "validation.npz",
                split="VALIDATION",
            )
        with self.assertRaises(PermissionError):
            derive_b10_daily(
                root=nonexistent,
                output=nonexistent / "test.npz",
                split="TEST",
                sealed_validation_authorized=True,
            )

    def test_lineage_002_candidate_and_selection_context_are_frozen(self) -> None:
        self.assertEqual(LINEAGE_002_CANDIDATE.candidate_id, "MH-20a93f149431")
        with TemporaryDirectory() as directory:
            root = Path(directory)
            train_path = root / "train.npz"
            validation_path = root / "validation.npz"
            output_path = root / "context.npz"
            train_days = np.arange(100, dtype=np.int64) * 86_400_000
            validation_cache_days = np.arange(90, 110, dtype=np.int64) * 86_400_000
            validation_source_start = int(validation_cache_days[10])
            validation_source_end = int(validation_cache_days[-1] + 86_400_000)
            clean_start = int(validation_cache_days[15])
            np.savez_compressed(
                train_path,
                day_ms=train_days,
                symbols=np.asarray(["A", "B"]),
                membership=np.ones((100, 2), dtype=np.bool_),
                close=np.ones((100, 2)),
            )
            np.savez_compressed(
                validation_path,
                day_ms=validation_cache_days,
                symbols=np.asarray(["A", "B"]),
                membership=np.ones((20, 2), dtype=np.bool_),
                close=np.ones((20, 2)),
            )
            result = build_validation_context(
                train_cache=train_path,
                validation_cache=validation_path,
                output=output_path,
                validation_source_start_ms=validation_source_start,
                validation_source_end_ms_exclusive=validation_source_end,
                clean_selection_start_ms=clean_start,
            )
            with np.load(output_path, allow_pickle=False) as context:
                self.assertEqual(context["day_ms"].size, 100)
                self.assertTrue(context["membership"][:90].all())
                self.assertTrue(context["membership"][90:].all())
                self.assertEqual(int(context["trade_start_ms"]), clean_start)
            self.assertEqual(result["warmup_days"], 90)
            self.assertEqual(result["validation_days"], 10)
            self.assertEqual(result["validation_cache_rows"], 20)
            self.assertEqual(result["validation_source_warmup_rows_discarded"], 10)
            self.assertEqual(result["overlap_warmup_days"], 5)
            self.assertEqual(result["economic_days"], 5)
            self.assertEqual(
                result["overlap_policy"], "CAUSAL_SIGNAL_WARMUP_NO_TRADING_NO_PNL"
            )


if __name__ == "__main__":
    unittest.main()
