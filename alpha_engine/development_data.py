"""Combine immutable B24 TRAIN and B10 TRAIN caches for lineage-002."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


B24_TRAIN_CACHE_SHA256 = (
    "f4df986f0cbe971fe957f884f96631af7330c5b266361fb995d1f6357e127e22"
)
CORE_FIELDS = (
    "execution_open",
    "execution_quote_volume",
    "high",
    "low",
    "close",
    "quote_volume",
    "funding_rate",
    "funding_cash_full_per_unit",
    "funding_cash_after_entry_per_unit",
    "funding_cash_before_exit_per_unit",
    "premium_close",
    "taker_imbalance",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as source:
        data = {key: source[key] for key in source.files}
    required = {"day_ms", "symbols", "membership", *CORE_FIELDS}
    if set(data) != required:
        raise ValueError(f"unexpected daily-cache schema: {sorted(data)}")
    return data


def combine_train_caches(
    *, b24_cache: Path, b10_cache: Path, output: Path
) -> dict[str, object]:
    if _sha256(b24_cache) != B24_TRAIN_CACHE_SHA256:
        raise ValueError("B24 TRAIN cache checksum mismatch")
    b24 = _load(b24_cache)
    b10 = _load(b10_cache)
    days = np.union1d(b24["day_ms"], b10["day_ms"])
    symbols = np.asarray(
        sorted({str(value) for value in b24["symbols"]} | {str(value) for value in b10["symbols"]})
    )
    day_to_row = {int(day): row for row, day in enumerate(days)}
    symbol_to_column = {str(symbol): column for column, symbol in enumerate(symbols)}
    membership = np.zeros((days.size, symbols.size), dtype=np.bool_)
    arrays = {
        field: np.full((days.size, symbols.size), np.nan, dtype=np.float64)
        for field in CORE_FIELDS
    }

    def overlay(source: dict[str, np.ndarray], *, overwrite: bool) -> None:
        rows = np.asarray([day_to_row[int(day)] for day in source["day_ms"]])
        for source_column, symbol in enumerate(source["symbols"]):
            target_column = symbol_to_column[str(symbol)]
            membership[rows, target_column] |= source["membership"][:, source_column]
            for field in CORE_FIELDS:
                values = source[field][:, source_column]
                target = arrays[field][rows, target_column]
                mask = np.isfinite(values) & (overwrite | ~np.isfinite(target))
                arrays[field][rows[mask], target_column] = values[mask]

    # B24 is authoritative through 2024.  B10 contributes warmup for new symbols
    # in the overlap and becomes authoritative from 2025 onward.
    overlay(b24, overwrite=False)
    b10_start = int(np.datetime64("2025-01-01", "ms").astype(np.int64))
    b10_rows = b10["day_ms"] >= b10_start
    b10_for_overlay = {
        key: (value[b10_rows] if key != "symbols" else value)
        for key, value in b10.items()
    }
    overlay(b10_for_overlay, overwrite=True)
    warmup_rows = b10["day_ms"] < b10_start
    b10_warmup = {
        key: (value[warmup_rows] if key != "symbols" else value)
        for key, value in b10.items()
    }
    overlay(b10_warmup, overwrite=False)

    gaps = np.diff(days)
    if gaps.size and not np.all(gaps == 86_400_000):
        raise ValueError("combined DEVELOPMENT day grid is not contiguous")
    output.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        output,
        day_ms=days,
        symbols=symbols,
        membership=membership,
        **arrays,
    )
    return {
        "schema_version": "1.0",
        "dataset_id": "m02_lineage_002_b24train_b10train",
        "period_start_utc": str(days[0].astype("datetime64[ms]")),
        "period_end_utc_inclusive": str(days[-1].astype("datetime64[ms]")),
        "days": int(days.size),
        "symbols": int(symbols.size),
        "b24_train_cache_sha256": _sha256(b24_cache),
        "b10_train_cache_sha256": _sha256(b10_cache),
        "output_sha256": _sha256(output),
        "sealed_files_opened": 0,
        "b24_validation_policy": "CONSUMED_PROHIBITED_NOT_READ",
        "b24_test_confirmation": "SEALED_UNOPENED",
        "b10_validation": "SEALED_UNOPENED",
        "b10_test_confirmation": "SEALED_UNOPENED",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--b24-cache", type=Path, default=Path("data/derived/b24/train_daily.npz")
    )
    parser.add_argument(
        "--b10-cache", type=Path, default=Path("data/derived/b10/train_daily.npz")
    )
    parser.add_argument(
        "--output", type=Path, default=Path("data/derived/m02_lineage_002/train_daily.npz")
    )
    args = parser.parse_args()
    result = combine_train_caches(
        b24_cache=args.b24_cache, b10_cache=args.b10_cache, output=args.output
    )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
