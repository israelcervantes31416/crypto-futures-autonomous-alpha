"""Bounded DEVELOPMENT search for a causal four-hour intraday candidate."""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .core import CostModel, ExecutionConfig, FillResult
from .metrics import trade_metrics


DAY_MS = 86_400_000
REFERENCE_CAPITAL = 100_000.0
LEG_NOTIONAL = 5_000.0
HOLD_BARS = 48
DEVELOPMENT_START_MS = 1_638_316_800_000
DEVELOPMENT_END_MS = 1_704_067_200_000
SELECTION_START_MS = DEVELOPMENT_END_MS
SELECTION_END_MS = 1_751_328_000_000


@dataclass(frozen=True)
class Candidate:
    family: str
    direction: str
    lookback_bars: int
    legs_per_side: int
    normalization: str
    hold_bars: int = HOLD_BARS
    dispersion_quantile: float = 0.0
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
        return f"XS4H-{self.candidate_hash[:12]}"


def candidate_space() -> list[Candidate]:
    return [
        Candidate(
            family="XS_INTRADAY_RETURN_RANK",
            direction=direction,
            lookback_bars=lookback,
            legs_per_side=legs,
            normalization=normalization,
        )
        for direction in ("MOMENTUM", "REVERSAL")
        for lookback in (12, 48, 144, 288)
        for legs in (1, 2)
        for normalization in ("RAW", "VOLATILITY_SCALED")
    ]


def extreme_candidate_space() -> list[Candidate]:
    return [
        Candidate(
            family="XS_EXTREME_DISPERSION",
            direction=direction,
            lookback_bars=lookback,
            legs_per_side=1,
            normalization="RAW",
            hold_bars=hold,
            dispersion_quantile=quantile,
        )
        for direction in ("MOMENTUM", "REVERSAL")
        for lookback in (48, 144, 288)
        for hold in (24, 48, 96)
        for quantile in (0.80, 0.90, 0.95)
    ]


def _scenario(config: dict[str, Any], name: str) -> ExecutionConfig:
    values = config["execution"][name]
    return ExecutionConfig(
        fee_bps=float(values["taker_fee_bps_per_side"]),
        half_spread_bps=float(values["half_spread_bps"]),
        slippage_bps=float(values["slippage_bps_per_side"]),
        impact_coefficient=1.0,
        participation_cap=0.02,
        latency_bars=int(values["latency_bars"]),
    )


def load_panels(cache_root: Path, split: str) -> tuple[list[str], dict[str, np.ndarray]]:
    paths = sorted((cache_root / split.lower()).glob("*.npz"))
    if not paths:
        raise FileNotFoundError(f"no split cache at {cache_root / split.lower()}")
    symbols = [path.stem for path in paths]
    keys = ("grid_ms", "open", "close", "quote_volume", "mark", "funding_time_ms", "funding_rate")
    panels: list[dict[str, np.ndarray]] = []
    for path in paths:
        with np.load(path, allow_pickle=False) as source:
            panels.append({key: source[key] for key in keys})
    grid = panels[0]["grid_ms"]
    if any(not np.array_equal(panel["grid_ms"], grid) for panel in panels[1:]):
        raise ValueError("symbol grids are not aligned")
    arrays: dict[str, np.ndarray] = {
        "grid_ms": grid,
        "open": np.column_stack([panel["open"] for panel in panels]),
        "close": np.column_stack([panel["close"] for panel in panels]),
        "quote_volume": np.column_stack([panel["quote_volume"] for panel in panels]),
        "mark": np.column_stack([panel["mark"] for panel in panels]),
    }
    funding = np.zeros((grid.size, len(symbols)), dtype=np.float64)
    for column, panel in enumerate(panels):
        indexes = np.searchsorted(grid, panel["funding_time_ms"])
        valid = indexes < grid.size
        positions = np.flatnonzero(valid)
        valid[positions] &= grid[indexes[positions]] == panel["funding_time_ms"][positions]
        np.add.at(funding[:, column], indexes[valid], panel["funding_rate"][valid])
    arrays["funding_rate"] = funding
    return symbols, arrays


