"""Derive a daily cache from B10 TRAIN without resolving sealed artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


BARS_PER_DAY = 96
EXECUTION_BAR = 2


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
    month = np.datetime64(day_ms, "ms").astype("datetime64[M]")
    return int(month.astype("datetime64[ms]").astype(np.int64))


def derive_b10_daily(
    *,
    root: Path,
    output: Path,
    split: str = "TRAIN",
    verify_hashes: bool = True,
    sealed_validation_authorized: bool = False,
) -> dict[str, object]:
    split = split.upper()
    if split == "TEST":
        raise PermissionError("B10 TEST is reserved for authorized CONFIRMATION")
    if split not in {"TRAIN", "VALIDATION"}:
        raise ValueError("split must be TRAIN or VALIDATION")
    if split == "VALIDATION" and not sealed_validation_authorized:
        raise PermissionError("sealed B10 VALIDATION requires explicit authorization")
    manifest_path = root / "dataset" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("sealed_splits") != ["VALIDATION", "TEST"]:
        raise RuntimeError("unexpected B10 sealed-split contract")
    if not manifest["lineage"]["splits"].get("only_train_openable_in_b10"):
        raise RuntimeError("B10 manifest does not declare TRAIN-only access")
    rows = sorted(
        (row for row in manifest["artifacts"] if row["split"] == split.lower()),
        key=lambda row: row["symbol"],
    )
    if len(rows) != len(manifest["lineage"]["symbols"]):
        raise ValueError("B10 TRAIN artifact/symbol mismatch")
    symbols = [str(row["symbol"]) for row in rows]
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
    for row in rows:
        source = root / row["relative_path"]
        expected_parent = "train" if split == "TRAIN" else "sealed"
        if (
            source.parent.name != expected_parent
            or not source.name.startswith(f"{split}_")
            or (split == "TRAIN" and "sealed" in {part.lower() for part in source.parts})
        ):
            raise PermissionError("B10 split path invariant failed")
        if verify_hashes and _sha256(source) != row["sha256"]:
            raise ValueError(f"checksum mismatch for {source.name}")
        with np.load(source, allow_pickle=False) as panel:
            opens_ms = panel["opens"]
            if opens_ms.size % BARS_PER_DAY:
                raise ValueError(f"non-daily grid in {source.name}")
            shape = (-1, BARS_PER_DAY)
            days = opens_ms.reshape(shape)[:, 0]
            if grid_days is None:
                grid_days = days.copy()
            elif not np.array_equal(grid_days, days):
                raise ValueError("B10 TRAIN grids are not aligned")
            open_bars = panel["open"].reshape(shape)
            high_bars = panel["high"].reshape(shape)
            low_bars = panel["low"].reshape(shape)
            close_bars = panel["close"].reshape(shape)
            quote_bars = panel["quote"].reshape(shape)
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
            funding_daily = np.where(
                np.isfinite(funding_bars), funding_bars, 0.0
            ).sum(axis=1)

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
    split_info = manifest["lineage"]["splits"][split.lower()]
    membership = np.zeros((grid_days.size, len(symbols)), dtype=np.bool_)
    symbol_to_column = {symbol: column for column, symbol in enumerate(symbols)}
    monthly = manifest["lineage"]["universe_monthly"]
    for index, day_ms in enumerate(grid_days):
        if not split_info["start_ms"] <= int(day_ms) < split_info["end_ms_exclusive"]:
            continue
        for symbol in monthly.get(str(_month_start_ms(int(day_ms))), []):
            column = symbol_to_column.get(symbol)
            if column is not None:
                membership[index, column] = True

    output.parent.mkdir(parents=True, exist_ok=True)
    arrays: dict[str, np.ndarray] = {
        "day_ms": grid_days,
        "symbols": np.asarray(symbols),
        "membership": membership,
    }
    arrays.update({key: np.column_stack(value) for key, value in matrices.items()})
    np.savez_compressed(output, **arrays)
    aggregate_hash = hashlib.sha256(
        "".join(row["sha256"] for row in rows).encode("ascii")
    ).hexdigest()
    return {
        "schema_version": "1.0",
        "dataset_id": manifest["dataset_id"],
        "split": split,
        "source": manifest["lineage"]["source"],
        "source_start_ms": split_info["start_ms"],
        "source_end_ms_exclusive": split_info["end_ms_exclusive"],
        "source_split_aggregate_sha256": aggregate_hash,
        "manifest_sha256": _sha256(manifest_path),
        "output_sha256": _sha256(output),
        "symbols": len(symbols),
        "days": int(grid_days.size),
        "sealed_files_opened": len(rows) if split == "VALIDATION" else 0,
        "source_hashes_verified": len(rows) if verify_hashes else 0,
        "survivorship_bias_fully_eliminated": manifest["lineage"][
            "survivorship_bias_fully_eliminated"
        ],
    }


def derive_b10_train_daily(
    *, root: Path, output: Path, verify_hashes: bool = True
) -> dict[str, object]:
    return derive_b10_daily(
        root=root,
        output=output,
        split="TRAIN",
        verify_hashes=verify_hashes,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument(
        "--output", type=Path, default=Path("data/derived/b10/train_daily.npz")
    )
    parser.add_argument("--split", choices=("TRAIN", "VALIDATION"), default="TRAIN")
    parser.add_argument("--authorize-sealed-validation", action="store_true")
    parser.add_argument("--skip-hash-verification", action="store_true")
    args = parser.parse_args()
    result = derive_b10_daily(
        root=args.root,
        output=args.output,
        split=args.split,
        verify_hashes=not args.skip_hash_verification,
        sealed_validation_authorized=args.authorize_sealed_validation,
    )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
