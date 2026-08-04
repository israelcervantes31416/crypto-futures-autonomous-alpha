"""Causal diversified trend DEVELOPMENT replay for M03 Lineage-008."""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from .metrics import expected_shortfall_975, max_drawdown


DAY_MS = 86_400_000
DEVELOPMENT_START_MS = int(np.datetime64("2021-01-01", "ms").astype(np.int64))
SCORE_START_MS = int(np.datetime64("2022-01-01", "ms").astype(np.int64))
END_MS_EXCLUSIVE = int(np.datetime64("2025-01-01", "ms").astype(np.int64))
REFERENCE_CAPITAL = 100_000.0
SYMBOLS = (
    "ADAUSDT",
    "BCHUSDT",
    "BNBUSDT",
    "BTCUSDT",
    "DOGEUSDT",
    "ETHUSDT",
    "LINKUSDT",
    "LTCUSDT",
    "SOLUSDT",
    "XRPUSDT",
)
HORIZONS = (20, 60, 120)
VOLATILITY_DAYS = 28
TURNOVER_DAYS = 28
MINIMUM_MEDIAN_TURNOVER = 5_000_000.0
BASE_WEIGHT = 0.10
MAX_SYMBOL_WEIGHT = 0.15
TARGET_DAILY_VOLATILITY = 0.02
BASELINE_COST_BPS = 15.0
ADVERSE_COST_BPS = 30.0
KLINE_MANIFEST_SHA256 = "7cc536b76ad324133ba3d018d3678ad5b7296e17ef5847ac0018b49fbc65bb48"
FUNDING_MANIFEST_SHA256 = "5164b7b02a07c1e57a1ce81e7ce876e77460d6863c95a1c1b9482b89922435bb"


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


def _period(timestamp_ms: int, kind: str) -> str:
    value = datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc)
    if kind == "year":
        return str(value.year)
    if kind == "month":
        return value.strftime("%Y-%m")
    if kind == "quarter":
        return f"{value.year}-Q{(value.month - 1) // 3 + 1}"
    raise ValueError(kind)


@dataclass(frozen=True)
class SymbolData:
    timestamp_ms: np.ndarray
    open: np.ndarray
    close: np.ndarray
    turnover: np.ndarray
    funding_timestamp_ms: np.ndarray
    funding_rate: np.ndarray


def _artifact_map(manifest: dict[str, Any], *, category: str | None = None) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for artifact in manifest["artifacts"]:
        if category is not None and artifact.get("category") != category:
            continue
        symbol = str(artifact["symbol"])
        if symbol in rows:
            raise ValueError(f"duplicate manifest artifact for {symbol}")
        rows[symbol] = artifact
    if set(rows) != set(SYMBOLS):
        raise ValueError("manifest symbols do not match Lineage-008 allowlist")
    return rows


