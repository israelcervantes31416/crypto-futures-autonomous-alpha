"""Derive a TRAIN-only intraday execution cache from the public B24 panel.

The output keeps only the 16 posterior 15-minute bars needed to execute a
daily account-level rebalance from 00:30 through 04:15 UTC.  Funding cash is
partitioned around those fills.  The loader accepts only manifest-declared
``TRAIN`` artifacts under ``dataset/research`` and never resolves sealed data.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


BARS_PER_DAY = 96
EXECUTION_START_BAR = 2
EXECUTION_SLICES = 16
EXECUTION_STOP_BAR = EXECUTION_START_BAR + EXECUTION_SLICES


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def derive_train_execution_cache(
    *, dataset_root: Path, daily_cache: Path, output: Path, verify_hashes: bool = True
) -> dict[str, object]:
    manifest_path = dataset_root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("sealed_splits_opened") not in ([], None):
        raise RuntimeError("source manifest reports an opened sealed split")
    rows = sorted(
        (row for row in manifest["artifacts"] if row["split"] == "TRAIN"),
        key=lambda row: row["symbol"],
    )
    if not rows:
        raise ValueError("manifest has no TRAIN artifacts")
    with np.load(daily_cache, allow_pickle=False) as source:
        daily = {key: source[key] for key in source.files}
    symbols = [str(value) for value in daily["symbols"]]
    if symbols != [str(row["symbol"]) for row in rows]:
        raise ValueError("daily cache symbols do not match the TRAIN manifest")

    execution_open: list[np.ndarray] = []
    execution_quote_volume: list[np.ndarray] = []
    funding_before: list[np.ndarray] = []
    funding_during: list[np.ndarray] = []
    funding_after: list[np.ndarray] = []
    source_hashes: list[str] = []
    expected_days = daily["day_ms"].astype(np.int64)
    for row in rows:
        source_path = dataset_root / "research" / f"TRAIN_{row['symbol']}.npz"
        if source_path.parent != dataset_root / "research":
            raise PermissionError("TRAIN path invariant failed")
        observed = sha256_file(source_path) if verify_hashes else str(row["sha256"])
        if observed != row["sha256"]:
            raise ValueError(f"checksum mismatch for {source_path.name}")
        source_hashes.append(observed)
        with np.load(source_path, allow_pickle=False) as panel:
            opens = panel["opens"].astype(np.int64)
            if opens.size % BARS_PER_DAY:
                raise ValueError(f"non-daily-aligned grid in {source_path.name}")
            shape = (-1, BARS_PER_DAY)
            days = opens.reshape(shape)[:, 0]
            if not np.array_equal(days, expected_days):
                raise ValueError(f"daily grid mismatch in {source_path.name}")
            open_bars = panel["open"].astype(np.float64, copy=False).reshape(shape)
            quote_bars = panel["quote_volume"].astype(np.float64, copy=False).reshape(shape)
            mark = panel["mark_close"].astype(np.float64, copy=False)
            rate = panel["funding_applied"].astype(np.float64, copy=False)
            prior_mark = np.concatenate(([np.nan], mark[:-1]))
            cash = np.where(
                np.isfinite(prior_mark) & np.isfinite(rate), -prior_mark * rate, 0.0
            ).reshape(shape)
            execution_open.append(open_bars[:, EXECUTION_START_BAR:EXECUTION_STOP_BAR])
            execution_quote_volume.append(
                quote_bars[:, EXECUTION_START_BAR:EXECUTION_STOP_BAR]
            )
            # A funding event stamped on the first execution bar belongs to the
            # pre-fill position, matching the established B24 ordering contract.
            funding_before.append(cash[:, : EXECUTION_START_BAR + 1].sum(axis=1))
            during = cash[:, EXECUTION_START_BAR:EXECUTION_STOP_BAR].copy()
            during[:, 0] = 0.0
            funding_during.append(during)
            funding_after.append(cash[:, EXECUTION_STOP_BAR:].sum(axis=1))

    arrays: dict[str, np.ndarray] = {
        key: daily[key]
        for key in (
            "day_ms", "symbols", "membership", "close", "high", "low",
            "quote_volume",
        )
    }
    # Source lists are symbol-major; transpose into day, symbol, slice.
    arrays["execution_open"] = np.stack(execution_open, axis=1)
    arrays["execution_quote_volume"] = np.stack(execution_quote_volume, axis=1)
    arrays["funding_cash_before_execution_per_unit"] = np.column_stack(funding_before)
    arrays["funding_cash_during_execution_per_unit"] = np.stack(funding_during, axis=1)
    arrays["funding_cash_after_execution_per_unit"] = np.column_stack(funding_after)
    output.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output, **arrays)
    return {
        "schema_version": "1.0",
        "dataset_id": manifest["dataset_id"],
        "split": "TRAIN_ONLY",
        "manifest_sha256": sha256_file(manifest_path),
        "daily_cache_sha256": sha256_file(daily_cache),
        "source_split_aggregate_sha256": hashlib.sha256(
            "".join(source_hashes).encode("ascii")
        ).hexdigest(),
        "source_hashes_verified": len(source_hashes) if verify_hashes else 0,
        "execution_start_bar": EXECUTION_START_BAR,
        "execution_slices": EXECUTION_SLICES,
        "days": int(expected_days.size),
        "symbols": len(symbols),
        "output_sha256": sha256_file(output),
        "sealed_files_opened": 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--daily-cache", type=Path, default=Path("data/derived/b24/train_daily.npz"))
    parser.add_argument(
        "--output", type=Path, default=Path("data/derived/b24/train_execution_4h.npz")
    )
    parser.add_argument("--skip-hash-verification", action="store_true")
    args = parser.parse_args()
    result = derive_train_execution_cache(
        dataset_root=args.dataset_root,
        daily_cache=args.daily_cache,
        output=args.output,
        verify_hashes=not args.skip_hash_verification,
    )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
