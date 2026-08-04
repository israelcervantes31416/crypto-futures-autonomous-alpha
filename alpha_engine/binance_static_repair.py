"""Repair documented COIN-M kline gaps using checksummed daily archives."""

from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from .binance_static_data import (
    SYMBOL_PAIRS,
    _download_archive,
    _parse_kline,
    _sha256,
)


EXPECTED_SOURCE_MANIFEST_SHA256 = "07cae17cc3b2ece355eaa9e4fd0768b61a3c32a320ae75a14369dc66deeef836"
REPAIR_DAYS = ("2023-08-28", "2023-08-29", "2023-08-30", "2023-08-31")
EXPECTED_DAYS = 1461


def _append(
    timestamps: np.ndarray, values: np.ndarray, timestamp: int, value: float
) -> tuple[np.ndarray, np.ndarray]:
    mapping = {int(key): float(item) for key, item in zip(timestamps, values)}
    previous = mapping.setdefault(timestamp, value)
    if previous != value:
        raise ValueError(f"daily repair conflicts with monthly archive: {timestamp}")
    ordered = np.asarray(sorted(mapping), dtype=np.int64)
    return ordered, np.asarray([mapping[int(key)] for key in ordered], dtype=np.float64)


def repair(source_root: Path, output_root: Path) -> dict[str, object]:
    source_manifest_path = source_root / "manifest.json"
    if _sha256(source_manifest_path) != EXPECTED_SOURCE_MANIFEST_SHA256:
        raise ValueError("Binance static source manifest drift")
    source_manifest = json.loads(source_manifest_path.read_text(encoding="utf-8"))
    if source_manifest["sealed_holdout_acquired"] or source_manifest["api_endpoints_used"]:
        raise PermissionError("Binance static repair source contract violated")
    if output_root.exists():
        raise FileExistsError(f"repair output root already exists: {output_root}")
    output_root.parent.mkdir(parents=True, exist_ok=True)
    partial = output_root.parent / f"{output_root.name}.partial-{uuid.uuid4().hex}"
    partial.mkdir()

    tasks = [
        ("inverse_kline_daily", symbol, day)
        for symbol in SYMBOL_PAIRS
        for day in REPAIR_DAYS
    ]
    repaired_rows: dict[tuple[str, str, str], list[list[str]]] = {}
    records: list[dict[str, object]] = []
    for task in tasks:
        identity, rows, record = _download_archive(task)
        repaired_rows[identity] = rows
        records.append(record)

    artifacts: list[dict[str, object]] = []
    source_artifacts = {
        row["inverse_symbol"]: row for row in source_manifest["artifacts"]
    }
    for inverse_symbol, spot_symbol in SYMBOL_PAIRS.items():
        source_path = source_root / source_artifacts[inverse_symbol]["relative_path"]
        if _sha256(source_path) != source_artifacts[inverse_symbol]["sha256"]:
            raise ValueError(f"Binance source artifact drift: {inverse_symbol}")
        with np.load(source_path, allow_pickle=False) as source:
            arrays = {name: source[name].copy() for name in source.files}
        for day in REPAIR_DAYS:
            parsed = _parse_kline(
                repaired_rows[("inverse_kline_daily", inverse_symbol, day)],
                f"inverse_kline_daily/{inverse_symbol}/{day}",
            )
            if len(parsed) != 1:
                raise ValueError(f"daily repair must contain one candle: {inverse_symbol}/{day}")
            timestamp, row = next(iter(parsed.items()))
            updates = {
                "inverse_open": row[0],
                "inverse_high": row[1],
                "inverse_contract_volume": row[4],
                "inverse_base_volume": row[5],
            }
            old_times = arrays["inverse_open_time_ms"]
            new_times: np.ndarray | None = None
            for key, value in updates.items():
                candidate_times, candidate_values = _append(
                    old_times, arrays[key], timestamp, value
                )
                if new_times is None:
                    new_times = candidate_times
                elif not np.array_equal(new_times, candidate_times):
                    raise AssertionError("daily repair timestamps diverged")
                arrays[key] = candidate_values
            arrays["inverse_open_time_ms"] = new_times
        if arrays["inverse_open_time_ms"].size != EXPECTED_DAYS:
            raise ValueError(f"inverse daily repair remains incomplete: {inverse_symbol}")
        expected = np.arange(
            np.datetime64("2021-01-01", "D"),
            np.datetime64("2025-01-01", "D"),
            dtype="datetime64[D]",
        ).astype("datetime64[ms]").astype(np.int64)
        if not np.array_equal(arrays["inverse_open_time_ms"], expected):
            raise ValueError(f"inverse daily repair remains non-contiguous: {inverse_symbol}")
        path = partial / f"DEVELOPMENT_{inverse_symbol}.npz"
        np.savez_compressed(path, **arrays)
        artifacts.append(
            {
                "inverse_symbol": inverse_symbol,
                "spot_symbol": spot_symbol,
                "relative_path": path.name,
                "sha256": _sha256(path),
                "bytes": path.stat().st_size,
                "inverse_days": int(arrays["inverse_open_time_ms"].size),
                "spot_days": int(arrays["spot_open_time_ms"].size),
                "funding_events": int(arrays["funding_timestamp_ms"].size),
            }
        )

    manifest: dict[str, object] = {
        "schema_version": "1.0",
        "dataset_id": "m03_lineage_006_binance_static_cm_development_2021_2024_kline_repaired",
        "phase": "DEVELOPMENT_OPEN_BLOCKED_BY_FUNDING_GAPS",
        "source_manifest_sha256": EXPECTED_SOURCE_MANIFEST_SHA256,
        "source_root": str(source_root),
        "repair_days": list(REPAIR_DAYS),
        "repair_archives": records,
        "artifacts": artifacts,
        "data_quality": {
            "inverse_klines_contiguous": True,
            "spot_klines_contiguous": True,
            "funding_complete": False,
            "funding_missing_full_month_end_days_2022_2023": 18,
            "funding_incomplete_month_end_days_2024": 12,
        },
        "credentials_used": False,
        "api_endpoints_used": False,
        "order_endpoints_used": False,
        "mainnet_execution_used": False,
        "sealed_holdout_acquired": False,
        "b10_validation_policy": "CONSUMED_PROHIBITED_NOT_READ",
        "b10_test_confirmation": "SEALED_UNOPENED",
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
    }
    manifest_path = partial / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    partial.rename(output_root)
    manifest["manifest_sha256"] = _sha256(output_root / "manifest.json")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    result = repair(args.source_root, args.output_root)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