def load_development(kline_root: Path, funding_root: Path) -> dict[str, SymbolData]:
    """Load allowlisted arrays and make the 2025 exclusion explicit."""

    kline_manifest_path = kline_root / "manifest.json"
    funding_manifest_path = funding_root / "manifest.json"
    if _sha256(kline_manifest_path) != KLINE_MANIFEST_SHA256:
        raise ValueError("unexpected kline manifest hash")
    if _sha256(funding_manifest_path) != FUNDING_MANIFEST_SHA256:
        raise ValueError("unexpected funding manifest hash")
    kline_manifest = json.loads(kline_manifest_path.read_text(encoding="utf-8"))
    funding_manifest = json.loads(funding_manifest_path.read_text(encoding="utf-8"))
    if kline_manifest.get("sealed_holdout_acquired") is not False:
        raise ValueError("kline source is not DEVELOPMENT")
    if funding_manifest.get("sealed_holdout_acquired") is not False:
        raise ValueError("funding source is not DEVELOPMENT")
    kline_artifacts = _artifact_map(kline_manifest, category="linear")
    funding_artifacts = _artifact_map(funding_manifest)
    loaded: dict[str, SymbolData] = {}
    for symbol in SYMBOLS:
        kline_row = kline_artifacts[symbol]
        funding_row = funding_artifacts[symbol]
        kline_path = kline_root / str(kline_row["relative_path"])
        funding_path = funding_root / str(funding_row["relative_path"])
        if _sha256(kline_path) != str(kline_row["sha256"]):
            raise ValueError(f"kline hash mismatch for {symbol}")
        if _sha256(funding_path) != str(funding_row["sha256"]):
            raise ValueError(f"funding hash mismatch for {symbol}")
        with np.load(kline_path, allow_pickle=False) as raw:
            if str(raw["symbol"].item()) != symbol or str(raw["category"].item()) != "linear":
                raise ValueError(f"unexpected kline identity for {symbol}")
            all_time = np.asarray(raw["open_time_ms"], dtype=np.int64)
            keep = (all_time >= DEVELOPMENT_START_MS) & (all_time <= END_MS_EXCLUSIVE)
            timestamp = all_time[keep]
            open_price = np.asarray(raw["open"], dtype=np.float64)[keep]
            close_price = np.asarray(raw["close"], dtype=np.float64)[keep]
            turnover = np.asarray(raw["turnover"], dtype=np.float64)[keep]
        with np.load(funding_path, allow_pickle=False) as raw:
            if str(raw["symbol"].item()) != symbol:
                raise ValueError(f"unexpected funding identity for {symbol}")
            all_funding_time = np.asarray(raw["timestamp_ms"], dtype=np.int64)
            funding_keep = (all_funding_time >= DEVELOPMENT_START_MS) & (
                all_funding_time <= END_MS_EXCLUSIVE
            )
            funding_time = all_funding_time[funding_keep]
            funding_rate = np.asarray(raw["funding_rate"], dtype=np.float64)[funding_keep]
        if timestamp.size == 0 or timestamp[-1] != END_MS_EXCLUSIVE:
            raise ValueError(f"missing non-scored price boundary for {symbol}")
        if np.any(np.diff(timestamp) != DAY_MS):
            raise ValueError(f"non-daily kline coverage for {symbol}")
        if np.any(np.diff(funding_time) <= 0):
            raise ValueError(f"unordered funding for {symbol}")
        if not np.all(np.isfinite(open_price)) or np.min(open_price) <= 0:
            raise ValueError(f"invalid open prices for {symbol}")
        if not np.all(np.isfinite(close_price)) or np.min(close_price) <= 0:
            raise ValueError(f"invalid close prices for {symbol}")
        if not np.all(np.isfinite(turnover)) or np.min(turnover) < 0:
            raise ValueError(f"invalid turnover for {symbol}")
        if not np.all(np.isfinite(funding_rate)):
            raise ValueError(f"invalid funding for {symbol}")
        loaded[symbol] = SymbolData(
            timestamp_ms=timestamp,
            open=open_price,
            close=close_price,
            turnover=turnover,
            funding_timestamp_ms=funding_time,
            funding_rate=funding_rate,
        )
    return loaded


