"""G019 online allocation across lifecycle and established-market sleeves."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from greenfield.first_passage_distributional import block_ruin_probability, load_panel


SLEEVE_NAMES = (
    "ESTABLISHED_MOM30_LONG", "ESTABLISHED_MOM30_SHORT",
    "ESTABLISHED_MOM90_LONG", "ESTABLISHED_MOM90_SHORT",
    "EARLY_LISTING_LONG", "EARLY_LISTING_SHORT",
    "DISCOVERY_LONG", "DISCOVERY_SHORT",
    "BREAKOUT_LONG", "BREAKDOWN_SHORT", "MARKET_LONG", "MARKET_SHORT",
)


@dataclass(frozen=True)
class Config:
    warmup: int = 365
    lookback: int = 126
    rebalance: int = 7
    cost_one_way: float = 42e-4
    funding_per_gross_day: float = 2e-4
    min_liquidity: float = 5e6
    allocation_gross: float = 0.90
    maximum_sleeves: int = 3
    correlation_cap: float = 0.75
    temperature: float = 50.0
    score_hurdle: float = float(np.log(10.0) / 365.0)
    probability_hurdle: float = 0.50
    seed: int = 20260807


def _rolling(x: np.ndarray, window: int, statistic: str) -> np.ndarray:
    out = np.full_like(x, np.nan, dtype=float)
    for day in range(window - 1, len(x)):
        values = x[day - window + 1:day + 1]
        enough = np.isfinite(values).sum(axis=0) == window
        if statistic == "median":
            out[day, enough] = np.median(values[:, enough], axis=0)
        elif statistic == "std":
            out[day, enough] = np.std(values[:, enough], axis=0)
        elif statistic == "max":
            out[day, enough] = np.max(values[:, enough], axis=0)
        elif statistic == "min":
            out[day, enough] = np.min(values[:, enough], axis=0)
        else:
            raise ValueError(statistic)
    return out


def market_state(panel: dict[str, np.ndarray], config: Config = Config()) -> dict[str, np.ndarray]:
    open_ = np.asarray(panel["open"], float)
    high, low = np.asarray(panel["high"], float), np.asarray(panel["low"], float)
    close, qv = np.asarray(panel["close"], float), np.asarray(panel["quote_volume"], float)
    finite = np.isfinite(open_) & np.isfinite(high) & np.isfinite(low) & np.isfinite(close)
    age = np.cumsum(finite, axis=0)
    first = np.full(close.shape[1], -1, int)
    for symbol in range(close.shape[1]):
        observed = np.flatnonzero(finite[:, symbol])
        if len(observed):
            first[symbol] = int(observed[0])
    true_listing = np.broadcast_to((first > 0)[None, :], close.shape)
    logc = np.where(close > 0, np.log(close), np.nan)

    def momentum(lag: int) -> np.ndarray:
        out = np.full_like(logc, np.nan)
        out[lag:] = logc[lag:] - logc[:-lag]
        return out

    ret = np.full_like(logc, np.nan)
    ret[1:] = logc[1:] - logc[:-1]
    liquidity3, liquidity7 = _rolling(qv, 3, "median"), _rolling(qv, 7, "median")
    liquidity20 = _rolling(qv, 20, "median")
    vol20 = _rolling(ret, 20, "std")
    high20, low20 = _rolling(high, 20, "max"), _rolling(low, 20, "min")
    asset_return = np.full_like(close, np.nan)
    entry_available = np.zeros_like(finite)
    entry_available[:-1] = np.isfinite(open_[1:])
    for day in range(len(close) - 2):
        entry = open_[day + 1]
        exit_ = open_[day + 2]
        valid = np.isfinite(entry) & (entry > 0) & np.isfinite(exit_)
        asset_return[day, valid] = exit_[valid] / entry[valid] - 1
    established = finite & (age >= 90) & (liquidity20 >= config.min_liquidity)
    early = finite & true_listing & (age >= 7) & (age <= 30) & (liquidity3 >= config.min_liquidity)
    discovery = finite & true_listing & (age >= 31) & (age <= 90) & (liquidity7 >= config.min_liquidity)
    return {
        "mom7": momentum(7), "mom30": momentum(30), "mom90": momentum(90),
        "vol20": vol20, "liquidity3": liquidity3, "liquidity7": liquidity7,
        "liquidity20": liquidity20, "high20": high20, "low20": low20,
        "established": established, "early": early, "discovery": discovery,
        "asset_return": asset_return, "entry_available": entry_available,
        "day_ms": np.asarray(panel["day_ms"], np.int64), "symbols": np.asarray(panel["symbols"]),
        "close": close,
    }


def _equal_weight(names: np.ndarray, count: int, side: float, ranking: np.ndarray,
                  largest: bool = True) -> np.ndarray:
    weights = np.zeros(len(ranking))
    valid = names[np.isfinite(ranking[names])]
    if not len(valid):
        return weights
    order = np.argsort(ranking[valid], kind="stable")
    chosen = valid[order[-count:]] if largest else valid[order[:count]]
    weights[chosen] = side / len(chosen)
    return weights


def sleeve_targets(state: dict[str, np.ndarray], config: Config = Config()) -> np.ndarray:
    days, names = state["close"].shape
    targets = np.full((days, len(SLEEVE_NAMES), names), np.nan, np.float32)
    for day in range(90, days - 2):
        if day % config.rebalance:
            continue
        established = np.flatnonzero(state["established"][day])
        early = np.flatnonzero(state["early"][day])
        discovery = np.flatnonzero(state["discovery"][day])
        targets[day, 0] = _equal_weight(established, 5, 1, state["mom30"][day], True)
        targets[day, 1] = _equal_weight(established, 5, -1, state["mom30"][day], False)
        targets[day, 2] = _equal_weight(established, 5, 1, state["mom90"][day], True)
        targets[day, 3] = _equal_weight(established, 5, -1, state["mom90"][day], False)
        targets[day, 4] = _equal_weight(early, 5, 1, state["liquidity3"][day], True)
        targets[day, 5] = _equal_weight(early, 5, -1, state["liquidity3"][day], True)
        targets[day, 6] = _equal_weight(discovery, 5, 1, state["liquidity7"][day], True)
        targets[day, 7] = _equal_weight(discovery, 5, -1, state["liquidity7"][day], True)
        breakout = established[state["mom7"][day, established] > 0]
        breakdown = established[state["mom7"][day, established] < 0]
        breakout_score = state["close"][day] / state["high20"][day]
        breakdown_score = state["close"][day] / state["low20"][day] - 1
        targets[day, 8] = _equal_weight(breakout, 5, 1, breakout_score, True)
        targets[day, 9] = _equal_weight(breakdown, 5, -1, breakdown_score, False)
        targets[day, 10] = _equal_weight(established, 10, 1, state["liquidity20"][day], True)
        targets[day, 11] = _equal_weight(established, 10, -1, state["liquidity20"][day], True)
    return targets


def _period_return(current: np.ndarray, asset_return: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]:
    held = current != 0
    valid = held & np.isfinite(asset_return)
    missing = held & ~np.isfinite(asset_return)
    contribution = np.zeros_like(current)
    contribution[valid] = current[valid] * asset_return[valid]
    contribution[missing] = -np.abs(current[missing])
    gross_pnl = float(np.sum(contribution))
    updated = current.copy()
    updated[valid] *= 1 + asset_return[valid]
    updated[missing] = 0.0
    denominator = max(1 + gross_pnl, 1e-12)
    updated /= denominator
    return gross_pnl, updated, contribution


def simulate_sleeves(targets: np.ndarray, state: dict[str, np.ndarray], config: Config) -> dict[str, np.ndarray]:
    days, sleeves, names = targets.shape
    returns = np.zeros((days, sleeves))
    exposure = np.zeros((days, sleeves, names), np.float32)
    turnover = np.zeros((days, sleeves))
    current = np.zeros((sleeves, names))
    for day in range(days - 2):
        for sleeve in range(sleeves):
            cost = 0.0
            if np.isfinite(targets[day, sleeve]).any():
                target = np.nan_to_num(targets[day, sleeve].astype(float), nan=0.0)
                target = np.where(state["entry_available"][day], target, 0.0)
                turn = float(np.sum(np.abs(target - current[sleeve])))
                turnover[day, sleeve] = turn
                cost = config.cost_one_way * turn
                current[sleeve] = target
            exposure[day, sleeve] = current[sleeve]
            gross_pnl, updated, _ = _period_return(current[sleeve], state["asset_return"][day])
            gross = float(np.sum(np.abs(current[sleeve])))
            returns[day, sleeve] = gross_pnl - cost - config.funding_per_gross_day * gross
            marked_gross = float(np.sum(np.abs(updated)))
            if marked_gross > 1.0:
                returns[day, sleeve] -= config.cost_one_way * (marked_gross - 1.0)
                updated /= marked_gross
            current[sleeve] = updated
    return {"returns": returns, "exposure": exposure, "turnover": turnover}


def _statistics(sleeve_return: np.ndarray, day: int, config: Config) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    start = max(90, day - config.lookback)
    history = sleeve_return[start:day]
    sleeves = history.shape[1]
    utility, probability, correlations = np.full(sleeves, -np.inf), np.zeros(sleeves), np.eye(sleeves)
    if len(history) < config.lookback:
        return utility, probability, correlations
    ages = np.arange(len(history) - 1, -1, -1)
    weights = 0.5 ** (ages / 42.0)
    weights /= weights.sum()
    log_return = np.log(np.maximum(1 + history, 1e-12))
    for sleeve in range(sleeves):
        values = log_return[:, sleeve]
        mean = float(np.sum(weights * values))
        variance = float(np.sum(weights * (values - mean) ** 2))
        tail_n = max(1, int(np.ceil(0.05 * len(values))))
        es = abs(float(np.mean(np.sort(values)[:tail_n])))
        standard_error = float(np.std(values) / np.sqrt(len(values)))
        utility[sleeve] = mean - 0.5 * variance - 0.25 * es - 0.25 * standard_error
        successes, campaigns = 0, 0
        for origin in range(start, day - 13, 14):
            compound = float(np.prod(np.maximum(1 + sleeve_return[origin:origin + 14, sleeve], 1e-12)))
            successes += compound >= 1.10
            campaigns += 1
        probability[sleeve] = (successes + 1) / (campaigns + 2)
    if len(history) > 2:
        correlations = np.corrcoef(history, rowvar=False)
        correlations = np.where(np.isfinite(correlations), correlations, 0.0)
        np.fill_diagonal(correlations, 1.0)
    return utility, probability, correlations


def allocations(sleeve_return: np.ndarray, config: Config, mode: str) -> tuple[np.ndarray, list[dict]]:
    days, sleeves = sleeve_return.shape
    allocation = np.zeros((days, sleeves))
    current = np.zeros(sleeves)
    decisions = []
    for day in range(days - 2):
        if day >= config.warmup and day % config.rebalance == 0:
            utility, probability, correlation = _statistics(sleeve_return, day, config)
            eligible = np.flatnonzero((utility >= config.score_hurdle) &
                                      (probability >= config.probability_hurdle))
            ordered = eligible[np.argsort(utility[eligible], kind="stable")[::-1]]
            chosen = []
            for sleeve in ordered:
                if all(correlation[sleeve, other] <= config.correlation_cap for other in chosen):
                    chosen.append(int(sleeve))
                if len(chosen) >= config.maximum_sleeves:
                    break
            current = np.zeros(sleeves)
            if chosen:
                if mode == "online":
                    raw = np.exp(np.clip(config.temperature * utility[chosen], -30, 30))
                    current[chosen] = config.allocation_gross * raw / raw.sum()
                elif mode == "equal":
                    current[chosen] = config.allocation_gross / len(chosen)
                elif mode == "best":
                    current[chosen[0]] = config.allocation_gross
                else:
                    raise ValueError(mode)
            decisions.append({
                "day": int(day), "eligible": [SLEEVE_NAMES[index] for index in eligible],
                "chosen": [SLEEVE_NAMES[index] for index in chosen],
                "utility": {SLEEVE_NAMES[index]: float(utility[index]) for index in chosen},
                "target_probability": {SLEEVE_NAMES[index]: float(probability[index]) for index in chosen},
            })
        allocation[day] = current
    return allocation, decisions


def simulate_portfolio(allocation: np.ndarray, primitive: dict[str, np.ndarray],
                       state: dict[str, np.ndarray], config: Config) -> dict[str, object]:
    days, sleeves = allocation.shape
    names = primitive["exposure"].shape[2]
    daily_return = np.zeros(days)
    daily_gross = np.zeros(days)
    daily_turnover = np.zeros(days)
    current = np.zeros(names)
    symbol_abs = np.zeros(names)
    sleeve_abs = np.zeros(sleeves)
    active_campaigns = 0
    for day in range(days - 2):
        cost = 0.0
        if day >= config.warmup and day % config.rebalance == 0:
            target = allocation[day] @ primitive["exposure"][day]
            gross = float(np.sum(np.abs(target)))
            if gross > config.allocation_gross + 1e-9:
                target *= config.allocation_gross / gross
            target = np.where(state["entry_available"][day], target, 0.0)
            turn = float(np.sum(np.abs(target - current)))
            daily_turnover[day] = turn
            cost = config.cost_one_way * turn
            current = target
            active_campaigns += int(np.count_nonzero(allocation[day] > 0))
        gross_pnl, updated, contribution = _period_return(current, state["asset_return"][day])
        gross = float(np.sum(np.abs(current)))
        daily_return[day] = gross_pnl - cost - config.funding_per_gross_day * gross
        daily_gross[day] = gross
        symbol_abs += np.abs(contribution)
        sleeve_abs += np.abs(allocation[day] * primitive["returns"][day])
        marked_gross = float(np.sum(np.abs(updated)))
        if marked_gross > 1.0:
            daily_return[day] -= config.cost_one_way * (marked_gross - 1.0)
            daily_turnover[day] += marked_gross - 1.0
            updated /= marked_gross
        current = updated
    return {"daily_return": daily_return, "daily_gross": daily_gross,
            "daily_turnover": daily_turnover, "symbol_abs": symbol_abs,
            "sleeve_abs": sleeve_abs, "active_campaigns": active_campaigns}


def metrics(result: dict[str, object], state: dict[str, np.ndarray], config: Config) -> dict[str, object]:
    values = np.asarray(result["daily_return"], float)[config.warmup:-2]
    safe = np.maximum(1 + values, 1e-12)
    equity = np.cumprod(safe)
    peak = np.maximum.accumulate(equity)
    annual_multiple = float(np.exp(np.mean(np.log(safe)) * 365))
    tail_n = max(1, int(np.ceil(0.05 * len(values))))
    half = len(values) // 2
    rolling = equity[365:] / equity[:-365] if len(equity) > 365 else np.array([])
    symbol_abs, sleeve_abs = np.asarray(result["symbol_abs"]), np.asarray(result["sleeve_abs"])
    years = max(len(values) / 365, 1e-12)
    calendar = {}
    scored_days = state["day_ms"][config.warmup:len(state["day_ms"]) - 2]
    for year in sorted(set(np.datetime64(int(day), "ms").astype("datetime64[Y]").astype(str) for day in scored_days)):
        mask = np.array([np.datetime64(int(day), "ms").astype("datetime64[Y]").astype(str) == year
                         for day in scored_days])
        calendar[year] = float(np.prod(safe[mask]))
    return {
        "scored_days": int(len(values)), "final_equity_multiple": float(equity[-1]),
        "geometric_annual_equity_multiple": annual_multiple,
        "geometric_annual_pct": float((annual_multiple - 1) * 100),
        "arithmetic_annual_pct": float(np.mean(values) * 365 * 100),
        "sharpe": float(np.mean(values) / np.std(values) * np.sqrt(365)) if np.std(values) else 0.0,
        "max_drawdown_pct": float(np.max(1 - equity / peak) * 100),
        "es95_daily_pct": float(np.mean(np.sort(values)[:tail_n]) * 100),
        "worst_day_pct": float(np.min(values) * 100),
        "first_half_multiple": float(np.prod(safe[:half])), "second_half_multiple": float(np.prod(safe[half:])),
        "median_rolling_365_multiple": float(np.median(rolling)) if len(rolling) else None,
        "minimum_rolling_365_multiple": float(np.min(rolling)) if len(rolling) else None,
        "positive_calendar_year_fraction": float(np.mean([value > 1 for value in calendar.values()])),
        "calendar_year_multiples": calendar,
        "effective_sleeve_campaigns_per_year": float(result["active_campaigns"] / years),
        "mean_daily_gross": float(np.mean(np.asarray(result["daily_gross"])[config.warmup:-2])),
        "maximum_daily_gross": float(np.max(np.asarray(result["daily_gross"])[config.warmup:-2])),
        "turnover_per_day": float(np.mean(np.asarray(result["daily_turnover"])[config.warmup:-2])),
        "top_sleeve_absolute_pnl_share": float(np.max(sleeve_abs) / sleeve_abs.sum()) if sleeve_abs.sum() else 1.0,
        "top_five_symbol_absolute_pnl_share": float(np.sort(symbol_abs)[-5:].sum() / symbol_abs.sum()) if symbol_abs.sum() else 1.0,
        "ruin_50pct_probability": block_ruin_probability(values, config.seed),
        "daily_return": values,
    }


def gates(candidate: dict[str, object], equal: dict[str, object], stress: dict[str, object]) -> dict[str, object]:
    serious = {
        "geometric_growth_at_least_50pct": candidate["geometric_annual_equity_multiple"] >= 1.5,
        "sharpe_at_least_1_25": candidate["sharpe"] >= 1.25,
        "drawdown_at_most_25pct": candidate["max_drawdown_pct"] <= 25,
        "both_halves_positive": candidate["first_half_multiple"] > 1 and candidate["second_half_multiple"] > 1,
        "three_quarters_years_positive": candidate["positive_calendar_year_fraction"] >= 0.75,
        "campaigns_per_year_at_least_100": candidate["effective_sleeve_campaigns_per_year"] >= 100,
        "top_sleeve_at_most_35pct": candidate["top_sleeve_absolute_pnl_share"] <= 0.35,
        "top_five_symbols_at_most_40pct": candidate["top_five_symbol_absolute_pnl_share"] <= 0.40,
        "ruin_probability_zero": candidate["ruin_50pct_probability"] == 0,
        "stress_positive": stress["geometric_annual_equity_multiple"] > 1,
        "beats_equal_growth": candidate["geometric_annual_equity_multiple"] > equal["geometric_annual_equity_multiple"],
        "beats_equal_sharpe": candidate["sharpe"] > equal["sharpe"],
        "beats_equal_drawdown": candidate["max_drawdown_pct"] <= equal["max_drawdown_pct"],
        "beats_equal_es": candidate["es95_daily_pct"] >= equal["es95_daily_pct"],
    }
    frontier = {
        "annual_multiple_at_least_10": candidate["geometric_annual_equity_multiple"] >= 10,
        "median_rolling_365_at_least_10": (candidate["median_rolling_365_multiple"] or 0) >= 10,
        "minimum_rolling_365_at_least_1": (candidate["minimum_rolling_365_multiple"] or 0) >= 1,
        "serious_pass": all(serious.values()),
    }
    return {"serious": serious, "serious_pass": all(serious.values()),
            "frontier": frontier, "frontier_pass": all(frontier.values())}


def run_campaign(panel: dict[str, np.ndarray], config: Config = Config()) -> dict[str, object]:
    state = market_state(panel, config)
    targets = sleeve_targets(state, config)
    primitive = simulate_sleeves(targets, state, config)
    online_allocation, decisions = allocations(primitive["returns"], config, "online")
    equal_allocation, equal_decisions = allocations(primitive["returns"], config, "equal")
    best_allocation, best_decisions = allocations(primitive["returns"], config, "best")
    online_result = simulate_portfolio(online_allocation, primitive, state, config)
    equal_result = simulate_portfolio(equal_allocation, primitive, state, config)
    best_result = simulate_portfolio(best_allocation, primitive, state, config)
    candidate, equal = metrics(online_result, state, config), metrics(equal_result, state, config)
    best = metrics(best_result, state, config)
    stress_config = Config(**{**vars(config), "cost_one_way": 70e-4, "funding_per_gross_day": 3e-4})
    stress_primitive = simulate_sleeves(targets, state, stress_config)
    stress_allocation, stress_decisions = allocations(stress_primitive["returns"], stress_config, "online")
    stress_result = simulate_portfolio(stress_allocation, stress_primitive, state, stress_config)
    stress = metrics(stress_result, state, stress_config)
    lifecycle_rows = {"early_symbol_days": int(state["early"].sum()),
                      "discovery_symbol_days": int(state["discovery"].sum()),
                      "established_symbol_days": int(state["established"].sum())}
    return {
        "lifecycle_substrate": lifecycle_rows, "candidate": candidate,
        "equal_weight_control": equal, "best_single_control": best, "cost_stress": stress,
        "gates": gates(candidate, equal, stress), "sleeve_names": SLEEVE_NAMES,
        "decisions": decisions, "equal_decisions": equal_decisions,
        "best_decisions": best_decisions, "stress_decisions": stress_decisions,
    }


__all__ = ["Config", "market_state", "sleeve_targets", "simulate_sleeves", "allocations", "run_campaign", "load_panel"]
