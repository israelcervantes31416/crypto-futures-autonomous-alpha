"""Preregistered intraday funding-extreme family for DEVELOPMENT only."""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

from .core import CostModel, ExecutionConfig
from .intraday import (
    DAY_MS,
    DEVELOPMENT_END_MS,
    DEVELOPMENT_START_MS,
    LEG_NOTIONAL,
    REFERENCE_CAPITAL,
    load_panels,
)
from .metrics import trade_metrics


@dataclass(frozen=True)
class FundingCandidate:
    family: str = "FUNDING_EXTREME_CROSS_INTRADAY"
    action: str = "CONTRARIAN"
    threshold: float = 0.001
    hold_bars: int = 48
    accumulation_bars: int = 864
    no_overnight: bool = True
    leg_notional: float = LEG_NOTIONAL

    @property
    def identity(self) -> str:
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))

    @property
    def candidate_hash(self) -> str:
        return hashlib.sha256(self.identity.encode("ascii")).hexdigest()

    @property
    def candidate_id(self) -> str:
        return f"FUND4H-{self.candidate_hash[:12]}"


def candidate_space() -> list[FundingCandidate]:
    return [
        FundingCandidate(action=action, threshold=threshold, hold_bars=hold)
        for action in ("CONTRARIAN", "MOMENTUM")
        for threshold in (0.0005, 0.00075, 0.001, 0.0015)
        for hold in (48, 96)
    ]


def _scenario(config: dict[str, Any]) -> ExecutionConfig:
    values = config["execution"]["adverse"]
    return ExecutionConfig(
        fee_bps=float(values["taker_fee_bps_per_side"]),
        half_spread_bps=float(values["half_spread_bps"]),
        slippage_bps=float(values["slippage_bps_per_side"]),
        impact_coefficient=1.0,
        participation_cap=0.02,
        latency_bars=int(values["latency_bars"]),
    )


def _rolling_sum(values: np.ndarray, window: int) -> np.ndarray:
    result = np.full(values.size, np.nan, dtype=np.float64)
    cumulative = np.concatenate(([0.0], np.cumsum(values, dtype=np.float64)))
    result[window - 1 :] = cumulative[window:] - cumulative[:-window]
    return result