def _target_weights(
    data: dict[str, SymbolData], timestamp_ms: int, *, signal_delay_days: int, signal_multiplier: float
) -> tuple[dict[str, float], dict[str, float]]:
    targets: dict[str, float] = {}
    liquidity: dict[str, float] = {}
    for symbol in SYMBOLS:
        row = data[symbol]
        matches = np.flatnonzero(row.timestamp_ms == timestamp_ms)
        if matches.size != 1:
            targets[symbol] = 0.0
            continue
        fill_index = int(matches[0])
        information_index = fill_index - 1 - signal_delay_days
        if information_index - max(HORIZONS) < 0 or information_index - VOLATILITY_DAYS < 0:
            targets[symbol] = 0.0
            continue
        expected = np.arange(
            row.timestamp_ms[information_index - max(HORIZONS)],
            row.timestamp_ms[information_index] + DAY_MS,
            DAY_MS,
            dtype=np.int64,
        )
        observed = row.timestamp_ms[information_index - max(HORIZONS) : information_index + 1]
        if not np.array_equal(expected, observed):
            targets[symbol] = 0.0
            continue
        signs = [
            float(np.sign(row.close[information_index] / row.close[information_index - horizon] - 1.0))
            for horizon in HORIZONS
        ]
        score = float(np.mean(signs)) * signal_multiplier
        log_returns = np.diff(
            np.log(row.close[information_index - VOLATILITY_DAYS : information_index + 1])
        )
        daily_volatility = float(np.std(log_returns, ddof=1))
        median_turnover = float(
            np.median(row.turnover[information_index - TURNOVER_DAYS + 1 : information_index + 1])
        )
        liquidity[symbol] = median_turnover
        if (
            score == 0.0
            or not np.isfinite(daily_volatility)
            or daily_volatility <= 0.0
            or median_turnover < MINIMUM_MEDIAN_TURNOVER
        ):
            targets[symbol] = 0.0
            continue
        volatility_scalar = float(
            np.clip(TARGET_DAILY_VOLATILITY / daily_volatility, 0.5, 1.5)
        )
        targets[symbol] = float(
            np.clip(BASE_WEIGHT * score * volatility_scalar, -MAX_SYMBOL_WEIGHT, MAX_SYMBOL_WEIGHT)
        )
    gross = sum(abs(value) for value in targets.values())
    if gross > 1.0:
        targets = {symbol: value / gross for symbol, value in targets.items()}
    return targets, liquidity


def replay(
    data: dict[str, SymbolData],
    *,
    cost_bps: float,
    include_funding: bool = True,
    signal_delay_days: int = 0,
    signal_multiplier: float = 1.0,
) -> dict[str, Any]:
    calendar = np.arange(SCORE_START_MS, END_MS_EXCLUSIVE, DAY_MS, dtype=np.int64)
    weights = {symbol: 0.0 for symbol in SYMBOLS}
    daily_rows: list[dict[str, Any]] = []
    entries = {symbol: 0 for symbol in SYMBOLS}
    changes = {symbol: 0 for symbol in SYMBOLS}
    participation: list[float] = []
    last_liquidity = {symbol: 0.0 for symbol in SYMBOLS}
    for timestamp_ms in calendar:
        date = datetime.fromtimestamp(int(timestamp_ms) / 1000, tz=timezone.utc)
        transition_cost = 0.0
        transition_cost_by_symbol = {symbol: 0.0 for symbol in SYMBOLS}
        if date.weekday() == 0:
            targets, liquidity = _target_weights(
                data,
                int(timestamp_ms),
                signal_delay_days=signal_delay_days,
                signal_multiplier=signal_multiplier,
            )
            for symbol in SYMBOLS:
                old = weights[symbol]
                new = targets[symbol]
                delta = new - old
                if abs(delta) > 1e-15:
                    changes[symbol] += 1
                    if new != 0.0 and (old == 0.0 or np.sign(new) != np.sign(old)):
                        entries[symbol] += 1
                    symbol_cost = REFERENCE_CAPITAL * abs(delta) * cost_bps / 10_000.0
                    transition_cost += symbol_cost
                    transition_cost_by_symbol[symbol] += symbol_cost
                    known_turnover = liquidity.get(symbol, last_liquidity[symbol])
                    if known_turnover <= 0.0:
                        raise ValueError(f"missing causal liquidity for {symbol} trade")
                    participation.append(REFERENCE_CAPITAL * abs(delta) / known_turnover)
                if symbol in liquidity:
                    last_liquidity[symbol] = liquidity[symbol]
            weights = targets
        price_pnl = 0.0
        funding_pnl = 0.0
        long_price_pnl = 0.0
        short_price_pnl = 0.0
        pnl_by_symbol: dict[str, float] = {}
        gross = sum(abs(value) for value in weights.values())
        net_exposure = sum(weights.values())
        for symbol in SYMBOLS:
            weight = weights[symbol]
            row = data[symbol]
            matches = np.flatnonzero(row.timestamp_ms == timestamp_ms)
            if weight == 0.0:
                pnl_by_symbol[symbol] = 0.0
                continue
            if matches.size != 1:
                raise ValueError(f"active symbol lacks current kline: {symbol}")
            index = int(matches[0])
            if index + 1 >= row.timestamp_ms.size or row.timestamp_ms[index + 1] != timestamp_ms + DAY_MS:
                raise ValueError(f"active symbol lacks next open: {symbol}")
            symbol_price = (
                REFERENCE_CAPITAL
                * weight
                * (row.open[index + 1] / row.open[index] - 1.0)
            )
            event_mask = (row.funding_timestamp_ms > timestamp_ms) & (
                row.funding_timestamp_ms <= timestamp_ms + DAY_MS
            )
            if not np.any(event_mask):
                raise ValueError(f"active interval lacks funding observations: {symbol}")
            symbol_funding = 0.0
            if include_funding:
                symbol_funding = float(
                    -REFERENCE_CAPITAL * weight * np.sum(row.funding_rate[event_mask])
                )
            price_pnl += symbol_price
            funding_pnl += symbol_funding
            if weight > 0:
                long_price_pnl += symbol_price
            else:
                short_price_pnl += symbol_price
            pnl_by_symbol[symbol] = symbol_price + symbol_funding
        # Costs are allocated by absolute changed notional only in aggregate; this
        # keeps the daily ledger exact while per-symbol attribution is computed in
        # a second deterministic pass below.
        net_pnl = price_pnl + funding_pnl - transition_cost
        daily_rows.append(
            {
                "timestamp_ms": int(timestamp_ms),
                "price_pnl": price_pnl,
                "funding_pnl": funding_pnl,
                "transition_cost": transition_cost,
                "net_pnl": net_pnl,
                "long_price_pnl": long_price_pnl,
                "short_price_pnl": short_price_pnl,
                "gross_exposure": gross,
                "net_exposure": net_exposure,
                "pnl_by_symbol_before_cost": pnl_by_symbol,
                "transition_cost_by_symbol": transition_cost_by_symbol,
            }
        )
    final_cost_by_symbol = {
        symbol: abs(value) * REFERENCE_CAPITAL * cost_bps / 10_000.0
        for symbol, value in weights.items()
    }
    final_cost = sum(final_cost_by_symbol.values())
    if daily_rows:
        daily_rows[-1]["transition_cost"] += final_cost
        daily_rows[-1]["net_pnl"] -= final_cost
        for symbol, value in final_cost_by_symbol.items():
            daily_rows[-1]["transition_cost_by_symbol"][symbol] += value
    return {
        "daily": daily_rows,
        "entries_by_symbol": entries,
        "changes_by_symbol": changes,
        "changed_symbol_rebalances": int(sum(changes.values())),
        "trade_participation": participation,
        "final_flatten_cost": final_cost,
    }


