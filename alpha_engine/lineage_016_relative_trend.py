"""Frozen DEVELOPMENT replay for BTC/ETH relative trend Lineage-016."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


DAY_MS = 86_400_000
CAPITAL = 100_000.0
CACHE_SHA256 = "f4df986f0cbe971fe957f884f96631af7330c5b266361fb995d1f6357e127e22"
CONTRACT_SHA256 = "2b397823b85d737d775381f5dcecdf209a7a0dd33759e7190d1db1ebd4a6e3ac"
START_MS = int(np.datetime64("2021-01-04", "ms").astype(np.int64))
END_MS = int(np.datetime64("2024-12-31", "ms").astype(np.int64))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_cache(path: Path) -> dict[str, np.ndarray]:
    if sha256_file(path) != CACHE_SHA256:
        raise ValueError("B24 TRAIN cache checksum mismatch")
    with np.load(path, allow_pickle=False) as source:
        raw = {key: source[key] for key in source.files}
    required = {
        "day_ms", "symbols", "close", "execution_open", "high", "low",
        "quote_volume", "funding_cash_after_entry_per_unit",
        "funding_cash_before_exit_per_unit",
    }
    if not required.issubset(raw):
        raise ValueError("unexpected B24 TRAIN cache schema")
    symbols = [str(value) for value in raw["symbols"]]
    if not all(symbol in symbols for symbol in ("BTCUSDT", "ETHUSDT")):
        raise ValueError("BTC/ETH pair missing")
    columns = np.asarray([symbols.index("BTCUSDT"), symbols.index("ETHUSDT")])
    data: dict[str, np.ndarray] = {
        "day_ms": raw["day_ms"].astype(np.int64),
        "symbols": np.asarray(["BTCUSDT", "ETHUSDT"]),
    }
    for key in required - {"day_ms", "symbols"}:
        data[key] = np.asarray(raw[key][:, columns], dtype=np.float64)
    days = data["day_ms"]
    if days[0] != int(np.datetime64("2020-01-01", "ms").astype(np.int64)):
        raise ValueError("unexpected warmup boundary")
    if days[-1] != END_MS or np.any(np.diff(days) != DAY_MS):
        raise ValueError("unexpected DEVELOPMENT boundary")
    for key in required - {"day_ms", "symbols"}:
        if not np.all(np.isfinite(data[key])):
            raise ValueError(f"missing BTC/ETH observation: {key}")
    return data


def _monday(day_ms: int) -> bool:
    return ((day_ms // DAY_MS) + 3) % 7 == 0


def relative_state(
    close: np.ndarray, index: int, *, signal_delay_days: int = 0, invert: bool = False,
) -> int:
    """Return +1 long ETH/short BTC, -1 opposite, or zero."""
    signal_index = index - 1 - signal_delay_days
    if signal_index < 199:
        return 0
    history = close[signal_index - 199:signal_index + 1]
    if history.shape != (200, 2) or not np.all(np.isfinite(history)) or np.any(history <= 0):
        raise ValueError("invalid causal ratio history")
    ratio = history[:, 1] / history[:, 0]
    fast = float(np.mean(ratio[-50:]))
    slow = float(np.mean(ratio))
    current = float(ratio[-1])
    state = 1 if current > slow and fast > slow else -1 if current < slow and fast < slow else 0
    return -state if invert else state


def replay(
    data: dict[str, np.ndarray], *, cost_bps: float, signal_delay_days: int = 0,
    invert: bool = False, zero_funding: bool = False,
) -> dict[str, object]:
    days = data["day_ms"]
    start = int(np.searchsorted(days, START_MS))
    end = int(np.searchsorted(days, END_MS))
    if int(days[start]) != START_MS or int(days[end]) != END_MS:
        raise ValueError("scoring boundary missing")
    quantity = np.zeros(2)
    state = 0
    target_weights = np.zeros(2)
    cumulative = 0.0
    components = {"price": np.zeros(2), "funding": np.zeros(2), "cost": np.zeros(2)}
    daily_rows: list[dict[str, object]] = []
    maximum_participation = 0.0
    capacity_breaches = 0
    minimum_margin_buffer = float("inf")
    maximum_target_gross = 0.0
    maximum_target_absolute_net = 0.0
    maximum_marked_gross = 0.0
    maximum_marked_absolute_net = 0.0
    transitions = 0

    for index in range(start, end + 1):
        day = int(days[index])
        open_now = data["execution_open"][index]
        old_quantity = quantity.copy()
        old_state = state
        if index == end:
            state = 0
        elif _monday(day):
            state = relative_state(
                data["close"], index,
                signal_delay_days=signal_delay_days, invert=invert,
            )
        if state != old_state:
            target_weights = (
                np.asarray([-0.5, 0.5]) if state == 1 else
                np.asarray([0.5, -0.5]) if state == -1 else np.zeros(2)
            )
            quantity = target_weights * CAPITAL / open_now
            transitions += 1
        delta = quantity - old_quantity
        delta_notional = np.abs(delta) * open_now
        cost_by_symbol = delta_notional * cost_bps / 10_000.0

        if np.any(delta != 0):
            prior = data["quote_volume"][index - 28:index]
            if prior.shape != (28, 2) or np.any(prior <= 0):
                raise ValueError("invalid causal capacity window")
            participation = delta_notional / np.median(prior, axis=0)
            traded = delta != 0
            maximum_participation = max(
                maximum_participation, float(np.max(participation[traded]))
            )
            capacity_breaches += int(np.count_nonzero(traded & (participation > 0.0025)))

        funding_by_symbol = np.zeros(2)
        if not zero_funding:
            funding_by_symbol = (
                old_quantity * data["funding_cash_before_exit_per_unit"][index]
                + quantity * data["funding_cash_after_entry_per_unit"][index]
            )
        price_by_symbol = np.zeros(2)
        if index < end:
            price_by_symbol = quantity * (data["execution_open"][index + 1] - open_now)

        equity_at_open_after_cashflows = CAPITAL + cumulative + float(
            funding_by_symbol.sum() - cost_by_symbol.sum()
        )
        if np.any(quantity != 0):
            adverse_move = np.where(
                quantity > 0,
                quantity * (data["low"][index] - open_now),
                quantity * (data["high"][index] - open_now),
            )
            stress_equity = equity_at_open_after_cashflows + float(adverse_move.sum())
            maintenance = 0.05 * float(
                np.sum(np.abs(quantity) * data["high"][index])
            )
            minimum_margin_buffer = min(minimum_margin_buffer, stress_equity / maintenance)

        net_by_symbol = price_by_symbol + funding_by_symbol - cost_by_symbol
        net = float(net_by_symbol.sum())
        cumulative += net
        for name, values in (
            ("price", price_by_symbol), ("funding", funding_by_symbol), ("cost", cost_by_symbol),
        ):
            components[name] += values
        marked = quantity * open_now
        maximum_target_gross = max(maximum_target_gross, float(np.abs(target_weights).sum()))
        maximum_target_absolute_net = max(
            maximum_target_absolute_net, abs(float(target_weights.sum()))
        )
        maximum_marked_gross = max(maximum_marked_gross, float(np.abs(marked).sum() / CAPITAL))
        maximum_marked_absolute_net = max(
            maximum_marked_absolute_net, abs(float(marked.sum() / CAPITAL))
        )
        daily_rows.append({
            "day_ms": day, "state": state, "price_pnl_usd": float(price_by_symbol.sum()),
            "funding_pnl_usd": float(funding_by_symbol.sum()),
            "cost_usd": float(cost_by_symbol.sum()), "net_pnl_usd": net,
            "turnover_usd": float(delta_notional.sum()),
        })

    if state != 0 or np.any(quantity != 0):
        raise ValueError("final flatten failed")
    daily = np.asarray([float(row["net_pnl_usd"]) for row in daily_rows])
    total = float(daily.sum())
    equity = CAPITAL + np.cumsum(daily)
    peaks = np.maximum.accumulate(np.concatenate(([CAPITAL], equity)))
    drawdown = (peaks[1:] - equity) / peaks[1:]
    returns = daily / CAPITAL
    std = float(np.std(returns, ddof=1))
    gross_loss = float(-daily[daily < 0].sum())
    scored_days = np.asarray([int(row["day_ms"]) for row in daily_rows], dtype=np.int64)
    years = scored_days.astype("datetime64[ms]").astype("datetime64[Y]").astype(str)
    months = scored_days.astype("datetime64[ms]").astype("datetime64[M]").astype(str)
    quarters = np.asarray([f"{value[:4]}Q{(int(value[5:7]) - 1) // 3 + 1}" for value in months])
    year_pnl = {year: float(daily[years == year].sum()) for year in sorted(set(years))}
    quarter_pnl = {quarter: float(daily[quarters == quarter].sum()) for quarter in sorted(set(quarters))}
    split = int(np.searchsorted(scored_days, int(np.datetime64("2023-01-01", "ms").astype(np.int64))))
    return {
        "cost_bps": cost_bps, "signal_delay_days": signal_delay_days,
        "invert": invert, "zero_funding": zero_funding,
        "net_pnl_usd": total, "annualized_return": total / CAPITAL / 4.0,
        "daily_sharpe": float(np.mean(returns) / std * np.sqrt(365.25)) if std > 0 else 0.0,
        "profit_factor": float(daily[daily > 0].sum() / gross_loss) if gross_loss > 0 else 999.0,
        "maximum_drawdown_fraction": float(np.max(drawdown)),
        "chronological_half_pnl_usd": [float(daily[:split].sum()), float(daily[split:].sum())],
        "year_pnl_usd": year_pnl, "quarter_pnl_usd": quarter_pnl,
        "positive_years": sum(value > 0 for value in year_pnl.values()),
        "positive_quarters": sum(value > 0 for value in quarter_pnl.values()),
        "leave_best_year_pnl_usd": total - max(year_pnl.values()),
        "price_pnl_usd": float(components["price"].sum()),
        "funding_pnl_usd": float(components["funding"].sum()),
        "cost_usd": float(components["cost"].sum()),
        "transitions": transitions,
        "maximum_participation": maximum_participation,
        "capacity_breaches": capacity_breaches,
        "scalable_capital_usd": CAPITAL * 0.0025 / maximum_participation if maximum_participation > 0 else 0.0,
        "minimum_margin_buffer": minimum_margin_buffer if np.isfinite(minimum_margin_buffer) else 0.0,
        "maximum_target_gross": maximum_target_gross,
        "maximum_target_absolute_net": maximum_target_absolute_net,
        "maximum_marked_gross": maximum_marked_gross,
        "maximum_marked_absolute_net": maximum_marked_absolute_net,
        "ledger_reconciliation_error_usd": total - float(
            components["price"].sum() + components["funding"].sum() - components["cost"].sum()
        ),
        "daily": daily_rows,
    }


def evaluate(data: dict[str, np.ndarray]) -> dict[str, object]:
    baseline = replay(data, cost_bps=10.0)
    adverse = replay(data, cost_bps=20.0)
    zero_funding = replay(data, cost_bps=10.0, zero_funding=True)
    inverted = replay(data, cost_bps=0.0, invert=True)
    delayed = replay(data, cost_bps=20.0, signal_delay_days=7)
    floors = {
        "baseline_and_adverse_positive": baseline["net_pnl_usd"] > 0 and adverse["net_pnl_usd"] > 0,
        "baseline_annualized_at_least_8pct": baseline["annualized_return"] >= 0.08,
        "adverse_annualized_at_least_6pct": adverse["annualized_return"] >= 0.06,
        "baseline_sharpe_at_least_0_8": baseline["daily_sharpe"] >= 0.8,
        "baseline_profit_factor_at_least_1_1": baseline["profit_factor"] >= 1.1,
        "maximum_drawdown_at_most_15pct": max(baseline["maximum_drawdown_fraction"], adverse["maximum_drawdown_fraction"]) <= 0.15,
        "both_halves_positive": all(value > 0 for value in baseline["chronological_half_pnl_usd"]),
        "at_least_3_positive_years": baseline["positive_years"] >= 3,
        "at_least_10_positive_quarters": baseline["positive_quarters"] >= 10,
        "leave_best_year_positive": baseline["leave_best_year_pnl_usd"] > 0,
        "zero_funding_positive": zero_funding["net_pnl_usd"] > 0,
        "inverted_signal_loses_before_costs": inverted["net_pnl_usd"] < 0,
        "delayed_adverse_both_halves_positive": all(value > 0 for value in delayed["chronological_half_pnl_usd"]),
        "capacity_and_5m_scalability": baseline["capacity_breaches"] == 0 and baseline["scalable_capital_usd"] >= 5_000_000.0,
        "adverse_margin_buffer_at_least_5": adverse["minimum_margin_buffer"] >= 5.0,
        "gross_net_and_ledger_reconcile": baseline["maximum_target_gross"] <= 1.0 + 1e-12 and baseline["maximum_target_absolute_net"] <= 0.001 + 1e-12 and abs(baseline["ledger_reconciliation_error_usd"]) < 0.01,
    }
    floors = {key: bool(value) for key, value in floors.items()}
    compact = {
        name: {key: value for key, value in scenario.items() if key != "daily"}
        for name, scenario in (
            ("baseline", baseline), ("adverse", adverse), ("zero_funding", zero_funding),
            ("inverted_zero_cost", inverted), ("delayed_adverse_7d", delayed),
        )
    }
    return {
        "schema_version": "1.0", "candidate_id": "L016-BTC-ETH-RELATIVE-TREND-SMA50-200",
        "phase": "DEVELOPMENT", "contract_sha256": CONTRACT_SHA256,
        "cache_sha256": CACHE_SHA256, "parameters_optimized": False,
        "scenarios": compact, "floors": floors,
        "verdict": "DEVELOPMENT_PASS" if all(floors.values()) else "DEVELOPMENT_FAIL",
        "selection_2026_acquired": False, "test_confirmation_opened": False,
        "baseline_daily_ledger": baseline["daily"],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=Path("data/derived/b24/train_daily.npz"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"output already exists: {args.output}")
    result = evaluate(load_cache(args.cache))
    result["engine_sha256"] = sha256_file(Path(__file__))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(json.dumps({
        "output": str(args.output), "output_sha256": sha256_file(args.output),
        "verdict": result["verdict"], "floors": result["floors"],
        "scenarios": {
            name: {key: value for key, value in scenario.items() if key in {
                "net_pnl_usd", "annualized_return", "daily_sharpe", "profit_factor",
                "maximum_drawdown_fraction", "chronological_half_pnl_usd", "positive_years",
                "positive_quarters", "funding_pnl_usd", "scalable_capital_usd",
                "minimum_margin_buffer", "transitions",
            }} for name, scenario in result["scenarios"].items()
        },
    }, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
