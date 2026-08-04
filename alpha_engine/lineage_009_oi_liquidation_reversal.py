"""M03 Lineage-009 causal OI-liquidation reversal DEVELOPMENT screen."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .core import CostModel, ExecutionConfig
from .metrics import trade_metrics


BAR_MS = 300_000
HOUR_BARS = 12
LOOKBACK_BARS = 48
ROLLING_BARS = 28 * 24 * HOUR_BARS
ROLLING_HOURS = 28 * 24
HOLD_BARS = 48
OI_PLACEBO_SHIFT_BARS = 7 * 24 * HOUR_BARS
NOTIONAL = 5_000.0
REFERENCE_CAPITAL = 100_000.0
START_MS = int(np.datetime64("2021-12-01", "ms").astype(np.int64))
END_MS_EXCLUSIVE = int(np.datetime64("2024-01-01", "ms").astype(np.int64))
MIDPOINT_MS = START_MS + (END_MS_EXCLUSIVE - START_MS) // 2
SYMBOLS = (
    "ADAUSDT",
    "AVAXUSDT",
    "BNBUSDT",
    "BTCUSDT",
    "DOGEUSDT",
    "ETHUSDT",
    "LINKUSDT",
    "LTCUSDT",
    "SOLUSDT",
    "XRPUSDT",
)
DEVELOPMENT_SHA256 = {
    "ADAUSDT": "cd04c8f971b52eafdb632070609dcf29c0b53216789c48be4c10bb1b038056a1",
    "AVAXUSDT": "552b345086280564cf5a7fee00c0648a6e1fda07e30c73cba44bbfa8b6d2682e",
    "BNBUSDT": "5a12fd20ab5370a3c55a0a83f1b82788797d5d3f8602ff349086f3336f05e7a6",
    "BTCUSDT": "f6d3012b96c4ebc7f336cd5dbb1a097ee8a4e2f64564bd19998f864e045e0146",
    "DOGEUSDT": "cce942b7e30d352ea1a115f9a2c4e481e3ce40836c0470ba1c7cdcd66ce47be4",
    "ETHUSDT": "e922d33b9ee08522a72c6a006289675fdb7c6f32ed1d70f2470034f24aa65e54",
    "LINKUSDT": "aa94ae5792497e98156d1fea239d19869cb4fa8c78ee11e3e69837107fc5239d",
    "LTCUSDT": "045aba563a38a834e7037fc0dd5cbfea747cf65978adf3150ccddcc27f14a1be",
    "SOLUSDT": "fc34705a65485b668fc80b326a417c0b417358f4b3bca776a0ea8d887ca7e5f9",
    "XRPUSDT": "b5375dd53f6cced22e8436cdde69d4ae43d8d332e77e8c677bca8d32a88340a2",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _canonical_sha(payload: dict[str, Any]) -> str:
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def baseline_execution() -> ExecutionConfig:
    return ExecutionConfig(
        fee_bps=5.5,
        half_spread_bps=1.0,
        slippage_bps=1.5,
        impact_coefficient=1.0,
        participation_cap=0.02,
        latency_bars=1,
    )


def adverse_execution() -> ExecutionConfig:
    return ExecutionConfig(
        fee_bps=7.0,
        half_spread_bps=2.0,
        slippage_bps=3.0,
        impact_coefficient=2.0,
        participation_cap=0.02,
        latency_bars=1,
    )


def zero_execution() -> ExecutionConfig:
    return ExecutionConfig(
        fee_bps=0.0,
        half_spread_bps=0.0,
        slippage_bps=0.0,
        impact_coefficient=0.0,
        participation_cap=0.02,
        latency_bars=1,
    )


def load_panels(root: Path) -> dict[str, dict[str, np.ndarray]]:
    panels: dict[str, dict[str, np.ndarray]] = {}
    expected_fields = {
        "grid_ms",
        "open",
        "high",
        "low",
        "close",
        "quote_volume",
        "open_interest",
        "mark",
        "funding_time_ms",
        "funding_rate",
        "funding_interval_hours",
    }
    for symbol in SYMBOLS:
        path = root / f"{symbol}.npz"
        if _sha256(path) != DEVELOPMENT_SHA256[symbol]:
            raise ValueError(f"DEVELOPMENT hash mismatch for {symbol}")
        with np.load(path, allow_pickle=False) as raw:
            if set(raw.files) != expected_fields:
                raise ValueError(f"unexpected panel fields for {symbol}")
            panel = {key: np.asarray(raw[key]).copy() for key in raw.files}
        grid = panel["grid_ms"].astype(np.int64, copy=False)
        if grid[0] != START_MS or grid[-1] != END_MS_EXCLUSIVE - BAR_MS:
            raise ValueError(f"unexpected DEVELOPMENT boundary for {symbol}")
        if np.any(np.diff(grid) != BAR_MS):
            raise ValueError(f"non-5-minute grid for {symbol}")
        if np.any(panel["funding_time_ms"] >= END_MS_EXCLUSIVE):
            raise ValueError(f"post-DEVELOPMENT funding in {symbol}")
        panels[symbol] = panel
    return panels


def feature_events(
    panel: dict[str, np.ndarray], *, oi_placebo_shift_bars: int = 0
) -> list[tuple[int, int]]:
    """Return (decision index, reversal side) without using a future bar."""

    grid = panel["grid_ms"].astype(np.int64, copy=False)
    close = panel["close"].astype(np.float64, copy=False)
    oi = panel["open_interest"].astype(np.float64, copy=False)
    log_return = np.full(close.size, np.nan, dtype=np.float64)
    valid_return = (
        np.isfinite(close[1:])
        & np.isfinite(close[:-1])
        & (close[1:] > 0)
        & (close[:-1] > 0)
    )
    log_return[1:][valid_return] = np.log(
        close[1:][valid_return] / close[:-1][valid_return]
    )
    realized = (
        pd.Series(log_return)
        .rolling(ROLLING_BARS, min_periods=int(0.90 * ROLLING_BARS))
        .std(ddof=0)
        .to_numpy(dtype=np.float64)
    )
    price_move = np.full(close.size, np.nan, dtype=np.float64)
    valid_price = (
        np.isfinite(close[LOOKBACK_BARS:])
        & np.isfinite(close[:-LOOKBACK_BARS])
        & (close[LOOKBACK_BARS:] > 0)
        & (close[:-LOOKBACK_BARS] > 0)
    )
    price_move[LOOKBACK_BARS:][valid_price] = np.log(
        close[LOOKBACK_BARS:][valid_price]
        / close[:-LOOKBACK_BARS][valid_price]
    )
    price_z = price_move / (realized * np.sqrt(LOOKBACK_BARS))

    oi_known = np.concatenate(([np.nan], oi[:-1]))
    if oi_placebo_shift_bars:
        oi_known = np.concatenate(
            (np.full(oi_placebo_shift_bars, np.nan), oi_known[:-oi_placebo_shift_bars])
        )
    oi_change = np.full(oi.size, np.nan, dtype=np.float64)
    base = oi_known[:-LOOKBACK_BARS]
    current = oi_known[LOOKBACK_BARS:]
    valid_oi = np.isfinite(base) & np.isfinite(current) & (base > 0) & (current > 0)
    oi_change[LOOKBACK_BARS:][valid_oi] = current[valid_oi] / base[valid_oi] - 1.0

    decision_indexes = np.flatnonzero((grid // BAR_MS) % HOUR_BARS == HOUR_BARS - 1)
    hourly_oi = pd.Series(oi_change[decision_indexes])
    causal_fifth_percentile = (
        hourly_oi.rolling(ROLLING_HOURS, min_periods=int(0.90 * ROLLING_HOURS))
        .quantile(0.05)
        .shift(1)
        .to_numpy(dtype=np.float64)
    )
    events: list[tuple[int, int]] = []
    for offset, index in enumerate(decision_indexes):
        move = price_z[index]
        change = oi_change[index]
        threshold = causal_fifth_percentile[offset]
        if (
            np.isfinite(move)
            and abs(move) >= 1.5
            and np.isfinite(change)
            and np.isfinite(threshold)
            and change < 0.0
            and change <= threshold
        ):
            events.append((int(index), -1 if move > 0 else 1))
    return events


def _funding_pnl(
    panel: dict[str, np.ndarray], *, entry_ms: int, exit_ms: int, quantity: float
) -> tuple[float, int]:
    times = panel["funding_time_ms"].astype(np.int64, copy=False)
    rates = panel["funding_rate"].astype(np.float64, copy=False)
    grid = panel["grid_ms"].astype(np.int64, copy=False)
    mark = panel["mark"].astype(np.float64, copy=False)
    close = panel["close"].astype(np.float64, copy=False)
    selected = np.flatnonzero((times > entry_ms) & (times <= exit_ms))
    total = 0.0
    for event in selected:
        index = int(np.searchsorted(grid, times[event]))
        known_index = index - 1
        if known_index < 0:
            raise ValueError("funding event lacks prior mark")
        known_mark = mark[known_index]
        if not np.isfinite(known_mark) or known_mark <= 0:
            known_mark = close[known_index]
        if not np.isfinite(known_mark) or known_mark <= 0:
            raise ValueError("funding event lacks finite causal mark")
        total += -quantity * float(known_mark) * float(rates[event])
    return total, int(selected.size)


def simulate_symbol(
    *,
    symbol: str,
    panel: dict[str, np.ndarray],
    events: list[tuple[int, int]],
    execution: ExecutionConfig,
    extra_delay_bars: int = 0,
    direction_multiplier: int = 1,
    include_funding: bool = True,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    model = CostModel(execution)
    grid = panel["grid_ms"].astype(np.int64, copy=False)
    open_price = panel["open"].astype(np.float64, copy=False)
    volume = panel["quote_volume"].astype(np.float64, copy=False)
    trades: list[dict[str, Any]] = []
    last_exit_index = -1
    diagnostics = {"capacity_breaches": 0, "signals": len(events), "overlap_skips": 0}
    for decision_index, raw_side in events:
        entry_index = decision_index + execution.latency_bars + extra_delay_bars
        exit_index = entry_index + HOLD_BARS
        if entry_index <= last_exit_index:
            diagnostics["overlap_skips"] += 1
            continue
        if exit_index >= grid.size or grid[exit_index] >= END_MS_EXCLUSIVE:
            continue
        side = raw_side * direction_multiplier
        entry_reference = float(open_price[entry_index])
        exit_reference = float(open_price[exit_index])
        if not np.isfinite(entry_reference) or entry_reference <= 0:
            continue
        if not np.isfinite(exit_reference) or exit_reference <= 0:
            continue
        requested_quantity = NOTIONAL / entry_reference
        entry_volume = float(volume[entry_index - 1])
        exit_volume = float(volume[exit_index - 1])
        if not np.isfinite(entry_volume) or entry_volume <= 0:
            continue
        if not np.isfinite(exit_volume) or exit_volume <= 0:
            continue
        entry = model.taker_fill(
            side=side,
            requested_quantity=requested_quantity,
            reference_price=entry_reference,
            known_quote_volume=entry_volume,
        )
        exit_fill = model.taker_fill(
            side=-side,
            requested_quantity=requested_quantity,
            reference_price=exit_reference,
            known_quote_volume=exit_volume,
        )
        if entry is None or exit_fill is None:
            continue
        if max(entry.participation, exit_fill.participation) > execution.participation_cap:
            diagnostics["capacity_breaches"] += 1
        signed_quantity = side * requested_quantity
        funding_pnl, funding_events = _funding_pnl(
            panel,
            entry_ms=int(grid[entry_index]),
            exit_ms=int(grid[exit_index]),
            quantity=signed_quantity,
        )
        if not include_funding:
            funding_pnl = 0.0
        price_pnl = signed_quantity * (exit_fill.price - entry.price)
        net = price_pnl + funding_pnl - entry.fee - exit_fill.fee
        trades.append(
            {
                "symbol": symbol,
                "entry_time_ms": int(grid[entry_index]),
                "exit_time_ms": int(grid[exit_index]),
                "side": side,
                "quantity": requested_quantity,
                "price_pnl": price_pnl,
                "funding_pnl": funding_pnl,
                "funding_events": funding_events,
                "fees": entry.fee + exit_fill.fee,
                "execution_cost_attribution": entry.spread_cost
                + entry.slippage_cost
                + entry.impact_cost
                + exit_fill.spread_cost
                + exit_fill.slippage_cost
                + exit_fill.impact_cost,
                "entry_participation": entry.participation,
                "exit_participation": exit_fill.participation,
                "net_pnl": net,
            }
        )
        last_exit_index = exit_index
    return trades, diagnostics


def run_scenario(
    panels: dict[str, dict[str, np.ndarray]],
    events_by_symbol: dict[str, list[tuple[int, int]]],
    *,
    execution: ExecutionConfig,
    extra_delay_bars: int = 0,
    direction_multiplier: int = 1,
    include_funding: bool = True,
) -> dict[str, Any]:
    trades: list[dict[str, Any]] = []
    diagnostics: dict[str, dict[str, int]] = {}
    for symbol in SYMBOLS:
        symbol_trades, symbol_diagnostics = simulate_symbol(
            symbol=symbol,
            panel=panels[symbol],
            events=events_by_symbol[symbol],
            execution=execution,
            extra_delay_bars=extra_delay_bars,
            direction_multiplier=direction_multiplier,
            include_funding=include_funding,
        )
        trades.extend(symbol_trades)
        diagnostics[symbol] = symbol_diagnostics
    trades.sort(key=lambda row: (int(row["exit_time_ms"]), str(row["symbol"])))
    metrics = trade_metrics(
        trades, capital=REFERENCE_CAPITAL, split_midpoint_ms=MIDPOINT_MS
    )
    participation = np.asarray(
        [
            value
            for trade in trades
            for value in (trade["entry_participation"], trade["exit_participation"])
        ],
        dtype=np.float64,
    )
    components = {
        "price_pnl": float(sum(float(row["price_pnl"]) for row in trades)),
        "funding_pnl": float(sum(float(row["funding_pnl"]) for row in trades)),
        "fees": float(sum(float(row["fees"]) for row in trades)),
        "execution_cost_attribution": float(
            sum(float(row["execution_cost_attribution"]) for row in trades)
        ),
        "net_pnl": float(sum(float(row["net_pnl"]) for row in trades)),
        "long_net_pnl": float(
            sum(float(row["net_pnl"]) for row in trades if int(row["side"]) > 0)
        ),
        "short_net_pnl": float(
            sum(float(row["net_pnl"]) for row in trades if int(row["side"]) < 0)
        ),
    }
    if abs(components["net_pnl"] - float(metrics["net_pnl"])) > 1e-8:
        raise AssertionError("campaign metrics do not reconcile")
    return {
        "metrics": metrics,
        "components": components,
        "diagnostics_by_symbol": diagnostics,
        "capacity_breaches": int(
            sum(row["capacity_breaches"] for row in diagnostics.values())
        ),
        "p95_participation": float(np.quantile(participation, 0.95))
        if participation.size
        else None,
        "worst_participation": float(np.max(participation)) if participation.size else None,
        "campaigns_by_side": {
            "long": int(sum(int(row["side"]) > 0 for row in trades)),
            "short": int(sum(int(row["side"]) < 0 for row in trades)),
        },
    }


def evaluate(panels: dict[str, dict[str, np.ndarray]]) -> dict[str, Any]:
    events = {symbol: feature_events(panels[symbol]) for symbol in SYMBOLS}
    placebo_events = {
        symbol: feature_events(
            panels[symbol], oi_placebo_shift_bars=OI_PLACEBO_SHIFT_BARS
        )
        for symbol in SYMBOLS
    }
    baseline = run_scenario(panels, events, execution=baseline_execution())
    adverse = run_scenario(panels, events, execution=adverse_execution())
    funding_zero = run_scenario(
        panels, events, execution=baseline_execution(), include_funding=False
    )
    inverted = run_scenario(
        panels, events, execution=zero_execution(), direction_multiplier=-1
    )
    delayed = run_scenario(
        panels, events, execution=baseline_execution(), extra_delay_bars=3
    )
    oi_placebo = run_scenario(
        panels, placebo_events, execution=baseline_execution()
    )
    metrics = baseline["metrics"]
    baseline_net = float(metrics["net_pnl"])
    floors = {
        "baseline_net_positive": baseline_net > 0,
        "adverse_net_positive": adverse["metrics"]["net_pnl"] > 0,
        "baseline_profit_factor_at_least_1_15": metrics["profit_factor"] is not None
        and metrics["profit_factor"] >= 1.15,
        "campaigns_at_least_100": metrics["campaigns"] >= 100,
        "both_chronological_halves_positive": min(metrics["chronological_halves_pnl"]) > 0,
        "at_least_five_positive_quarters": metrics["positive_quarters"] >= 5,
        "leave_best_trade_day_week_month_symbol_positive": min(
            metrics["leave_best_trade_pnl"],
            metrics["leave_best_day_pnl"],
            metrics["leave_best_week_pnl"],
            metrics["leave_best_month_pnl"],
            metrics["leave_best_symbol_pnl"],
        )
        > 0,
        "maximum_month_share_at_most_35pct": metrics["max_single_month_share"] is not None
        and metrics["max_single_month_share"] <= 0.35,
        "maximum_symbol_share_at_most_35pct": metrics["max_single_symbol_share"] is not None
        and metrics["max_single_symbol_share"] <= 0.35,
        "maximum_drawdown_at_most_15pct": metrics["max_drawdown_fraction"] <= 0.15,
        "expected_shortfall_at_most_2_5pct": metrics["expected_shortfall_975_daily_fraction"] <= 0.025,
        "funding_zero_retains_at_least_90pct": baseline_net > 0
        and funding_zero["metrics"]["net_pnl"] >= 0.90 * baseline_net,
        "inverted_loses_before_cost": inverted["metrics"]["net_pnl"] < 0,
        "delay_positive_both_halves": min(
            delayed["metrics"]["chronological_halves_pnl"]
        )
        > 0,
        "oi_placebo_retains_at_most_50pct": baseline_net > 0
        and oi_placebo["metrics"]["net_pnl"] <= 0.50 * baseline_net,
        "no_capacity_breaches": baseline["capacity_breaches"] == 0,
        "p95_participation_at_most_1pct": baseline["p95_participation"] is not None
        and baseline["p95_participation"] <= 0.01,
        "worst_participation_at_most_2pct": baseline["worst_participation"] is not None
        and baseline["worst_participation"] <= 0.02,
    }
    passed = all(floors.values())
    result: dict[str, Any] = {
        "schema_version": "1.0",
        "lineage_id": "M03-LINEAGE-009-OI-LIQUIDATION-REVERSAL",
        "phase": "DEVELOPMENT",
        "development_period_ms": [START_MS, END_MS_EXCLUSIVE],
        "symbols": list(SYMBOLS),
        "candidate": {
            "decision": "COMPLETED_UTC_HOUR",
            "oi_lag_bars": 1,
            "shock_lookback_hours": 4,
            "oi_causal_quantile": 0.05,
            "distribution_days": 28,
            "minimum_absolute_price_z": 1.5,
            "hold_hours": 4,
            "notional_per_campaign": NOTIONAL,
            "maximum_portfolio_gross_fraction": 0.5,
        },
        "source_sha256": DEVELOPMENT_SHA256,
        "baseline": baseline,
        "adverse_cost": adverse,
        "controls": {
            "funding_zero": funding_zero,
            "direction_inverted_before_cost": inverted,
            "entry_delay_plus_15_minutes": delayed,
            "oi_shifted_seven_days": oi_placebo,
        },
        "floors": floors,
        "failed_floors": sorted(name for name, passed_floor in floors.items() if not passed_floor),
        "development_passed": passed,
        "qualification_status": "PASS_DEVELOPMENT_REQUIRES_FALSIFICATION" if passed else "NO_PASS_LINEAGE_CLOSED",
        "b33_selection_used": False,
        "lineage_007_selection_2025_used": False,
        "test_confirmation": "SEALED_UNOPENED",
        "credentials_used": False,
        "order_endpoints_used": False,
        "persistent_process_used": False,
        "candidate_parameters_changed_after_result": False,
        "independent_cross_agent_reproduction": "PENDING",
    }
    result["result_payload_sha256"] = _canonical_sha(result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--development-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    panels = load_panels(args.development_root)
    result = evaluate(panels)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(
        json.dumps(
            {
                "development_passed": result["development_passed"],
                "failed_floors": result["failed_floors"],
                "net_pnl": result["baseline"]["metrics"]["net_pnl"],
                "output_sha256": _sha256(args.output),
                "qualification_status": result["qualification_status"],
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