def _fill(
    model: CostModel,
    *,
    side: int,
    notional: float,
    price: float,
    known_quote_volume: float | None,
    enforce_capacity: bool,
) -> FillResult | None:
    return model.taker_fill(
        side=side,
        requested_quantity=notional / price,
        reference_price=price,
        known_quote_volume=known_quote_volume,
        enforce_capacity=enforce_capacity,
    )


def simulate_candidate(
    *,
    candidate: Candidate,
    symbols: list[str],
    data: dict[str, np.ndarray],
    execution: ExecutionConfig,
    split_start_ms: int,
    split_end_ms: int,
) -> tuple[list[dict[str, object]], dict[str, int | float]]:
    grid = data["grid_ms"]
    start = int(np.searchsorted(grid, split_start_ms))
    end = int(np.searchsorted(grid, split_end_ms))
    close = data["close"]
    volatility: np.ndarray | None = None
    if candidate.normalization == "VOLATILITY_SCALED":
        log_returns = np.full_like(close, np.nan, dtype=np.float64)
        valid = (close[1:] > 0) & (close[:-1] > 0)
        log_returns[1:][valid] = np.log(close[1:][valid] / close[:-1][valid])
        volatility = np.column_stack(
            [
                pd.Series(log_returns[:, column])
                .rolling(288, min_periods=259)
                .std(ddof=0)
                .to_numpy(dtype=np.float64)
                for column in range(close.shape[1])
            ]
        )
    model = CostModel(execution)
    trades: list[dict[str, object]] = []
    diagnostics = {
        "scheduled_campaigns": 0,
        "executed_legs": 0,
        "partial_entries": 0,
        "rejected_entries": 0,
        "capacity_breaches": 0,
        "max_gross_exposure_fraction": 0.0,
    }
    first_decision = max(start + candidate.lookback_bars, start + 288)
    decision_indexes = np.arange(first_decision, end, dtype=np.int64)
    decision_indexes = decision_indexes[(decision_indexes + 1) % candidate.hold_bars == 0]
    dispersion_history: list[float] = []
    for decision in decision_indexes:
        entry_index = int(decision + execution.latency_bars)
        exit_index = entry_index + candidate.hold_bars
        if exit_index >= end:
            continue
        if candidate.no_overnight and grid[entry_index] // DAY_MS != grid[exit_index] // DAY_MS:
            continue
        past = close[decision - candidate.lookback_bars]
        current = close[decision]
        score = np.full(current.size, np.nan, dtype=np.float64)
        finite = np.isfinite(past) & np.isfinite(current) & (past > 0) & (current > 0)
        score[finite] = np.log(current[finite] / past[finite])
        if candidate.normalization == "VOLATILITY_SCALED":
            assert volatility is not None
            scale = volatility[decision] * np.sqrt(candidate.lookback_bars)
            score = np.divide(
                score,
                scale,
                out=np.full_like(score, np.nan),
                where=np.isfinite(scale) & (scale > 0),
            )
        if candidate.direction == "REVERSAL":
            score = -score
        available = np.flatnonzero(np.isfinite(score))
        if available.size < 2 * candidate.legs_per_side:
            continue
        dispersion = float(np.nanmax(score[available]) - np.nanmin(score[available]))
        if candidate.dispersion_quantile > 0:
            if len(dispersion_history) < 180:
                dispersion_history.append(dispersion)
                continue
            threshold = float(
                np.quantile(
                    np.asarray(dispersion_history[-180:], dtype=np.float64),
                    candidate.dispersion_quantile,
                )
            )
            dispersion_history.append(dispersion)
            if dispersion < threshold:
                continue
        ranked = available[np.argsort(score[available], kind="stable")]
        short_columns = ranked[: candidate.legs_per_side]
        long_columns = ranked[-candidate.legs_per_side :]
        diagnostics["scheduled_campaigns"] += 1
        campaign_legs: list[dict[str, object]] = []
        for side, columns in ((-1, short_columns), (1, long_columns)):
            for column in columns:
                entry_price = float(data["open"][entry_index, column])
                exit_reference = float(data["open"][exit_index, column])
                if (
                    not np.isfinite(entry_price)
                    or entry_price <= 0
                    or not np.isfinite(exit_reference)
                    or exit_reference <= 0
                ):
                    diagnostics["rejected_entries"] += 1
                    continue
                known_entry_volume = float(data["quote_volume"][entry_index - 1, column])
                if not np.isfinite(known_entry_volume) or known_entry_volume <= 0:
                    known_entry_volume = None
                entry = _fill(
                    model,
                    side=side,
                    notional=candidate.leg_notional,
                    price=entry_price,
                    known_quote_volume=known_entry_volume,
                    enforce_capacity=True,
                )
                if entry is None:
                    diagnostics["rejected_entries"] += 1
                    continue
                if entry.executed_notional + 1e-9 < candidate.leg_notional:
                    diagnostics["partial_entries"] += 1
                quantity = entry.signed_quantity
                known_exit_volume = float(data["quote_volume"][exit_index - 1, column])
                if not np.isfinite(known_exit_volume) or known_exit_volume <= 0:
                    known_exit_volume = None
                if (
                    known_exit_volume
                    and abs(quantity) * exit_reference / known_exit_volume
                    > execution.participation_cap
                ):
                    diagnostics["capacity_breaches"] += 1
                exit_fill = model.taker_fill(
                    side=-side,
                    requested_quantity=abs(quantity),
                    reference_price=exit_reference,
                    known_quote_volume=known_exit_volume,
                    enforce_capacity=False,
                )
                assert exit_fill is not None
                funding = 0.0
                for event_index in range(entry_index + 1, exit_index + 1):
                    rate = float(data["funding_rate"][event_index, column])
                    if rate == 0.0:
                        continue
                    mark = float(data["mark"][event_index - 1, column])
                    if np.isfinite(mark) and mark > 0:
                        funding += -quantity * mark * rate
                net = quantity * (exit_fill.price - entry.price) - entry.fee - exit_fill.fee + funding
                exit_time = int(grid[exit_index])
                day = str(np.datetime_as_string(np.datetime64(exit_time, "ms"), unit="D"))
                campaign_legs.append(
                    {
                        "symbol": symbols[column],
                        "side": "LONG" if side > 0 else "SHORT",
                        "entry_time_ms": int(grid[entry_index]),
                        "exit_time_ms": exit_time,
                        "net_pnl": float(net),
                        "funding_pnl": float(funding),
                        "fees": float(entry.fee + exit_fill.fee),
                        "entry_participation": float(entry.participation),
                        "exit_participation": float(exit_fill.participation),
                        "daily_pnl": {day: float(net)},
                    }
                )
        gross = sum(
            candidate.leg_notional
            if float(leg["entry_participation"]) <= execution.participation_cap
            else 0.0
            for leg in campaign_legs
        )
        diagnostics["max_gross_exposure_fraction"] = max(
            float(diagnostics["max_gross_exposure_fraction"]), gross / REFERENCE_CAPITAL
        )
        diagnostics["executed_legs"] += len(campaign_legs)
        trades.extend(campaign_legs)
    return trades, diagnostics


