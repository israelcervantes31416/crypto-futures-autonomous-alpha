"""Daily basis-aware DEVELOPMENT replay for unconditional cash-and-carry."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from .portfolio import _path_metrics


REFERENCE_CAPITAL = 100_000.0
DAY_MS = 86_400_000
DEVELOPMENT_END_MS_EXCLUSIVE = int(np.datetime64("2025-12-08", "ms").astype(np.int64))
EXPECTED_FUNDING_MANIFEST_SHA256 = "5164b7b02a07c1e57a1ce81e7ce876e77460d6863c95a1c1b9482b89922435bb"
EXPECTED_KLINE_MANIFEST_SHA256 = "7cc536b76ad324133ba3d018d3678ad5b7296e17ef5847ac0018b49fbc65bb48"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _validate_manifest(path: Path, expected_sha256: str) -> dict[str, object]:
    if _sha256(path) != expected_sha256:
        raise ValueError(f"DEVELOPMENT manifest checksum mismatch: {path}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest["phase"] != "DEVELOPMENT_OPEN" or manifest["sealed_holdout_acquired"]:
        raise PermissionError("lineage-005 accepts open DEVELOPMENT data only")
    if int(manifest["requested_period_ms"][1]) > DEVELOPMENT_END_MS_EXCLUSIVE:
        raise PermissionError("lineage-005 data extends beyond DEVELOPMENT")
    if manifest["credentials_used"] or manifest["order_endpoints_used"]:
        raise PermissionError("lineage-005 source contract violated")
    return manifest


def load_panel(
    funding_root: Path, kline_root: Path
) -> tuple[np.ndarray, np.ndarray, dict[str, np.ndarray], dict[str, object]]:
    funding_manifest_path = funding_root / "manifest.json"
    kline_manifest_path = kline_root / "manifest.json"
    funding_manifest = _validate_manifest(
        funding_manifest_path, EXPECTED_FUNDING_MANIFEST_SHA256
    )
    kline_manifest = _validate_manifest(
        kline_manifest_path, EXPECTED_KLINE_MANIFEST_SHA256
    )
    if funding_manifest["requested_period_ms"] != kline_manifest["requested_period_ms"]:
        raise ValueError("funding and kline periods differ")
    if funding_manifest["symbols"] != kline_manifest["symbols"]:
        raise ValueError("funding and kline universes differ")

    start_ms, end_ms = (int(value) for value in funding_manifest["requested_period_ms"])
    days = np.arange(start_ms, end_ms, DAY_MS, dtype=np.int64)
    symbols = np.asarray([str(value) for value in funding_manifest["symbols"]])
    shape = (days.size, symbols.size)
    spot_open = np.full(shape, np.nan, dtype=np.float64)
    spot_low = np.full(shape, np.nan, dtype=np.float64)
    perp_open = np.full(shape, np.nan, dtype=np.float64)
    perp_high = np.full(shape, np.nan, dtype=np.float64)
    funding_total = np.full(shape, np.nan, dtype=np.float64)
    funding_after_open = np.full(shape, np.nan, dtype=np.float64)
    day_to_row = {int(day): row for row, day in enumerate(days)}

    kline_artifacts = {
        (str(row["category"]), str(row["symbol"])): row
        for row in kline_manifest["artifacts"]
    }
    funding_artifacts = {
        str(row["symbol"]): row for row in funding_manifest["artifacts"]
    }
    coverage: dict[str, object] = {}
    for column, symbol_value in enumerate(symbols):
        symbol = str(symbol_value)
        for category, target in (("spot", spot_open), ("linear", perp_open)):
            artifact = kline_artifacts[(category, symbol)]
            path = kline_root / artifact["relative_path"]
            if _sha256(path) != artifact["sha256"]:
                raise ValueError(f"kline checksum mismatch for {category} {symbol}")
            with np.load(path, allow_pickle=False) as source:
                timestamps = source["open_time_ms"]
                opens = source["open"]
                lows = source["low"] if category == "spot" else None
                highs = source["high"] if category == "linear" else None
            for source_row, (timestamp, value) in enumerate(zip(timestamps, opens)):
                row = day_to_row.get(int(timestamp))
                if row is not None:
                    target[row, column] = float(value)
                    if category == "spot":
                        spot_low[row, column] = float(lows[source_row])
                    else:
                        perp_high[row, column] = float(highs[source_row])

        funding_artifact = funding_artifacts[symbol]
        funding_path = funding_root / funding_artifact["relative_path"]
        if _sha256(funding_path) != funding_artifact["sha256"]:
            raise ValueError(f"funding checksum mismatch for {symbol}")
        totals: dict[int, float] = {}
        after_open: dict[int, float] = {}
        with np.load(funding_path, allow_pickle=False) as source:
            timestamps = source["timestamp_ms"]
            rates = source["funding_rate"]
        for timestamp_value, rate_value in zip(timestamps, rates):
            timestamp = int(timestamp_value)
            day = timestamp // DAY_MS * DAY_MS
            if day not in day_to_row:
                continue
            rate = float(rate_value)
            totals[day] = totals.get(day, 0.0) + rate
            if timestamp > day:
                after_open[day] = after_open.get(day, 0.0) + rate
        for day, value in totals.items():
            row = day_to_row[day]
            funding_total[row, column] = value
            funding_after_open[row, column] = after_open.get(day, 0.0)

        common = (
            np.isfinite(spot_open[:, column])
            & np.isfinite(perp_open[:, column])
            & np.isfinite(funding_total[:, column])
        )
        finite = np.flatnonzero(common)
        if finite.size < 2:
            raise ValueError(f"insufficient common observations for {symbol}")
        interior = common[finite[0] : finite[-1] + 1]
        if not np.all(interior):
            gaps = int(np.count_nonzero(~interior))
            raise ValueError(f"non-contiguous common panel for {symbol}: {gaps} gaps")
        coverage[symbol] = {
            "common_days": int(finite.size),
            "first_day_ms": int(days[finite[0]]),
            "last_day_ms": int(days[finite[-1]]),
        }

    panel = {
        "spot_open": spot_open,
        "spot_low": spot_low,
        "perp_open": perp_open,
        "perp_high": perp_high,
        "funding_total": funding_total,
        "funding_after_open": funding_after_open,
    }
    metadata = {
        "funding_manifest_sha256": _sha256(funding_manifest_path),
        "kline_manifest_sha256": _sha256(kline_manifest_path),
        "period_ms": [start_ms, end_ms],
        "coverage": coverage,
    }
    return days, symbols, panel, metadata


def simulate(
    *,
    days: np.ndarray,
    symbols: np.ndarray,
    panel: dict[str, np.ndarray],
    transition_cost_bps: float,
    funding_multiplier: float = 1.0,
    rebalance_days: int | None = None,
) -> tuple[dict[str, object], dict[str, np.ndarray]]:
    shape = (days.size, symbols.size)
    if any(np.asarray(panel[name]).shape != shape for name in panel):
        raise ValueError("lineage-005 panel shape mismatch")
    spot_open = panel["spot_open"]
    perp_open = panel["perp_open"]
    perp_high = panel["perp_high"]
    funding_total = panel["funding_total"]
    funding_after_open = panel["funding_after_open"]
    slot_capital = REFERENCE_CAPITAL / symbols.size
    leg_notional = slot_capital / 2.0

    daily = np.zeros(days.size, dtype=np.float64)
    by_symbol = np.zeros(symbols.size, dtype=np.float64)
    funding_component = np.zeros(shape, dtype=np.float64)
    spot_component = np.zeros(shape, dtype=np.float64)
    perp_component = np.zeros(shape, dtype=np.float64)
    cost_component = np.zeros(shape, dtype=np.float64)
    active = np.zeros(shape, dtype=np.bool_)
    transitions = 0
    rebalances = 0
    rebalance_traded_notional = 0.0
    worst_perp_loss_ratio = 0.0

    for column in range(symbols.size):
        common = (
            np.isfinite(spot_open[:, column])
            & np.isfinite(perp_open[:, column])
            & np.isfinite(funding_total[:, column])
        )
        finite = np.flatnonzero(common)
        first, last = int(finite[0]), int(finite[-1])
        # Equal base quantity is the delta-neutral contract. Using independent
        # dollar notionals would leave a basis-sized directional residual.
        hedge_qty = leg_notional / max(
            float(spot_open[first, column]), float(perp_open[first, column])
        )
        spot_qty = hedge_qty
        perp_qty = hedge_qty

        entry_cost = slot_capital * transition_cost_bps / 10_000.0
        cost_component[first, column] -= entry_cost
        transitions += 1
        reset_perp_price = float(perp_open[first, column])
        for day in range(first, last):
            if (
                rebalance_days is not None
                and day > first
                and (day - first) % rebalance_days == 0
            ):
                new_qty = leg_notional / max(
                    float(spot_open[day, column]), float(perp_open[day, column])
                )
                traded_notional = abs(new_qty - hedge_qty) * (
                    float(spot_open[day, column]) + float(perp_open[day, column])
                )
                rebalance_cost = traded_notional * transition_cost_bps / 10_000.0
                cost_component[day, column] -= rebalance_cost
                rebalance_traded_notional += traded_notional
                rebalances += 1
                hedge_qty = new_qty
                spot_qty = new_qty
                perp_qty = new_qty
                reset_perp_price = float(perp_open[day, column])
            active[day, column] = True
            spot_pnl = spot_qty * (
                float(spot_open[day + 1, column]) - float(spot_open[day, column])
            )
            perp_pnl = -perp_qty * (
                float(perp_open[day + 1, column]) - float(perp_open[day, column])
            )
            rate = (
                float(funding_after_open[day, column])
                if day == first
                else float(funding_total[day, column])
            )
            funding_pnl = (
                funding_multiplier * perp_qty * float(perp_open[day, column]) * rate
            )
            spot_component[day, column] = spot_pnl
            perp_component[day, column] = perp_pnl
            funding_component[day, column] = funding_pnl
            worst_perp_loss_ratio = max(
                worst_perp_loss_ratio,
                max(
                    0.0,
                    perp_qty
                    * (float(perp_high[day, column]) - reset_perp_price)
                    / leg_notional,
                ),
            )
        exit_cost = slot_capital * transition_cost_bps / 10_000.0
        cost_component[last, column] -= exit_cost
        transitions += 1

    net_matrix = funding_component + spot_component + perp_component + cost_component
    daily[:] = np.sum(net_matrix, axis=1)
    by_symbol[:] = np.sum(net_matrix, axis=0)
    metrics = _path_metrics(
        daily,
        days,
        REFERENCE_CAPITAL,
        {str(symbol): float(value) for symbol, value in zip(symbols, by_symbol)},
    )
    totals = {
        "funding_pnl": float(np.sum(funding_component)),
        "spot_price_pnl": float(np.sum(spot_component)),
        "perpetual_price_pnl": float(np.sum(perp_component)),
        "transition_cost_pnl": float(-np.sum(cost_component)),
        "net_pnl": float(np.sum(net_matrix)),
    }
    if not np.isclose(
        totals["funding_pnl"]
        + totals["spot_price_pnl"]
        + totals["perpetual_price_pnl"]
        - totals["transition_cost_pnl"],
        totals["net_pnl"],
        atol=1e-9,
    ):
        raise AssertionError("aggregate lineage-005 ledger does not reconcile")
    ledger = {
        "day_ms": np.repeat(days, symbols.size),
        "symbol": np.tile(symbols, days.size),
        "active": active.reshape(-1),
        "funding_pnl": funding_component.reshape(-1),
        "spot_price_pnl": spot_component.reshape(-1),
        "perpetual_price_pnl": perp_component.reshape(-1),
        "cost_pnl": cost_component.reshape(-1),
        "net_pnl": net_matrix.reshape(-1),
    }
    return (
        {
            "metrics": metrics,
            "components": totals,
            "transitions": transitions,
            "rebalances": rebalances,
            "rebalance_traded_notional": rebalance_traded_notional,
            "rebalance_days": rebalance_days,
            "active_symbol_days": int(np.count_nonzero(active)),
            "max_standalone_perpetual_loss_to_initial_margin": worst_perp_loss_ratio,
        },
        ledger,
    )


def run(
    funding_root: Path,
    kline_root: Path,
    output: Path | None,
    ledger_output: Path | None,
) -> dict[str, object]:
    days, symbols, panel, metadata = load_panel(funding_root, kline_root)
    baseline, ledger = simulate(
        days=days, symbols=symbols, panel=panel, transition_cost_bps=18.0
    )
    adverse, _ = simulate(
        days=days, symbols=symbols, panel=panel, transition_cost_bps=25.0
    )
    inverted, _ = simulate(
        days=days,
        symbols=symbols,
        panel=panel,
        transition_cost_bps=18.0,
        funding_multiplier=-1.0,
    )
    zero_funding, _ = simulate(
        days=days,
        symbols=symbols,
        panel=panel,
        transition_cost_bps=18.0,
        funding_multiplier=0.0,
    )

    ledger_sha256 = None
    if ledger_output:
        if ledger_output.exists():
            raise FileExistsError(f"ledger output already exists: {ledger_output}")
        ledger_output.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(ledger_output, **ledger)
        ledger_sha256 = _sha256(ledger_output)
        with np.load(ledger_output, allow_pickle=False) as persisted:
            persisted_net = float(np.sum(persisted["net_pnl"]))
        if not np.isclose(persisted_net, baseline["components"]["net_pnl"], atol=1e-9):
            raise AssertionError("persisted lineage-005 ledger does not reconcile")

    metrics = baseline["metrics"]
    result = {
        "schema_version": "1.0",
        "phase": "DEVELOPMENT_REPLAY",
        "lineage_id": "M03-LINEAGE-005-UNCONDITIONAL-CASH-CARRY",
        "candidate_id": "CARRY-STATIC-FIXED-10",
        "mechanism": "unconditional long-spot short-perpetual carry with basis PnL",
        "parameters_optimized": False,
        "symbols_selected": False,
        "metadata": metadata,
        "symbols": symbols.tolist(),
        "cost_contract": {
            "baseline_transition_bps": 18.0,
            "baseline_round_trip_bps": 36.0,
            "adverse_transition_bps": 25.0,
            "adverse_round_trip_bps": 50.0,
        },
        "approximation_limits": [
            "DAILY_OPEN_PRICE_PATH",
            "FUNDING_NOTIONAL_AT_DAILY_OPEN_NOT_EVENT_MARK",
            "NO_INTRADAY_LIQUIDATION_PATH",
            "NO_MARGIN_TRANSFER_OR_VENUE_DEFAULT_MODEL",
        ],
        "baseline": baseline,
        "adverse_cost": adverse,
        "controls": {
            "funding_sign_inverted": inverted,
            "funding_zero_basis_only": zero_funding,
        },
        "ledger": {
            "path": str(ledger_output) if ledger_output else None,
            "sha256": ledger_sha256,
            "rows": int(ledger["net_pnl"].size),
            "reconciled": True,
            "versioned": False,
        },
        "replay_passed": (
            float(metrics["net_pnl"]) > 0
            and float(adverse["metrics"]["net_pnl"]) > 0
            and int(metrics["positive_chronological_halves"]) == 2
            and int(metrics["positive_years"]) >= 3
            and float(metrics["leave_best_symbol_pnl"]) > 0
            and float(metrics["leave_best_month_pnl"]) > 0
            and metrics["max_single_symbol_share"] is not None
            and float(metrics["max_single_symbol_share"]) <= 0.40
            and float(inverted["metrics"]["net_pnl"]) < 0
        ),
        "qualification_status": "NOT_QUALIFIED_EVENT_TIME_HARDENING_REQUIRED",
        "sealed_files_opened": 0,
        "b10_validation_policy": "CONSUMED_PROHIBITED_NOT_READ",
        "b10_test_confirmation": "SEALED_UNOPENED",
        "independent_cross_agent_reproduction": "PENDING",
    }
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--funding-root", type=Path, required=True)
    parser.add_argument("--kline-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--ledger-output", type=Path)
    args = parser.parse_args()
    result = run(args.funding_root, args.kline_root, args.output, args.ledger_output)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