def summarize(run: dict[str, Any]) -> dict[str, Any]:
    daily = run["daily"]
    pnl = np.asarray([row["net_pnl"] for row in daily], dtype=np.float64)
    price = np.asarray([row["price_pnl"] for row in daily], dtype=np.float64)
    funding = np.asarray([row["funding_pnl"] for row in daily], dtype=np.float64)
    costs = np.asarray([row["transition_cost"] for row in daily], dtype=np.float64)
    positive = pnl[pnl > 0]
    negative = pnl[pnl < 0]
    grouped: dict[str, dict[str, float]] = {kind: {} for kind in ("year", "quarter", "month")}
    pnl_by_symbol = {symbol: 0.0 for symbol in SYMBOLS}
    for row in daily:
        timestamp_ms = int(row["timestamp_ms"])
        for kind in grouped:
            key = _period(timestamp_ms, kind)
            grouped[kind][key] = grouped[kind].get(key, 0.0) + float(row["net_pnl"])
        for symbol, value in row["pnl_by_symbol_before_cost"].items():
            pnl_by_symbol[symbol] += float(value) - float(row["transition_cost_by_symbol"][symbol])
    total_cost = float(np.sum(costs))
    midpoint = len(pnl) // 2
    total = float(np.sum(pnl))
    best_symbol = max(pnl_by_symbol.values(), default=0.0)
    best_year = max(grouped["year"].values(), default=0.0)
    positive_symbol_total = sum(max(value, 0.0) for value in pnl_by_symbol.values())
    maximum_symbol_share = (
        max((max(value, 0.0) for value in pnl_by_symbol.values()), default=0.0)
        / positive_symbol_total
        if positive_symbol_total > 0
        else None
    )
    participation = np.asarray(run["trade_participation"], dtype=np.float64)
    volatility = float(np.std(pnl / REFERENCE_CAPITAL, ddof=1))
    metrics = {
        "net_pnl": total,
        "net_return_fraction": total / REFERENCE_CAPITAL,
        "annualized_return_fraction": total / REFERENCE_CAPITAL / 3.0,
        "daily_sharpe_zero_rate": (
            float(np.mean(pnl / REFERENCE_CAPITAL) / volatility * np.sqrt(365.0))
            if volatility > 0
            else None
        ),
        "daily_profit_factor": (
            float(np.sum(positive) / -np.sum(negative)) if negative.size else None
        ),
        "max_drawdown": max_drawdown(pnl),
        "max_drawdown_fraction": max_drawdown(pnl) / REFERENCE_CAPITAL,
        "expected_shortfall_975_daily_fraction": expected_shortfall_975(pnl, REFERENCE_CAPITAL),
        "chronological_halves_pnl": [float(np.sum(pnl[:midpoint])), float(np.sum(pnl[midpoint:]))],
        "positive_years": int(sum(value > 0 for value in grouped["year"].values())),
        "positive_quarters": int(sum(value > 0 for value in grouped["quarter"].values())),
        "positive_months": int(sum(value > 0 for value in grouped["month"].values())),
        "pnl_by_year": dict(sorted(grouped["year"].items())),
        "pnl_by_quarter": dict(sorted(grouped["quarter"].items())),
        "pnl_by_symbol": dict(sorted(pnl_by_symbol.items())),
        "leave_best_symbol_pnl": total - best_symbol,
        "leave_best_year_pnl": total - best_year,
        "maximum_positive_symbol_share": maximum_symbol_share,
        "price_pnl": float(np.sum(price)),
        "funding_pnl": float(np.sum(funding)),
        "transition_cost_pnl": total_cost,
        "long_price_pnl": float(sum(row["long_price_pnl"] for row in daily)),
        "short_price_pnl": float(sum(row["short_price_pnl"] for row in daily)),
        "average_gross_exposure": float(np.mean([row["gross_exposure"] for row in daily])),
        "average_net_exposure": float(np.mean([row["net_exposure"] for row in daily])),
        "maximum_gross_exposure": float(max(row["gross_exposure"] for row in daily)),
        "changed_symbol_rebalances": run["changed_symbol_rebalances"],
        "entries_by_symbol": run["entries_by_symbol"],
        "p95_trade_participation": float(np.quantile(participation, 0.95)) if participation.size else None,
        "worst_trade_participation": float(np.max(participation)) if participation.size else None,
    }
    return metrics


