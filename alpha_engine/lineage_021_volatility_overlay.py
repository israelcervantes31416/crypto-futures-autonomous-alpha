"""Frozen causal market-volatility risk overlay for Lineage-021."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from alpha_engine.core import CostModel, ExecutionConfig
from alpha_engine.lineage_020_netted_execution import (
    ADVERSE, BASELINE, CACHE_SHA256, CANDIDATE, CAPITAL, CAPACITY_CAPITAL,
    EXECUTION_SLICES, INVERTED, ZERO_COST, Replay, _known_window_bound,
    load_cache, sha256_file,
)
from alpha_engine.multi_horizon import Candidate, _economic_metrics, _score


CONTRACT_SHA256 = "2abc5d7652f351cdd94f858119eef884e08759c5ef8a96ad36c4bf50d0d9ba28"
RISK_WINDOW = 28
RISK_OFF_THRESHOLD = 0.60
RISK_OFF_MULTIPLIER = 0.25


def causal_market_risk_scale(data: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    close = data["close"]
    membership = data["membership"]
    market_return = np.full(close.shape[0], np.nan, dtype=np.float64)
    for day in range(1, close.shape[0]):
        valid = (
            membership[day]
            & np.isfinite(close[day]) & np.isfinite(close[day - 1])
            & (close[day] > 0) & (close[day - 1] > 0)
        )
        if np.any(valid):
            market_return[day] = float(
                np.median(np.log(close[day, valid] / close[day - 1, valid]))
            )
    annualized_volatility = np.full(close.shape[0], np.nan, dtype=np.float64)
    scale = np.ones(close.shape[0], dtype=np.float64)
    for day in range(RISK_WINDOW + 1, close.shape[0]):
        known = market_return[day - RISK_WINDOW:day]
        known = known[np.isfinite(known)]
        if known.size < 25:
            continue
        annualized_volatility[day] = float(
            np.std(known, ddof=1) * np.sqrt(365.25)
        )
        if annualized_volatility[day] > RISK_OFF_THRESHOLD:
            scale[day] = RISK_OFF_MULTIPLIER
    return scale, annualized_volatility


def _risk_replay(
    candidate: Candidate,
    data: dict[str, np.ndarray],
    execution: ExecutionConfig,
    *,
    reference_capital: float,
    funding_enabled: bool = True,
    volume_multiplier: float = 1.0,
    signal_close: np.ndarray | None = None,
    collect_ledger: bool = False,
) -> Replay:
    model = CostModel(execution)
    n_days, n_symbols, slices = data["execution_open"].shape
    if slices != EXECUTION_SLICES:
        raise ValueError("unexpected execution-slice count")
    risk_scale, risk_volatility = causal_market_risk_scale(data)
    volumes = data["execution_quote_volume"] * volume_multiplier
    signal_data = dict(data)
    signal_data["close"] = data["close"] if signal_close is None else signal_close
    if signal_data["close"].shape != data["close"].shape:
        raise ValueError("signal-close shape mismatch")

    current = np.zeros(n_symbols)
    raw_desired = np.zeros(n_symbols)
    expiries: dict[int, list[np.ndarray]] = {}
    daily_symbol = np.zeros((n_days, n_symbols))
    positions = np.zeros((n_days, n_symbols))
    ledger: list[dict[str, object]] = []
    symbols = [str(value) for value in data["symbols"]]
    campaign_days = intended_legs = ex_ante_scaled_legs = 0
    partial_slices = unfilled_rebalances = capacity_breaches = 0
    emergency_exits = 0
    total_requested = total_executed = total_fees = 0.0
    total_spread = total_slippage = total_impact = 0.0
    max_requested_participation = max_realized_participation = 0.0
    first_entry = max(candidate.lookback_days + 20, 21)

    funding_before = data["funding_cash_before_execution_per_unit"]
    funding_during = data["funding_cash_during_execution_per_unit"]
    funding_after = data["funding_cash_after_execution_per_unit"]
    if not funding_enabled:
        funding_before = np.zeros_like(funding_before)
        funding_during = np.zeros_like(funding_during)
        funding_after = np.zeros_like(funding_after)

    for day in range(1, n_days):
        q_before = current.copy()
        for vintage in expiries.pop(day, []):
            raw_desired -= vintage
        if first_entry <= day < n_days - candidate.hold_days:
            decision = day - 1
            score = _score(candidate, signal_data, decision)
            first_open = data["execution_open"][day, :, 0]
            eligible = (
                data["membership"][decision]
                & np.isfinite(score)
                & np.isfinite(first_open) & (first_open > 0)
                & np.isfinite(data["quote_volume"][decision])
                & (data["quote_volume"][decision] > 0)
            )
            available = np.flatnonzero(eligible)
            selections: list[tuple[int, int]] = []
            k = candidate.legs_per_side
            if available.size >= 2 * k:
                ranked = available[np.argsort(score[available], kind="stable")]
                selections.extend((int(column), -1) for column in ranked[:k])
                selections.extend((int(column), 1) for column in ranked[-k:])
            if selections:
                base_leg = (
                    reference_capital * candidate.gross_fraction
                    / candidate.hold_days / len(selections)
                )
                bounds = [
                    _known_window_bound(
                        volumes, decision, column, candidate.liquidity_sizing_fraction
                    )
                    for column, _ in selections
                ]
                target_notional = min([base_leg, *bounds])
                if target_notional > 0:
                    campaign_days += 1
                    intended_legs += len(selections)
                    if target_notional + 1e-9 < base_leg:
                        ex_ante_scaled_legs += len(selections)
                    vintage = np.zeros(n_symbols)
                    for column, side in selections:
                        vintage[column] = side * target_notional / float(first_open[column])
                    raw_desired += vintage
                    expiries.setdefault(day + candidate.hold_days, []).append(vintage)

        desired = raw_desired * risk_scale[day]
        close_today = data["close"][day]
        close_prior = data["close"][day - 1]
        emergency_pnl = np.zeros(n_symbols)
        needs_data = (np.abs(q_before) > 1e-12) | (np.abs(desired) > 1e-12)
        invalid = needs_data & (~np.isfinite(close_today) | ~np.isfinite(close_prior))
        for column in np.flatnonzero(invalid):
            last_day = day - 1
            while last_day >= 0 and (
                not np.isfinite(data["close"][last_day, column])
                or data["close"][last_day, column] <= 0
            ):
                last_day -= 1
            if last_day < 0:
                raise RuntimeError("live symbol has no causal emergency reference")
            last_close = float(data["close"][last_day, column])
            quantity = float(current[column])
            if abs(quantity) > 1e-12:
                reference = last_close * (0.90 if quantity > 0 else 1.10)
                fill = model.taker_fill(
                    side=-1 if quantity > 0 else 1,
                    requested_quantity=abs(quantity), reference_price=reference,
                    known_quote_volume=None, enforce_capacity=False,
                )
                assert fill is not None
                emergency_pnl[column] = quantity * (fill.price - last_close) - fill.fee
                current[column] = 0.0
                total_requested += abs(quantity) * reference
                total_executed += fill.executed_notional
                total_fees += fill.fee
                total_spread += fill.spread_cost
                total_slippage += fill.slippage_cost
                total_impact += fill.impact_cost
                emergency_exits += 1
                if collect_ledger:
                    ledger.append({
                        "day_ms": int(data["day_ms"][day]), "slice": -1,
                        "symbol": symbols[column],
                        "signed_quantity": float(fill.signed_quantity),
                        "reference_price": reference, "fill_price": float(fill.price),
                        "executed_notional": float(fill.executed_notional),
                        "fee": float(fill.fee), "spread_cost": float(fill.spread_cost),
                        "slippage_cost": float(fill.slippage_cost),
                        "impact_cost": float(fill.impact_cost),
                        "requested_participation": None, "realized_participation": 0.0,
                        "position_after": 0.0, "emergency_data_exit": True,
                    })
            raw_desired[column] = 0.0
            for future in expiries.values():
                for vintage in future:
                    vintage[column] = 0.0
            desired[column] = 0.0

        q_for_mark = q_before.copy()
        q_for_mark[invalid] = 0.0
        delta = desired - current
        live = (np.abs(q_for_mark) > 1e-12) | (np.abs(desired) > 1e-12)
        if np.any(live & (~np.isfinite(close_today) | ~np.isfinite(close_prior))):
            raise RuntimeError("missing close while a risk-managed position is live")
        price_pnl = emergency_pnl + np.where(
            live, q_for_mark * (close_today - close_prior), 0.0
        )
        funding_pnl = q_for_mark * funding_before[day]
        fees = np.zeros(n_symbols)
        remaining = delta.copy()
        for slice_index in range(slices):
            bars_left = slices - slice_index
            for column in np.flatnonzero(np.abs(remaining) > 1e-12):
                reference = float(data["execution_open"][day, column, slice_index])
                volume = float(volumes[day, column, slice_index])
                if not np.isfinite(reference) or reference <= 0 or not np.isfinite(volume) or volume <= 0:
                    continue
                request = float(remaining[column] / bars_left)
                requested_notional = abs(request) * reference
                participation = requested_notional / volume
                max_requested_participation = max(max_requested_participation, participation)
                total_requested += requested_notional
                fill = model.taker_fill(
                    side=1 if request > 0 else -1,
                    requested_quantity=abs(request), reference_price=reference,
                    known_quote_volume=volume, enforce_capacity=True,
                )
                if fill is None:
                    continue
                if abs(fill.signed_quantity) + 1e-12 < abs(request):
                    partial_slices += 1
                if fill.participation > execution.participation_cap + 1e-12:
                    capacity_breaches += 1
                max_realized_participation = max(
                    max_realized_participation, float(fill.participation)
                )
                current[column] += fill.signed_quantity
                remaining[column] -= fill.signed_quantity
                price_pnl[column] += fill.signed_quantity * (close_today[column] - fill.price)
                fees[column] += fill.fee
                total_executed += fill.executed_notional
                total_fees += fill.fee
                total_spread += fill.spread_cost
                total_slippage += fill.slippage_cost
                total_impact += fill.impact_cost
                if collect_ledger:
                    ledger.append({
                        "day_ms": int(data["day_ms"][day]), "slice": slice_index,
                        "symbol": symbols[column],
                        "signed_quantity": float(fill.signed_quantity),
                        "reference_price": reference, "fill_price": float(fill.price),
                        "executed_notional": float(fill.executed_notional),
                        "fee": float(fill.fee), "spread_cost": float(fill.spread_cost),
                        "slippage_cost": float(fill.slippage_cost),
                        "impact_cost": float(fill.impact_cost),
                        "requested_participation": participation,
                        "realized_participation": float(fill.participation),
                        "position_after": float(current[column]),
                        "emergency_data_exit": False,
                    })
            funding_pnl += current * funding_during[day, :, slice_index]
        if np.any(np.abs(remaining) > 1e-10):
            unfilled_rebalances += 1
        funding_pnl += current * funding_after[day]
        daily_symbol[day] = price_pnl - fees + funding_pnl
        positions[day] = current

    daily = daily_symbol.sum(axis=1)
    active = np.flatnonzero(np.abs(daily) > 1e-12)
    first = int(active[0]) if active.size else 0
    sample = daily[first:]
    returns = sample / reference_capital
    volatility = float(np.std(returns, ddof=1)) if returns.size > 1 else 0.0
    metrics = _economic_metrics(
        [float(value) for value in sample], daily, data["day_ms"], reference_capital
    )
    metrics["campaigns"] = campaign_days
    metrics["profit_factor"] = (
        float(sample[sample > 0].sum() / -sample[sample < 0].sum())
        if np.any(sample < 0) else None
    )
    annualized_return = (
        float(sample.sum() / reference_capital / (sample.size / 365.25))
        if sample.size else 0.0
    )
    sharpe = float(np.mean(returns) / volatility * np.sqrt(365.25)) if volatility > 0 else 0.0
    symbol_pnl = daily_symbol.sum(axis=0)
    symbol_map = {
        symbol: float(value) for symbol, value in zip(symbols, symbol_pnl)
        if abs(value) > 1e-12
    }
    net = float(sample.sum())
    best_symbol = max(symbol_map.values(), default=0.0)
    years = dict(metrics["pnl_by_year"])
    cumulative_before = np.concatenate(([0.0], np.cumsum(daily[:-1])))
    previous = np.vstack((np.zeros((1, n_symbols)), positions[:-1]))
    minimum_buffer = float("inf")
    maximum_gross = 0.0
    for day in range(1, n_days):
        q0, q1 = previous[day], positions[day]
        qstress = np.where(np.abs(q1) >= np.abs(q0), q1, q0)
        live_stress = np.abs(qstress) > 1e-12
        if not np.any(live_stress):
            continue
        prior = data["close"][day - 1]
        if np.any(live_stress & ~np.isfinite(prior)):
            raise RuntimeError("missing prior stress reference")
        high = np.where(np.isfinite(data["high"][day]), data["high"][day], prior * 1.10)
        low = np.where(np.isfinite(data["low"][day]), data["low"][day], prior * 0.90)
        adverse_move = np.where(qstress > 0, qstress * (low - prior), qstress * (high - prior))
        equity = reference_capital + cumulative_before[day] + float(adverse_move.sum())
        maintenance = 0.05 * float(np.sum(np.abs(qstress[live_stress]) * high[live_stress]))
        if maintenance > 0:
            minimum_buffer = min(minimum_buffer, equity / maintenance)
        maximum_gross = max(
            maximum_gross,
            float(np.sum(np.abs(q1) * np.nan_to_num(data["close"][day]))) / reference_capital,
        )
    quantity_from_ledger = np.zeros(n_symbols)
    if collect_ledger:
        index = {symbol: column for column, symbol in enumerate(symbols)}
        for row in ledger:
            quantity_from_ledger[index[str(row["symbol"])]] += float(row["signed_quantity"])
    else:
        quantity_from_ledger = current.copy()
    finite_risk = np.isfinite(risk_volatility)
    summary = {
        "net_pnl_usd": net, "annualized_return": annualized_return,
        "daily_sharpe": sharpe, "profit_factor": metrics["profit_factor"],
        "maximum_drawdown_fraction": metrics["max_drawdown_fraction"],
        "chronological_half_pnl_usd": metrics["chronological_halves_pnl"],
        "positive_quarters": metrics["positive_quarters"],
        "pnl_by_year_usd": years,
        "positive_years": int(sum(value > 0 for value in years.values())),
        "leave_best_symbol_pnl_usd": net - best_symbol,
        "maximum_single_symbol_share": best_symbol / net if net > 0 else None,
        "campaigns": campaign_days, "intended_legs": intended_legs,
        "ex_ante_scaled_legs": ex_ante_scaled_legs,
        "capacity_breaches": capacity_breaches,
        "data_emergency_exits": emergency_exits,
        "partial_slices": partial_slices,
        "unfilled_rebalances": unfilled_rebalances,
        "maximum_requested_participation": max_requested_participation,
        "maximum_realized_participation": max_realized_participation,
        "requested_notional_usd": total_requested,
        "executed_notional_usd": total_executed,
        "execution_completion_fraction": total_executed / total_requested if total_requested else 0.0,
        "annualized_turnover_fraction": total_executed / reference_capital / max(1.0, n_days / 365.25),
        "fees_usd": total_fees, "spread_cost_usd": total_spread,
        "slippage_cost_usd": total_slippage, "impact_cost_usd": total_impact,
        "minimum_margin_buffer": minimum_buffer if np.isfinite(minimum_buffer) else 0.0,
        "maximum_marked_gross": maximum_gross,
        "risk_off_days": int(np.sum(risk_scale == RISK_OFF_MULTIPLIER)),
        "risk_state_transitions": int(np.sum(risk_scale[1:] != risk_scale[:-1])),
        "median_known_market_volatility": float(np.median(risk_volatility[finite_risk])),
        "final_absolute_notional_usd": float(np.sum(np.abs(current) * np.nan_to_num(data["close"][-1]))),
        "daily_symbol_reconciliation_error_usd": float(daily.sum() - daily_symbol.sum()),
        "ledger_quantity_reconciliation_error": float(np.max(np.abs(quantity_from_ledger - current))),
        "pnl_by_symbol_usd": dict(sorted(symbol_map.items())),
    }
    return Replay(summary, daily, daily_symbol, positions, ledger)


def evaluate(data: dict[str, np.ndarray]) -> tuple[dict[str, object], list[dict[str, object]]]:
    baseline = _risk_replay(CANDIDATE, data, BASELINE, reference_capital=CAPITAL, collect_ledger=True)
    adverse = _risk_replay(CANDIDATE, data, ADVERSE, reference_capital=CAPITAL)
    zero = _risk_replay(CANDIDATE, data, BASELINE, reference_capital=CAPITAL, funding_enabled=False)
    inverted = _risk_replay(INVERTED, data, ZERO_COST, reference_capital=CAPITAL, funding_enabled=False)
    delayed_close = np.full_like(data["close"], np.nan)
    delayed_close[1:] = data["close"][:-1]
    delayed = _risk_replay(
        CANDIDATE, data, ADVERSE, reference_capital=CAPITAL, signal_close=delayed_close
    )
    half = _risk_replay(
        CANDIDATE, data, BASELINE, reference_capital=CAPITAL, volume_multiplier=0.5
    )
    cap_base = _risk_replay(CANDIDATE, data, BASELINE, reference_capital=CAPACITY_CAPITAL)
    cap_adv = _risk_replay(CANDIDATE, data, ADVERSE, reference_capital=CAPACITY_CAPITAL)
    rows = {
        "baseline_100k": baseline.summary, "adverse_100k": adverse.summary,
        "zero_funding_100k": zero.summary, "inverted_zero_cost_100k": inverted.summary,
        "delayed_signal_1d_adverse_100k": delayed.summary,
        "half_execution_volume_100k": half.summary,
        "baseline_1m": cap_base.summary, "adverse_1m": cap_adv.summary,
    }
    base, adv = baseline.summary, adverse.summary
    total = float(base["net_pnl_usd"])
    years = base["pnl_by_year_usd"]
    leave_best_year = total - max(years.values())
    floors = {
        "baseline_and_adverse_positive": total > 0 and adv["net_pnl_usd"] > 0,
        "baseline_annualized_at_least_5pct": base["annualized_return"] >= 0.05,
        "adverse_annualized_at_least_3pct": adv["annualized_return"] >= 0.03,
        "baseline_sharpe_at_least_0_8": base["daily_sharpe"] >= 0.8,
        "baseline_daily_profit_factor_at_least_1_2": base["profit_factor"] is not None and base["profit_factor"] >= 1.2,
        "maximum_drawdown_at_most_10pct": max(base["maximum_drawdown_fraction"], adv["maximum_drawdown_fraction"]) <= 0.10,
        "both_halves_positive": all(value > 0 for value in base["chronological_half_pnl_usd"]),
        "at_least_4_positive_years_and_12_quarters": base["positive_years"] >= 4 and base["positive_quarters"] >= 12,
        "leave_best_year_and_symbol_positive": leave_best_year > 0 and base["leave_best_symbol_pnl_usd"] > 0,
        "maximum_symbol_share_at_most_40pct": base["maximum_single_symbol_share"] is not None and base["maximum_single_symbol_share"] <= 0.40,
        "at_least_1500_campaigns": base["campaigns"] >= 1500,
        "zero_funding_retains_at_least_70pct": total > 0 and zero.summary["net_pnl_usd"] >= 0.70 * total,
        "inverted_signal_loses_before_costs": inverted.summary["net_pnl_usd"] < 0,
        "delayed_adverse_both_halves_positive": all(value > 0 for value in delayed.summary["chronological_half_pnl_usd"]),
        "half_volume_positive_without_breach": half.summary["net_pnl_usd"] > 0 and half.summary["capacity_breaches"] == 0,
        "adverse_margin_buffer_at_least_10": adv["minimum_margin_buffer"] >= 10.0,
        "one_million_baseline_at_least_5pct": cap_base.summary["annualized_return"] >= 0.05,
        "one_million_adverse_at_least_3pct": cap_adv.summary["annualized_return"] >= 0.03,
        "one_million_zero_capacity_breaches": cap_base.summary["capacity_breaches"] == 0 and cap_adv.summary["capacity_breaches"] == 0,
        "ledgers_reconcile_and_finish_flat": (
            abs(base["daily_symbol_reconciliation_error_usd"]) < 0.01
            and abs(base["ledger_quantity_reconciliation_error"]) < 1e-9
            and base["final_absolute_notional_usd"] < 0.01
        ),
    }
    floors = {key: bool(value) for key, value in floors.items()}
    return {
        "schema_version": "1.0",
        "lineage_id": "M03-LINEAGE-021-BINANCE-MOMENTUM-CAUSAL-VOLATILITY-OVERLAY",
        "candidate_id_before_overlay": CANDIDATE.candidate_id,
        "candidate_hash_before_overlay": CANDIDATE.candidate_hash,
        "phase": "DEVELOPMENT_RISK_ARCHITECTURE",
        "contract_sha256": CONTRACT_SHA256, "cache_sha256": CACHE_SHA256,
        "risk_overlay": {
            "window_days": RISK_WINDOW,
            "threshold_annualized_volatility": RISK_OFF_THRESHOLD,
            "risk_off_gross_multiplier": RISK_OFF_MULTIPLIER,
        },
        "scenarios": rows, "floors": floors,
        "verdict": "DEVELOPMENT_PASS" if all(floors.values()) else "DEVELOPMENT_FAIL",
        "binance_2026_selection_acquired": False, "test_confirmation_opened": False,
    }, baseline.ledger


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=Path("data/derived/b24/train_execution_4h.npz"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ledger-output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.ledger_output.exists():
        raise FileExistsError("result or ledger output exists")
    result, ledger = evaluate(load_cache(args.cache))
    result["engine_sha256"] = sha256_file(Path(__file__))
    args.ledger_output.write_text(
        "".join(json.dumps(row, sort_keys=True, allow_nan=False) + "\n" for row in ledger),
        encoding="utf-8", newline="\n",
    )
    result["baseline_ledger"] = {
        "path": str(args.ledger_output), "rows": len(ledger),
        "sha256": sha256_file(args.ledger_output),
    }
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(json.dumps({
        "output": str(args.output), "output_sha256": sha256_file(args.output),
        "ledger_sha256": result["baseline_ledger"]["sha256"],
        "verdict": result["verdict"], "floors": result["floors"],
        "scenarios": result["scenarios"],
    }, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
