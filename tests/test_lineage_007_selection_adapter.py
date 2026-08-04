from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from alpha_engine.lineage_005_carry_replay import DAY_MS
from alpha_engine.lineage_007_selection import (
    BOUNDARY_DAY_MS,
    END_MS_EXCLUSIVE,
    PANEL_FIELDS,
    START_MS,
    SYMBOLS,
    WARMUP_DAYS,
    WARMUP_START_MS,
    _archive_url,
    _ordered_kline,
    _parse_kline_rows,
    _sha256,
    build_selection_panel,
    selection_tasks,
)


def kline_row(timestamp: int) -> list[str]:
    return [
        str(timestamp),
        "100.0",
        "110.0",
        "90.0",
        "105.0",
        "25.0",
        str(timestamp + DAY_MS - 1),
        "2500.0",
        "10",
        "12.0",
        "1200.0",
        "0",
    ]


class Lineage007SelectionAdapterTests(unittest.TestCase):
    def test_archive_scope_is_exact(self) -> None:
        tasks = selection_tasks()
        self.assertEqual(len(tasks), 114)
        counts = {kind: sum(row[0] == kind for row in tasks) for kind in {row[0] for row in tasks}}
        self.assertEqual(
            counts,
            {
                "spot_monthly": 36,
                "inverse_monthly": 36,
                "funding_monthly": 36,
                "spot_boundary": 3,
                "inverse_boundary": 3,
            },
        )
        self.assertIn("/spot/daily/klines/BTCUSDT/1d/", _archive_url("spot_boundary", "BTCUSDT", "2026-01-01"))
        self.assertIn("/futures/cm/monthly/fundingRate/BTCUSD_PERP/", _archive_url("funding_monthly", "BTCUSD_PERP", "2025-01"))

    def test_spot_microseconds_are_normalized(self) -> None:
        parsed = _parse_kline_rows(
            [kline_row(START_MS * 1000)],
            identity="spot/BTCUSDT/2025-01",
            spot_microseconds=True,
        )
        self.assertEqual(tuple(parsed), (START_MS,))
        with self.assertRaisesRegex(ValueError, "timestamp unit"):
            _parse_kline_rows(
                [kline_row(START_MS)],
                identity="spot/BTCUSDT/2025-01",
                spot_microseconds=True,
            )

    def test_exact_kline_coverage_is_required(self) -> None:
        days = np.asarray([START_MS, START_MS + DAY_MS], dtype=np.int64)
        rows = {
            int(day): (100.0, 110.0, 90.0, 105.0, 25.0, 2500.0)
            for day in days
        }
        ordered = _ordered_kline(rows, days, "BTCUSDT")
        np.testing.assert_array_equal(ordered["timestamp_ms"], days)
        with self.assertRaisesRegex(ValueError, "coverage mismatch"):
            _ordered_kline({START_MS: rows[START_MS]}, days, "BTCUSDT")

    def test_panel_combines_only_warmup_score_and_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            selection_root = Path(directory) / "selection"
            selection_root.mkdir()
            selection_days = np.arange(
                START_MS, BOUNDARY_DAY_MS + DAY_MS, DAY_MS, dtype=np.int64
            )
            artifacts = []
            for symbol in SYMBOLS:
                path = selection_root / f"SELECTION_{symbol}.npz"
                size = selection_days.size
                funding_times = np.asarray([START_MS + 8 * 60 * 60 * 1000], dtype=np.int64)
                np.savez_compressed(
                    path,
                    spot_open_time_ms=selection_days,
                    spot_open=np.full(size, 100.0),
                    spot_quote_volume=np.full(size, 1_000_000.0),
                    inverse_open_time_ms=selection_days,
                    inverse_open=np.full(size, 100.0),
                    inverse_high=np.full(size, 110.0),
                    inverse_contract_volume=np.full(size, 10_000.0),
                    inverse_base_volume=np.full(size, 1_000_000.0),
                    funding_timestamp_ms=funding_times,
                    funding_rate=np.asarray([0.0001]),
                    static_funding_timestamp_ms=funding_times,
                    static_funding_rate=np.asarray([0.0001]),
                )
                artifacts.append(
                    {
                        "inverse_symbol": symbol,
                        "relative_path": path.name,
                        "sha256": _sha256(path),
                    }
                )
            (selection_root / "manifest.json").write_text(
                json.dumps(
                    {
                        "phase": "SELECTION_DATA_ACQUIRED_ONCE",
                        "imputation_used": False,
                        "selection_holdout_acquired": True,
                        "symbols": list(SYMBOLS),
                        "artifacts": artifacts,
                    }
                ),
                encoding="utf-8",
            )
            warm_days = np.arange(WARMUP_START_MS, START_MS, DAY_MS, dtype=np.int64)
            warm_panel = {
                field: np.ones((WARMUP_DAYS, len(SYMBOLS)), dtype=np.float64)
                for field in PANEL_FIELDS
            }
            with patch(
                "alpha_engine.lineage_007_selection.load_development_panel",
                return_value=(warm_days, np.asarray(SYMBOLS), warm_panel, {}),
            ):
                days, symbols, panel, score_start, metadata = build_selection_panel(
                    selection_root=selection_root,
                    development_static_root=Path(directory) / "unused-static",
                    development_funding_root=Path(directory) / "unused-funding",
                )
            self.assertEqual(score_start, WARMUP_DAYS)
            self.assertEqual(days.size, WARMUP_DAYS + 365 + 1)
            self.assertEqual(int(days[score_start]), START_MS)
            self.assertEqual(int(days[-1]), END_MS_EXCLUSIVE)
            self.assertEqual(tuple(symbols), SYMBOLS)
            self.assertTrue(np.all(panel["funding_total"][-1] == 0.0))
            self.assertEqual(metadata["total_days_including_warmup_and_boundary"], 394)


if __name__ == "__main__":
    unittest.main()