def simulate(
    candidate: FundingCandidate,
    symbols: list[str],
    data: dict[str, np.ndarray],
    execution: ExecutionConfig,
) -> tuple[list[dict[str, object]], dict[str, int | float]]:
    grid = data["grid_ms"]
    start = int(np.searchsorted(grid, DEVELOPMENT_START_MS))
    end = int(np.searchsorted(grid, DEVELOPMENT_END_MS))
    model = CostModel(execution)
    trades: list[dict[str, object]] = []
    diagnostics: dict[str, int | float] = {
        "crossings": 0,
        "executed": 0,
        "partial_entries": 0,
        "capacity_breaches": 0,
        "max_concurrent_gross_fraction_bound": 0.50,
    }
    for column, symbol in enumerate(symbols):
        cumulative = _rolling_sum(data["funding_rate"][:, column], candidate.accumulation_bars)
        extreme = np.isfinite(cumulative) & (np.abs(cumulative) >= candidate.threshold)
        crossings = np.flatnonzero(extreme & ~np.concatenate(([False], extreme[:-1])))
        cursor = start
        for decision_index in crossings:
            decision_index = int(decision_index)
            if decision_index < cursor or decision_index < start or decision_index >= end:
                continue
            diagnostics["crossings"] += 1
            entry_index = decision_index + execution.latency_bars
            exit_index = entry_index + candidate.hold_bars
            if exit_index >= end:
                continue
            if candidate.no_overnight and grid[entry_index] // DAY_MS != grid[exit_index] // DAY_MS:
                continue
            signal_sign = 1 if cumulative[decision_index] > 0 else -1
            side = -signal_sign if candidate.action == "CONTRARIAN" else signal_sign
            entry_reference = float(data["open"][entry_index, column])
            exit_reference = float(data["open"][exit_index, column])
            if (
                not np.isfinite(entry_reference)
                or entry_reference <= 0
                or not np.isfinite(exit_reference)
                or exit_reference <= 0
            ):
                continue
            entry_volume = float(data["quote_volume"][entry_index - 1, column])
            if not np.isfinite(entry_volume) or entry_volume <= 0:
                entry_volume = None
            entry = model.taker_fill(
                side=side,
                requested_quantity=candidate.leg_notional / entry_reference,
                reference_price=entry_reference,
                known_quote_volume=entry_volume,
                enforce_capacity=True,
            )
            if entry is None:
                continue
            if entry.executed_notional + 1e-9 < candidate.leg_notional:
                diagnostics["partial_entries"] += 1
            quantity = entry.signed_quantity
            exit_volume = float(data["quote_volume"][exit_index - 1, column])
            if not np.isfinite(exit_volume) or exit_volume <= 0:
                exit_volume = None
            if (
                exit_volume
                and abs(quantity) * exit_reference / exit_volume > execution.participation_cap
            ):
                diagnostics["capacity_breaches"] += 1
            exit_fill = model.taker_fill(
                side=-side,
                requested_quantity=abs(quantity),
                reference_price=exit_reference,
                known_quote_volume=exit_volume,
                enforce_capacity=False,
            )
            assert exit_fill is not None
            funding = 0.0
            for event_index in range(entry_index + 1, exit_index + 1):
                rate = float(data["funding_rate"][event_index, column])
                mark = float(data["mark"][event_index - 1, column])
                if rate and np.isfinite(mark) and mark > 0:
                    funding += -quantity * mark * rate
            net = quantity * (exit_fill.price - entry.price) - entry.fee - exit_fill.fee + funding
            exit_time = int(grid[exit_index])
            day = str(np.datetime_as_string(np.datetime64(exit_time, "ms"), unit="D"))
            trades.append(
                {
                    "symbol": symbol,
                    "side": "LONG" if side > 0 else "SHORT",
                    "entry_time_ms": int(grid[entry_index]),
                    "exit_time_ms": exit_time,
                    "net_pnl": float(net),
                    "funding_pnl": float(funding),
                    "fees": float(entry.fee + exit_fill.fee),
                    "daily_pnl": {day: float(net)},
                }
            )
            diagnostics["executed"] += 1
            cursor = exit_index
    return trades, diagnostics


def run(cache_root: Path, config_path: Path, output: Path | None) -> dict[str, object]:
    symbols, data = load_panels(cache_root, "DEVELOPMENT")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    execution = _scenario(config)
    rows = []
    for candidate in candidate_space():
        trades, diagnostics = simulate(candidate, symbols, data, execution)
        rows.append(
            {
                "candidate_id": candidate.candidate_id,
                "candidate_hash": candidate.candidate_hash,
                "parameters": asdict(candidate),
                "metrics": trade_metrics(
                    trades,
                    capital=REFERENCE_CAPITAL,
                    split_midpoint_ms=(DEVELOPMENT_START_MS + DEVELOPMENT_END_MS) // 2,
                ),
                "execution": diagnostics,
            }
        )
    rows.sort(key=lambda row: float(row["metrics"]["net_pnl"]), reverse=True)
    result = {
        "schema_version": "1.0",
        "phase": "DEVELOPMENT",
        "family": "FUNDING_EXTREME_CROSS_INTRADAY",
        "hypothesis": "a fresh crossing of extreme three-day funding predicts four-to-eight-hour correction or continuation",
        "counterparty": "crowded perpetual holders around persistent funding regimes",
        "mechanism": "one symmetric LONG/SHORT entry per extreme episode; FLAT otherwise",
        "universe": symbols,
        "cost_scenario": "ADVERSE",
        "search_budget": len(rows),
        "trials_executed": len(rows),
        "confirmation_opened": False,
        "candidates": rows,
    }
    encoded = json.dumps(result, indent=2, sort_keys=True, allow_nan=False)
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(encoded + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache-root", type=Path, default=Path("data/derived/b33"))
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args.cache_root, args.config, args.output)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