def run_development(
    *, cache_root: Path, config_path: Path, output: Path | None, family: str
) -> dict[str, object]:
    symbols, data = load_panels(cache_root, "DEVELOPMENT")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    execution = _scenario(config, "adverse")
    candidates = candidate_space() if family == "rank" else extreme_candidate_space()
    rows = []
    for candidate in candidates:
        trades, diagnostics = simulate_candidate(
            candidate=candidate,
            symbols=symbols,
            data=data,
            execution=execution,
            split_start_ms=DEVELOPMENT_START_MS,
            split_end_ms=DEVELOPMENT_END_MS,
        )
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
        "family": candidates[0].family,
        "hypothesis": (
            "relative return ranks can persist or mean-revert over the next four hours after costs"
            if family == "rank"
            else "only unusually wide causal cross-sectional dispersion contains enough under/overreaction to clear costs"
        ),
        "counterparty": "slower directional and benchmarked portfolios that rebalance outside the four-hour cadence",
        "mechanism": "cross-sectional under/overreaction with beta-balanced LONG and SHORT legs",
        "universe": symbols,
        "horizon": "2h/4h/8h, same UTC day" if family == "extreme" else "4h, same UTC day",
        "search_budget": len(candidates),
        "trials_executed": len(rows),
        "cost_scenario": "ADVERSE",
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
    parser.add_argument("--family", choices=("rank", "extreme"), default="rank")
    args = parser.parse_args()
    result = run_development(
        cache_root=args.cache_root,
        config_path=args.config,
        output=args.output,
        family=args.family,
    )
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