def evaluate(data: dict[str, SymbolData]) -> dict[str, Any]:
    baseline = summarize(replay(data, cost_bps=BASELINE_COST_BPS))
    adverse = summarize(replay(data, cost_bps=ADVERSE_COST_BPS))
    funding_zero = summarize(
        replay(data, cost_bps=BASELINE_COST_BPS, include_funding=False)
    )
    delayed = summarize(
        replay(data, cost_bps=BASELINE_COST_BPS, signal_delay_days=1)
    )
    inverted_before_cost = summarize(
        replay(data, cost_bps=0.0, signal_multiplier=-1.0)
    )
    floors = {
        "baseline_net_positive": baseline["net_pnl"] > 0,
        "adverse_net_positive": adverse["net_pnl"] > 0,
        "both_chronological_halves_positive": min(baseline["chronological_halves_pnl"]) > 0,
        "at_least_two_of_three_years_positive": baseline["positive_years"] >= 2,
        "at_least_seven_of_twelve_quarters_positive": baseline["positive_quarters"] >= 7,
        "daily_sharpe_at_least_0_75": baseline["daily_sharpe_zero_rate"] is not None
        and baseline["daily_sharpe_zero_rate"] >= 0.75,
        "daily_profit_factor_at_least_1_10": baseline["daily_profit_factor"] is not None
        and baseline["daily_profit_factor"] >= 1.10,
        "maximum_drawdown_at_most_10pct": baseline["max_drawdown_fraction"] <= 0.10,
        "leave_best_symbol_positive": baseline["leave_best_symbol_pnl"] > 0,
        "leave_best_year_positive": baseline["leave_best_year_pnl"] > 0,
        "maximum_positive_symbol_share_at_most_40pct": baseline["maximum_positive_symbol_share"] is not None
        and baseline["maximum_positive_symbol_share"] <= 0.40,
        "at_least_100_changed_symbol_rebalances": baseline["changed_symbol_rebalances"] >= 100,
        "at_least_four_entries_per_symbol": min(baseline["entries_by_symbol"].values()) >= 4,
        "funding_zero_positive": funding_zero["net_pnl"] > 0,
        "funding_zero_retains_at_least_80pct": baseline["net_pnl"] > 0
        and funding_zero["net_pnl"] >= 0.80 * baseline["net_pnl"],
        "one_day_delay_positive_both_halves": min(delayed["chronological_halves_pnl"]) > 0,
        "inverted_signal_loses_before_cost": inverted_before_cost["net_pnl"] < 0,
        "p95_trade_participation_at_most_1pct": baseline["p95_trade_participation"] is not None
        and baseline["p95_trade_participation"] <= 0.01,
        "worst_trade_participation_at_most_5pct": baseline["worst_trade_participation"] is not None
        and baseline["worst_trade_participation"] <= 0.05,
    }
    passed = all(floors.values())
    result: dict[str, Any] = {
        "schema_version": "1.0",
        "lineage_id": "M03-LINEAGE-008-DIVERSIFIED-CAUSAL-TREND",
        "phase": "DEVELOPMENT",
        "symbols": list(SYMBOLS),
        "score_period_ms": [SCORE_START_MS, END_MS_EXCLUSIVE],
        "candidate": {
            "rebalance": "WEEKLY_MONDAY_UTC_OPEN",
            "horizons_days": list(HORIZONS),
            "volatility_days": VOLATILITY_DAYS,
            "turnover_days": TURNOVER_DAYS,
            "minimum_median_turnover_usd": MINIMUM_MEDIAN_TURNOVER,
            "base_weight": BASE_WEIGHT,
            "maximum_symbol_weight": MAX_SYMBOL_WEIGHT,
            "maximum_gross": 1.0,
            "target_daily_volatility": TARGET_DAILY_VOLATILITY,
            "baseline_cost_bps": BASELINE_COST_BPS,
            "adverse_cost_bps": ADVERSE_COST_BPS,
        },
        "source_manifests": {
            "klines_sha256": KLINE_MANIFEST_SHA256,
            "funding_sha256": FUNDING_MANIFEST_SHA256,
        },
        "baseline": baseline,
        "adverse_cost": adverse,
        "controls": {
            "funding_zero": funding_zero,
            "signal_delay_one_day": delayed,
            "signal_inverted_before_cost": inverted_before_cost,
        },
        "floors": floors,
        "failed_floors": sorted(name for name, value in floors.items() if not value),
        "development_passed": passed,
        "qualification_status": "PASS_DEVELOPMENT_REQUIRES_FALSIFICATION" if passed else "NO_PASS_LINEAGE_CLOSED",
        "candidate_parameters_changed_after_result": False,
        "lineage_007_selection_2025_used": False,
        "b24_b10_validation_used": False,
        "test_confirmation": "SEALED_UNOPENED",
        "credentials_used": False,
        "order_endpoints_used": False,
        "persistent_process_used": False,
        "independent_cross_agent_reproduction": "PENDING",
    }
    result["result_payload_sha256"] = _canonical_sha(result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kline-root", type=Path, required=True)
    parser.add_argument("--funding-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    data = load_development(args.kline_root, args.funding_root)
    result = evaluate(data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps({
        "development_passed": result["development_passed"],
        "failed_floors": result["failed_floors"],
        "net_pnl": result["baseline"]["net_pnl"],
        "output_sha256": _sha256(args.output),
        "qualification_status": result["qualification_status"],
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
