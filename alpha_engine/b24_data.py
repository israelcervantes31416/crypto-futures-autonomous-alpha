"""Derive a small TRAIN-only daily cache from the public B24 15-minute panel.

The B24 manifest physically separates research and sealed arrays.  This module
only accepts ``dataset/research/TRAIN_*.npz`` and never resolves paths under
``dataset/sealed``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


BARS_PER_DAY = 96
EXECUTION_BAR = 2  # decision at prior 23:45 close, third posterior open = 00:30


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _last_finite(values: np.ndarray) -> np.ndarray:
    result = np.full(values.shape[0], np.nan, dtype=np.float64)
    for offset in range(values.shape[1] - 1, -1, -1):
        mask = ~np.isfinite(result) & np.isfinite(values[:, offset])
        result[mask] = values[mask, offset]
    return result


def _month_start_ms(day_ms: int) -> int:
    day = np.datetime64(day_ms, "ms").astype("datetime64[M]")
    return int(day.astype("datetime64[ms]").astype(np.int64))


def derive_daily(
    *,
    dataset_root: Path,
    output: Path,
    split: str = "TRAIN",
    verify_hashes: bool = True,
    sealed_validation_authorized: bool = False,
) -> dict[str, object]:
    split = split.upper()
    if split == "TEST":
        raise PermissionError("TEST is reserved for authorized CONFIRMATION")
    if split not in {"TRAIN", "VALIDATION"}:
        raise ValueError("split must be TRAIN or VALIDATION")
    if split == "VALIDATION" and not sealed_validation_authorized:
        # Fail before resolving the dataset root or reading any manifest/file.
        raise PermissionError("sealed VALIDATION requires explicit authorization")
    manifest_path = dataset_root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("sealed_splits_opened") not in ([], None):
        raise RuntimeError("source manifest reports an opened sealed split")
    split_rows = sorted(
        (row for row in manifest["artifacts"] if row["split"] == split),
        key=lambda row: row["symbol"],
    )
    if not split_rows:
        raise ValueError(f"manifest has no {split} artifacts")
    symbols = [str(row["symbol"]) for row in split_rows]
    fields = (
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
    matrices: dict[str, list[np.ndarray]] = {field: [] for field in fields}
    grid_days: np.ndarray | None = None
    observed_hashes: dict[str, str] = {}
    source_directory = "research" if split == "TRAIN" else "sealed"
    for row in split_rows:
        source = dataset_root / source_directory / f"{split}_{row['symbol']}.npz"
        if source.parent.name != source_directory or not source.name.startswith(
            f"{split}_"
        ):
            raise PermissionError("split path invariant failed")
        if verify_hashes:
            observed = _sha256(source)
            if observed != row["sha256"]:
                raise ValueError(f"checksum mismatch for {source.name}")
            observed_hashes[str(row["symbol"])] = observed
        with np.load(source, allow_pickle=False) as panel:
            opens_ms = panel["opens"]
            if opens_ms.size % BARS_PER_DAY:
                raise ValueError(f"non-daily-aligned grid in {source.name}")
            days = opens_ms.reshape(-1, BARS_PER_DAY)[:, 0]
            if grid_days is None:
                grid_days = days.copy()
            elif not np.array_equal(grid_days, days):
                raise ValueError("TRAIN symbol grids are not aligned")
            shape = (-1, BARS_PER_DAY)
            open_bars = panel["open"].reshape(shape)
            high_bars = panel["high"].reshape(shape)
            low_bars = panel["low"].reshape(shape)
            close_bars = panel["close"].reshape(shape)
            quote_bars = panel["quote_volume"].reshape(shape)
            mark = panel["mark_close"].astype(np.float64, copy=False)
            funding = panel["funding_applied"].astype(np.float64, copy=False)
            prior_mark = np.concatenate(([np.nan], mark[:-1]))
            funding_cash = np.where(
                np.isfinite(prior_mark) & np.isfinite(funding),
                -prior_mark * funding,
                0.0,
            ).reshape(shape)
            premium_bars = panel["premium_close"].reshape(shape)
            taker_quote = panel["taker_buy_quote"].reshape(shape)

            finite_quote = np.isfinite(quote_bars)
            quote_daily = np.where(finite_quote, quote_bars, 0.0).sum(axis=1)
            quote_daily[~finite_quote.any(axis=1)] = np.nan
            finite_taker = np.isfinite(taker_quote)
            taker_daily = np.where(finite_taker, taker_quote, 0.0).sum(axis=1)
            imbalance = np.divide(
                2.0 * taker_daily,
                quote_daily,
                out=np.full_like(quote_daily, np.nan),
                where=np.isfinite(quote_daily) & (quote_daily > 0),
            ) - 1.0
            high_daily = np.max(
                np.where(np.isfinite(high_bars), high_bars, -np.inf), axis=1
            )
            low_daily = np.min(
                np.where(np.isfinite(low_bars), low_bars, np.inf), axis=1
            )
            high_daily[~np.isfinite(high_daily)] = np.nan
            low_daily[~np.isfinite(low_daily)] = np.nan
            funding_bars = funding.reshape(shape)
            funding_daily = np.where(np.isfinite(funding_bars), funding_bars, 0.0).sum(axis=1)

            matrices["execution_open"].append(open_bars[:, EXECUTION_BAR].copy())
            matrices["execution_quote_volume"].append(
                quote_bars[:, EXECUTION_BAR].copy()
            )
            matrices["high"].append(high_daily)
            matrices["low"].append(low_daily)
            matrices["close"].append(_last_finite(close_bars))
            matrices["quote_volume"].append(quote_daily)
            matrices["funding_rate"].append(funding_daily)
            matrices["funding_cash_full_per_unit"].append(funding_cash.sum(axis=1))
            matrices["funding_cash_after_entry_per_unit"].append(
                funding_cash[:, EXECUTION_BAR + 1 :].sum(axis=1)
            )
            matrices["funding_cash_before_exit_per_unit"].append(
                funding_cash[:, : EXECUTION_BAR + 1].sum(axis=1)
            )
            matrices["premium_close"].append(_last_finite(premium_bars))
            matrices["taker_imbalance"].append(imbalance)

    assert grid_days is not None
    universe_path = dataset_root / "universe_monthly.json"
    universe = json.loads(universe_path.read_text(encoding="utf-8"))
    membership = np.zeros((grid_days.size, len(symbols)), dtype=np.bool_)
    symbol_to_column = {symbol: column for column, symbol in enumerate(symbols)}
    for day_index, day_ms in enumerate(grid_days):
        month_symbols = universe.get(str(_month_start_ms(int(day_ms))), [])
        for symbol in month_symbols:
            column = symbol_to_column.get(symbol)
            if column is not None:
                membership[day_index, column] = True

    output.parent.mkdir(parents=True, exist_ok=True)
    arrays: dict[str, np.ndarray] = {
        "day_ms": grid_days,
        "symbols": np.asarray(symbols),
        "membership": membership,
    }
    arrays.update({key: np.column_stack(value) for key, value in matrices.items()})
    np.savez_compressed(output, **arrays)
    aggregate_hash = hashlib.sha256(
        "".join(row["sha256"] for row in split_rows).encode("ascii")
    ).hexdigest()
    split_lineage = manifest["lineage"]["splits"][split.lower()]
    return {
        "schema_version": "1.0",
        "dataset_id": manifest["dataset_id"],
        "source": "BINANCE_DATA_VISION_PUBLIC_MONTHLY_ARCHIVES",
        "split": split,
        "source_start_utc": split_lineage["start_utc"],
        "source_end_utc_exclusive": split_lineage["end_utc_exclusive"],
        "source_split_aggregate_sha256": aggregate_hash,
        "universe_monthly_sha256": manifest["universe_monthly_sha256"],
        "output_sha256": _sha256(output),
        "symbols": len(symbols),
        "days": int(grid_days.size),
        "sealed_files_opened": len(split_rows) if split == "VALIDATION" else 0,
        "source_hashes_verified": len(observed_hashes),
    }


def derive_train_daily(
    *, dataset_root: Path, output: Path, verify_hashes: bool = True
) -> dict[str, object]:
    return derive_daily(
        dataset_root=dataset_root,
        output=output,
        split="TRAIN",
        verify_hashes=verify_hashes,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("data/derived/b24/train_daily.npz"))
    parser.add_argument("--split", choices=("TRAIN", "VALIDATION"), default="TRAIN")
    parser.add_argument("--authorize-sealed-validation", action="store_true")
    parser.add_argument("--skip-hash-verification", action="store_true")
    args = parser.parse_args()
    result = derive_daily(
        dataset_root=args.dataset_root,
        output=args.output,
        split=args.split,
        verify_hashes=not args.skip_hash_verification,
        sealed_validation_authorized=args.authorize_sealed_validation,
    )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
