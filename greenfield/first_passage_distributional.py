"""G015 causal first-passage and capital-recycling research harness.

The frozen authority is artifacts/freezes/g015_first_passage_distributional_contract.json.
Only the checksum-addressed 2020-2024 DEVELOPMENT panel is accepted here.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.isotonic import IsotonicRegression


DAY_MS = 86_400_000
SIDE_NAMES = np.array(["LONG", "SHORT"])
OUTCOME_NAMES = np.array(["INVALIDATION", "TIMEOUT", "TARGET", "DELIST"])


@dataclass(frozen=True)
class Config:
    min_train: int = 730
    test_days: int = 91
    max_train: int = 1095
    purge: int = 8
    calibration_days: int = 182
    horizon: int = 7
    min_age: int = 90
    min_liquidity: float = 5e6
    target: float = 0.105
    invalidation: float = 0.05
    round_trip_cost: float = 42e-4
    funding_per_day: float = 1e-4
    max_rows: int = 180_000
    slice_fraction: float = 0.10
    entry_gross_cap: float = 0.90
    max_positions: int = 10
    score_hurdle: float = float(np.log(10.0) / 365.0)
    seed: int = 20260807


FEATURE_NAMES = (
    "side_ret_1d", "side_mom_3d", "side_mom_7d", "side_mom_14d",
    "side_mom_30d", "side_mom_60d", "vol_7d", "vol_20d", "vol_60d",
    "vol_ratio_7_20", "range_1d", "range_expansion_3_20",
    "distance_to_favourable_20d", "distance_to_adverse_20d",
    "distance_to_favourable_60d", "distance_to_adverse_60d",
    "volume_shock", "log_liquidity", "side_rank_mom_7d", "side_rank_mom_30d",
    "rank_vol_20d", "rank_liquidity", "side_market_breadth",
    "market_dispersion", "side_market_mom_7d", "market_vol_20d",
    "log_observed_age", "side",
)


def load_panel(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as z:
        required = {"day_ms", "symbols", "open", "high", "low", "close", "quote_volume"}
        if not required.issubset(z.files):
            raise ValueError(f"panel schema missing {sorted(required - set(z.files))}")
        return {name: z[name] for name in required}


def _lagdiff(log_price: np.ndarray, lag: int) -> np.ndarray:
    out = np.full_like(log_price, np.nan)
    out[lag:] = log_price[lag:] - log_price[:-lag]
    return out


def _rolling_stat(x: np.ndarray, window: int, statistic: str) -> np.ndarray:
    out = np.full_like(x, np.nan, dtype=float)
    for day in range(window - 1, len(x)):
        values = x[day - window + 1:day + 1]
        enough = np.isfinite(values).sum(axis=0) == window
        if statistic == "std":
            out[day, enough] = np.std(values[:, enough], axis=0)
        elif statistic == "mean":
            out[day, enough] = np.mean(values[:, enough], axis=0)
        elif statistic == "median":
            out[day, enough] = np.median(values[:, enough], axis=0)
        elif statistic == "max":
            out[day, enough] = np.max(values[:, enough], axis=0)
        elif statistic == "min":
            out[day, enough] = np.min(values[:, enough], axis=0)
        else:
            raise ValueError(statistic)
    return out


def _cross_sectional_rank(x: np.ndarray) -> np.ndarray:
    out = np.full_like(x, np.nan, dtype=float)
    for day, row in enumerate(x):
        good = np.flatnonzero(np.isfinite(row))
        if len(good) < 2:
            continue
        order = np.argsort(row[good], kind="stable")
        ranks = np.empty(len(good), dtype=float)
        ranks[order] = np.arange(len(good), dtype=float) / (len(good) - 1)
        out[day, good] = ranks - 0.5
    return out


def causal_state(panel: dict[str, np.ndarray], config: Config = Config()) -> dict[str, np.ndarray]:
    """Compute point-in-time state. Future perturbations cannot change earlier rows."""
    open_ = np.asarray(panel["open"], float)
    high = np.asarray(panel["high"], float)
    low = np.asarray(panel["low"], float)
    close = np.asarray(panel["close"], float)
    qv = np.asarray(panel["quote_volume"], float)
    finite = np.isfinite(open_) & np.isfinite(high) & np.isfinite(low) & np.isfinite(close)
    logc = np.where(close > 0, np.log(close), np.nan)
    ret = np.full_like(logc, np.nan)
    ret[1:] = logc[1:] - logc[:-1]
    vol7 = _rolling_stat(ret, 7, "std")
    vol20 = _rolling_stat(ret, 20, "std")
    vol60 = _rolling_stat(ret, 60, "std")
    daily_range = np.where(open_ > 0, (high - low) / open_, np.nan)
    range3 = _rolling_stat(daily_range, 3, "mean")
    range20 = _rolling_stat(daily_range, 20, "mean")
    hi20, lo20 = _rolling_stat(high, 20, "max"), _rolling_stat(low, 20, "min")
    hi60, lo60 = _rolling_stat(high, 60, "max"), _rolling_stat(low, 60, "min")
    liquidity = _rolling_stat(qv, 20, "median")
    logq = np.where(qv > 0, np.log(qv), np.nan)
    qmu, qsd = _rolling_stat(logq, 20, "mean"), _rolling_stat(logq, 20, "std")
    volume_shock = (logq - qmu) / np.where(qsd > 0, qsd, np.nan)
    age = np.cumsum(finite, axis=0)
    mom3, mom7 = _lagdiff(logc, 3), _lagdiff(logc, 7)
    mom14, mom30, mom60 = _lagdiff(logc, 14), _lagdiff(logc, 30), _lagdiff(logc, 60)
    rank_mom7, rank_mom30 = _cross_sectional_rank(mom7), _cross_sectional_rank(mom30)
    rank_vol20, rank_liq = _cross_sectional_rank(vol20), _cross_sectional_rank(liquidity)
    breadth = np.nanmean(np.where(finite, ret > 0, np.nan), axis=1) - 0.5
    dispersion = np.nanstd(np.where(finite, ret, np.nan), axis=1)
    market_ret = np.nanmedian(np.where(finite, ret, np.nan), axis=1)
    market_mom7 = np.full(len(close), np.nan)
    market_vol20 = np.full(len(close), np.nan)
    for day in range(20, len(close)):
        market_mom7[day] = np.nansum(market_ret[day - 6:day + 1])
        market_vol20[day] = np.nanstd(market_ret[day - 19:day + 1])
    eligible = finite & (age >= config.min_age) & (liquidity >= config.min_liquidity) & np.isfinite(vol60)
    return {
        "ret": ret, "mom3": mom3, "mom7": mom7, "mom14": mom14, "mom30": mom30,
        "mom60": mom60, "vol7": vol7, "vol20": vol20, "vol60": vol60,
        "daily_range": daily_range, "range_expansion": range3 / np.where(range20 > 0, range20, np.nan),
        "hi20": hi20, "lo20": lo20, "hi60": hi60, "lo60": lo60,
        "volume_shock": volume_shock, "liquidity": liquidity,
        "rank_mom7": rank_mom7, "rank_mom30": rank_mom30,
        "rank_vol20": rank_vol20, "rank_liq": rank_liq,
        "breadth": breadth, "dispersion": dispersion, "market_mom7": market_mom7,
        "market_vol20": market_vol20, "age": age, "eligible": eligible,
        "day_ms": np.asarray(panel["day_ms"], np.int64), "symbols": np.asarray(panel["symbols"]),
    }


def feature_rows(state: dict[str, np.ndarray], days: np.ndarray, symbols: np.ndarray,
                 sides: np.ndarray) -> np.ndarray:
    d, n, side = np.asarray(days), np.asarray(symbols), np.asarray(sides, float)
    # Distances are non-positive until a breakout. A side chooses its favourable and adverse boundary.
    # close itself is recovered from log-return features only indirectly, so store ratios in state.
    long_f20 = state["dist_hi20"][d, n]
    short_f20 = state["dist_lo20"][d, n]
    long_f60 = state["dist_hi60"][d, n]
    short_f60 = state["dist_lo60"][d, n]
    fav20 = np.where(side > 0, long_f20, short_f20)
    adv20 = np.where(side > 0, short_f20, long_f20)
    fav60 = np.where(side > 0, long_f60, short_f60)
    adv60 = np.where(side > 0, short_f60, long_f60)
    shared = lambda name: state[name][d, n]
    rows = np.column_stack((
        side * shared("ret"), side * shared("mom3"), side * shared("mom7"),
        side * shared("mom14"), side * shared("mom30"), side * shared("mom60"),
        shared("vol7"), shared("vol20"), shared("vol60"),
        shared("vol7") / np.where(shared("vol20") > 0, shared("vol20"), np.nan),
        shared("daily_range"), shared("range_expansion"), fav20, adv20, fav60, adv60,
        shared("volume_shock"), np.log(np.maximum(shared("liquidity"), 1.0)),
        side * shared("rank_mom7"), side * shared("rank_mom30"),
        shared("rank_vol20"), shared("rank_liq"), side * state["breadth"][d],
        state["dispersion"][d], side * state["market_mom7"][d], state["market_vol20"][d],
        np.log1p(shared("age")), side,
    )).astype(np.float32)
    return rows


def add_price_distances(state: dict[str, np.ndarray], panel: dict[str, np.ndarray]) -> None:
    close = np.asarray(panel["close"], float)
    state["dist_hi20"] = close / state["hi20"] - 1
    state["dist_lo20"] = state["lo20"] / close - 1
    state["dist_hi60"] = close / state["hi60"] - 1
    state["dist_lo60"] = state["lo60"] / close - 1


def first_passage_labels(panel: dict[str, np.ndarray], state: dict[str, np.ndarray],
                         config: Config = Config()) -> dict[str, np.ndarray]:
    """Resolve LONG/SHORT paths; side axis is 0 LONG, 1 SHORT."""
    open_ = np.asarray(panel["open"], float)
    high = np.asarray(panel["high"], float)
    low = np.asarray(panel["low"], float)
    close = np.asarray(panel["close"], float)
    days, names = close.shape
    shape = (days, names, 2)
    outcome = np.full(shape, -1, np.int8)
    duration = np.full(shape, np.nan, np.float32)
    gross_return = np.full(shape, np.nan, np.float32)
    net_return = np.full(shape, np.nan, np.float32)
    exit_day = np.full(shape, -1, np.int32)
    exit_price = np.full(shape, np.nan, np.float64)

    for decision in range(days - config.horizon):
        entrants = np.flatnonzero(state["eligible"][decision] & np.isfinite(open_[decision + 1]))
        for symbol in entrants:
            entry = float(open_[decision + 1, symbol])
            if entry <= 0:
                continue
            for side_index, side in enumerate((1.0, -1.0)):
                target_price = entry * (1 + config.target) if side > 0 else entry * (1 - config.target)
                stop_price = entry * (1 - config.invalidation) if side > 0 else entry * (1 + config.invalidation)
                resolved = False
                for held in range(1, config.horizon + 1):
                    day = decision + held
                    values = (open_[day, symbol], high[day, symbol], low[day, symbol], close[day, symbol])
                    if not np.isfinite(values).all():
                        code, price, gross = 3, np.nan, -1.0
                        resolved = True
                    else:
                        o, h, l, c = map(float, values)
                        if side > 0:
                            if o <= stop_price:
                                code, price, gross, resolved = 0, o, o / entry - 1, True
                            elif o >= target_price:
                                code, price, gross, resolved = 2, o, o / entry - 1, True
                            elif l <= stop_price:  # adverse resolution if both barriers occur
                                code, price, gross, resolved = 0, stop_price, -config.invalidation, True
                            elif h >= target_price:
                                code, price, gross, resolved = 2, target_price, config.target, True
                        else:
                            if o >= stop_price:
                                code, price, gross, resolved = 0, o, 1 - o / entry, True
                            elif o <= target_price:
                                code, price, gross, resolved = 2, o, 1 - o / entry, True
                            elif h >= stop_price:  # adverse resolution if both barriers occur
                                code, price, gross, resolved = 0, stop_price, -config.invalidation, True
                            elif l <= target_price:
                                code, price, gross, resolved = 2, target_price, config.target, True
                        if not resolved and held == config.horizon:
                            code, price, gross = 1, c, side * (c / entry - 1)
                            resolved = True
                    if resolved:
                        costs = config.round_trip_cost + config.funding_per_day * held
                        net = max(-1.0, float(gross) - costs)
                        # Make gross reconcile to the insolvency floor after modeled costs.
                        gross = net + costs
                        outcome[decision, symbol, side_index] = code
                        duration[decision, symbol, side_index] = held
                        gross_return[decision, symbol, side_index] = gross
                        net_return[decision, symbol, side_index] = net
                        exit_day[decision, symbol, side_index] = day
                        exit_price[decision, symbol, side_index] = price
                        break
    log_payoff = np.log(np.maximum(1 + net_return, 1e-12)).astype(np.float32)
    return {
        "outcome": outcome, "duration": duration, "gross_return": gross_return,
        "net_return": net_return, "log_payoff": log_payoff,
        "exit_day": exit_day, "exit_price": exit_price,
    }


def _row_index(state: dict[str, np.ndarray], labels: dict[str, np.ndarray], start: int,
               stop: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mask = state["eligible"][start:stop] & np.isfinite(labels["net_return"][start:stop]).all(axis=2)
    day, symbol = np.where(mask)
    day = day + start
    return np.repeat(day, 2), np.repeat(symbol, 2), np.tile(np.array([1, -1], np.int8), len(day))


def _targets(labels: dict[str, np.ndarray], days: np.ndarray, symbols: np.ndarray,
             sides: np.ndarray) -> dict[str, np.ndarray]:
    side_index = (sides < 0).astype(int)
    outcome = labels["outcome"][days, symbols, side_index]
    return {
        "target": (outcome == 2).astype(np.int8),
        "stop": np.isin(outcome, (0, 3)).astype(np.int8),
        "log_payoff": labels["log_payoff"][days, symbols, side_index],
        "log_duration": np.log1p(labels["duration"][days, symbols, side_index]),
    }


def _classifier(iterations: int, config: Config) -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        learning_rate=0.05, max_iter=iterations, max_leaf_nodes=15,
        min_samples_leaf=50, l2_regularization=1.0, max_bins=127,
        early_stopping=False, random_state=config.seed,
    )


def _regressor(iterations: int, config: Config) -> HistGradientBoostingRegressor:
    return HistGradientBoostingRegressor(
        learning_rate=0.05, max_iter=iterations, max_leaf_nodes=15,
        min_samples_leaf=50, l2_regularization=1.0, max_bins=127,
        early_stopping=False, random_state=config.seed,
    )


def _normalize_probabilities(target: np.ndarray, stop: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    target, stop = np.clip(target, 0, 1), np.clip(stop, 0, 1)
    total = target + stop
    scale = np.maximum(total, 1.0)
    target, stop = target / scale, stop / scale
    return target, stop, np.maximum(0.0, 1 - target - stop)


def _ece(probability: np.ndarray, label: np.ndarray, bins: int = 10) -> float:
    edges = np.linspace(0, 1, bins + 1)
    total = len(label)
    value = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        chosen = (probability >= lo) & ((probability < hi) | ((hi == 1) & (probability <= hi)))
        if chosen.any():
            value += chosen.mean() * abs(float(probability[chosen].mean() - label[chosen].mean()))
    return float(value if total else np.nan)


def walk_forward_scores(state: dict[str, np.ndarray], labels: dict[str, np.ndarray],
                        config: Config = Config()) -> dict[str, object]:
    days_count, names_count = state["eligible"].shape
    score = np.full((days_count, names_count, 2), np.nan, np.float32)
    p_target = np.full_like(score, np.nan)
    p_stop = np.full_like(score, np.nan)
    predicted_days = np.full_like(score, np.nan)
    windows: list[dict] = []

    for start in range(config.min_train + config.purge, days_count - config.horizon, config.test_days):
        stop = min(start + config.test_days, days_count - config.horizon)
        train_stop = start - config.purge
        calibration_start = train_stop - config.calibration_days
        model_stop = calibration_start - config.purge
        model_start = max(60, train_stop - config.max_train)
        train_idx = _row_index(state, labels, model_start, model_stop)
        cal_idx = _row_index(state, labels, calibration_start, train_stop)
        if not len(train_idx[0]) or not len(cal_idx[0]):
            continue
        if len(train_idx[0]) > config.max_rows:
            train_idx = tuple(values[-config.max_rows:] for values in train_idx)
        x_train = feature_rows(state, *train_idx)
        y_train = _targets(labels, *train_idx)
        x_cal = feature_rows(state, *cal_idx)
        y_cal = _targets(labels, *cal_idx)
        finite_train = np.isfinite(x_train).all(axis=1)
        finite_cal = np.isfinite(x_cal).all(axis=1)
        x_train = x_train[finite_train]
        x_cal = x_cal[finite_cal]
        y_train = {key: value[finite_train] for key, value in y_train.items()}
        y_cal = {key: value[finite_cal] for key, value in y_cal.items()}
        if len(x_train) < 5000 or len(x_cal) < 1000:
            continue

        target_model, stop_model = _classifier(80, config), _classifier(80, config)
        payoff_model, duration_model = _regressor(100, config), _regressor(60, config)
        target_model.fit(x_train, y_train["target"])
        stop_model.fit(x_train, y_train["stop"])
        payoff_model.fit(x_train, y_train["log_payoff"])
        duration_model.fit(x_train, y_train["log_duration"])
        raw_target_cal = target_model.predict_proba(x_cal)[:, 1]
        raw_stop_cal = stop_model.predict_proba(x_cal)[:, 1]
        iso_target = IsotonicRegression(out_of_bounds="clip").fit(raw_target_cal, y_cal["target"])
        iso_stop = IsotonicRegression(out_of_bounds="clip").fit(raw_stop_cal, y_cal["stop"])
        residual_mad = float(np.median(np.abs(y_cal["log_payoff"] - payoff_model.predict(x_cal))))

        test_mask = state["eligible"][start:stop]
        test_day, test_symbol = np.where(test_mask)
        test_day = test_day + start
        test_day = np.repeat(test_day, 2)
        test_symbol = np.repeat(test_symbol, 2)
        test_side = np.tile(np.array([1, -1], np.int8), len(test_day) // 2)
        x_test = feature_rows(state, test_day, test_symbol, test_side)
        finite_test = np.isfinite(x_test).all(axis=1)
        test_day, test_symbol, test_side = test_day[finite_test], test_symbol[finite_test], test_side[finite_test]
        x_test = x_test[finite_test]
        raw_target = target_model.predict_proba(x_test)[:, 1]
        raw_stop = stop_model.predict_proba(x_test)[:, 1]
        pt, ps, _ = _normalize_probabilities(iso_target.predict(raw_target), iso_stop.predict(raw_stop))
        pred_log = payoff_model.predict(x_test) - 0.25 * residual_mad
        pred_days = np.clip(np.expm1(duration_model.predict(x_test)), 1, config.horizon)
        rate = pred_log / pred_days
        side_index = (test_side < 0).astype(int)
        score[test_day, test_symbol, side_index] = rate
        p_target[test_day, test_symbol, side_index] = pt
        p_stop[test_day, test_symbol, side_index] = ps
        predicted_days[test_day, test_symbol, side_index] = pred_days
        cal_pt, cal_ps, _ = _normalize_probabilities(iso_target.predict(raw_target_cal), iso_stop.predict(raw_stop_cal))
        windows.append({
            "start_day_ms": int(state["day_ms"][start]), "end_day_ms": int(state["day_ms"][stop - 1]),
            "training_rows": int(len(x_train)), "calibration_rows": int(len(x_cal)),
            "residual_mad_log_payoff": residual_mad,
            "target_ece_calibration": _ece(cal_pt, y_cal["target"]),
            "stop_ece_calibration": _ece(cal_ps, y_cal["stop"]),
        })
    return {"score": score, "p_target": p_target, "p_stop": p_stop,
            "predicted_days": predicted_days, "windows": windows}


def _mark(position: dict, close_price: float) -> tuple[float, float]:
    if not np.isfinite(close_price):
        return -position["notional"], 0.0
    ratio = close_price / position["entry_price"]
    gross_pnl = position["notional"] * position["side"] * (ratio - 1)
    exposure = position["notional"] * ratio
    return gross_pnl, exposure


def replay(scores: dict[str, object], labels: dict[str, np.ndarray], panel: dict[str, np.ndarray],
           state: dict[str, np.ndarray], config: Config = Config(),
           hurdle: float | None = None) -> dict[str, object]:
    hurdle = config.score_hurdle if hurdle is None else hurdle
    score = np.asarray(scores["score"])
    pt = np.asarray(scores.get("p_target", np.full_like(score, np.nan)))
    ps = np.asarray(scores.get("p_stop", np.full_like(score, np.nan)))
    close = np.asarray(panel["close"], float)
    open_ = np.asarray(panel["open"], float)
    days_count, names_count = close.shape
    balance, active = 1.0, []
    equity = np.full(days_count, np.nan)
    daily_gross = np.zeros(days_count)
    trades: list[dict] = []
    forced_reductions = 0
    first_score = int(np.flatnonzero(np.isfinite(score).any(axis=(1, 2)))[0])
    equity[:first_score + 1] = 1.0

    for day in range(first_score + 1, days_count):
        previous_equity = float(equity[day - 1])
        active_symbols = {position["symbol_index"] for position in active}
        active_notional = sum(position["notional"] for position in active)
        candidates = []
        decision = day - 1
        for symbol in range(names_count):
            if symbol in active_symbols or not np.isfinite(open_[day, symbol]):
                continue
            side_index = int(np.nanargmax(score[decision, symbol])) if np.isfinite(score[decision, symbol]).any() else -1
            if side_index < 0:
                continue
            value = float(score[decision, symbol, side_index])
            if np.isfinite(value) and value >= hurdle and labels["exit_day"][decision, symbol, side_index] >= day:
                candidates.append((value, symbol, side_index))
        candidates.sort(key=lambda item: (-item[0], int(item[1])))
        for value, symbol, side_index in candidates:
            if len(active) >= config.max_positions:
                break
            room = max(0.0, config.entry_gross_cap * previous_equity - active_notional)
            notional = min(config.slice_fraction * previous_equity, room)
            if notional <= 1e-12 or previous_equity <= 0:
                break
            side = 1 if side_index == 0 else -1
            active.append({
                "decision": decision, "entry_day": day, "symbol_index": symbol,
                "symbol": str(state["symbols"][symbol]), "side_index": side_index, "side": side,
                "entry_price": float(open_[day, symbol]), "notional": float(notional), "score": value,
                "p_target": float(pt[decision, symbol, side_index]),
                "p_stop": float(ps[decision, symbol, side_index]),
                "planned_exit": int(labels["exit_day"][decision, symbol, side_index]),
            })
            active_notional += notional

        survivors = []
        for position in active:
            if position["planned_exit"] == day:
                d, s, side_index = position["decision"], position["symbol_index"], position["side_index"]
                held = int(labels["duration"][d, s, side_index])
                gross = float(labels["gross_return"][d, s, side_index])
                net = max(-1.0, gross - config.round_trip_cost - config.funding_per_day * held)
                pnl = position["notional"] * net
                balance += pnl
                trades.append({
                    "decision_day_ms": int(state["day_ms"][d]), "entry_day_ms": int(state["day_ms"][position["entry_day"]]),
                    "exit_day_ms": int(state["day_ms"][day]), "symbol": position["symbol"],
                    "side": str(SIDE_NAMES[side_index]), "outcome": str(OUTCOME_NAMES[labels["outcome"][d, s, side_index]]),
                    "held_days": held, "net_return": net,
                    "notional": position["notional"], "pnl": pnl, "score": position["score"],
                    "p_target": position["p_target"], "p_stop": position["p_stop"], "forced": False,
                })
            else:
                survivors.append(position)
        active = survivors

        def marked() -> tuple[float, float]:
            unreal, exposure = 0.0, 0.0
            for position in active:
                p, e = _mark(position, close[day, position["symbol_index"]])
                unreal += p
                exposure += e
            return balance + unreal, exposure

        marked_equity, exposure = marked()
        while active and marked_equity > 0 and exposure / marked_equity > 1.0 + 1e-12:
            position = min(active, key=lambda item: (item["score"], item["symbol_index"]))
            active.remove(position)
            held = day - position["entry_day"] + 1
            price = close[day, position["symbol_index"]]
            raw = position["side"] * (price / position["entry_price"] - 1) if np.isfinite(price) else -1.0
            net = max(-1.0, raw - config.round_trip_cost - config.funding_per_day * held)
            pnl = position["notional"] * net
            balance += pnl
            forced_reductions += 1
            trades.append({
                "decision_day_ms": int(state["day_ms"][position["decision"]]),
                "entry_day_ms": int(state["day_ms"][position["entry_day"]]), "exit_day_ms": int(state["day_ms"][day]),
                "symbol": position["symbol"], "side": str(SIDE_NAMES[position["side_index"]]),
                "outcome": "GROSS_GUARD", "held_days": held, "net_return": net,
                "notional": position["notional"], "pnl": pnl, "score": position["score"],
                "p_target": position["p_target"], "p_stop": position["p_stop"], "forced": True,
            })
            marked_equity, exposure = marked()
        equity[day] = marked_equity
        daily_gross[day] = exposure / marked_equity if marked_equity > 0 else np.inf

    return {"equity": equity, "daily_gross": daily_gross, "trades": trades,
            "first_score_day": first_score, "forced_reductions": forced_reductions}


def block_ruin_probability(daily_return: np.ndarray, seed: int, paths: int = 2000,
                           block: int = 20) -> float:
    values = np.asarray(daily_return)[np.isfinite(daily_return)]
    if not len(values):
        return 1.0
    rng = np.random.default_rng(seed)
    ruined = 0
    for _ in range(paths):
        sampled = []
        while len(sampled) < len(values):
            start = int(rng.integers(0, max(1, len(values) - block + 1)))
            sampled.extend(values[start:start + block])
        curve = np.cumprod(np.maximum(1 + np.asarray(sampled[:len(values)]), 1e-12))
        ruined += bool(np.min(curve) <= 0.5)
    return ruined / paths


def economic_metrics(replay_result: dict[str, object], windows: list[dict],
                     config: Config = Config()) -> dict[str, object]:
    equity = np.asarray(replay_result["equity"], float)
    start = int(replay_result["first_score_day"])
    curve = equity[start:]
    curve = curve[np.isfinite(curve)]
    daily_return = curve[1:] / curve[:-1] - 1
    safe = np.maximum(1 + daily_return, 1e-12)
    log_return = np.log(safe)
    annual_multiple = float(np.exp(np.mean(log_return) * 365)) if len(log_return) else 0.0
    peak = np.maximum.accumulate(curve)
    tail_n = max(1, int(np.ceil(0.05 * len(daily_return))))
    trades = replay_result["trades"]
    symbol_absolute_pnl: dict[str, float] = {}
    for trade in trades:
        symbol_absolute_pnl[trade["symbol"]] = symbol_absolute_pnl.get(trade["symbol"], 0.0) + abs(float(trade["pnl"]))
    absolute = sorted(symbol_absolute_pnl.values(), reverse=True)
    total_absolute = sum(absolute)
    trade_years = max(len(daily_return) / 365, 1e-12)
    rolling = curve[365:] / curve[:-365] if len(curve) > 365 else np.array([])
    half = len(daily_return) // 2
    return {
        "scored_days": int(len(daily_return)), "final_equity_multiple": float(curve[-1] / curve[0]),
        "geometric_annual_equity_multiple": annual_multiple,
        "geometric_annual_pct": float((annual_multiple - 1) * 100),
        "arithmetic_annual_pct": float(np.mean(daily_return) * 365 * 100),
        "sharpe": float(np.mean(daily_return) / np.std(daily_return) * np.sqrt(365)) if np.std(daily_return) else 0.0,
        "max_drawdown_pct": float(np.max(1 - curve / peak) * 100),
        "es95_daily_pct": float(np.mean(np.sort(daily_return)[:tail_n]) * 100),
        "worst_day_pct": float(np.min(daily_return) * 100),
        "first_half_multiple": float(np.prod(safe[:half])) if half else 1.0,
        "second_half_multiple": float(np.prod(safe[half:])) if half else 1.0,
        "median_rolling_365_multiple": float(np.median(rolling)) if len(rolling) else None,
        "minimum_rolling_365_multiple": float(np.min(rolling)) if len(rolling) else None,
        "resolved_trades": int(len(trades)), "trades_per_effective_year": float(len(trades) / trade_years),
        "mean_trade_net_return_pct": float(np.mean([t["net_return"] for t in trades]) * 100) if trades else None,
        "target_rate": float(np.mean([t["outcome"] == "TARGET" for t in trades])) if trades else None,
        "flat_day_fraction": float(np.mean(np.asarray(replay_result["daily_gross"])[start + 1:] == 0)),
        "maximum_marked_gross": float(np.nanmax(np.asarray(replay_result["daily_gross"])[start + 1:])),
        "forced_gross_reductions": int(replay_result["forced_reductions"]),
        "top_symbol_absolute_pnl_share": float(absolute[0] / total_absolute) if absolute else 1.0,
        "top_five_absolute_pnl_share": float(sum(absolute[:5]) / total_absolute) if absolute else 1.0,
        "ruin_50pct_probability": block_ruin_probability(daily_return, config.seed),
        "daily_return": daily_return,
    }


def _window_stability(metrics: dict[str, object], replay_result: dict[str, object],
                      state: dict[str, np.ndarray], windows: list[dict]) -> list[dict]:
    equity = np.asarray(replay_result["equity"], float)
    out = []
    for window in windows:
        start = int(np.searchsorted(state["day_ms"], window["start_day_ms"]))
        stop = int(np.searchsorted(state["day_ms"], window["end_day_ms"], side="right"))
        segment = equity[start:stop]
        segment = segment[np.isfinite(segment)]
        multiple = float(segment[-1] / segment[0]) if len(segment) > 1 and segment[0] else 1.0
        item = {key: value for key, value in window.items()}
        item["equity_multiple"] = multiple
        item["positive"] = bool(multiple > 1)
        out.append(item)
    metrics["walk_forward_windows"] = out
    metrics["positive_window_fraction"] = float(np.mean([w["positive"] for w in out])) if out else 0.0
    return out


def _gate(metrics: dict[str, object], stressed: dict[str, object]) -> dict[str, object]:
    serious = {
        "geometric_growth_at_least_50pct": metrics["geometric_annual_equity_multiple"] >= 1.5,
        "sharpe_at_least_1_25": metrics["sharpe"] >= 1.25,
        "drawdown_at_most_25pct": metrics["max_drawdown_pct"] <= 25,
        "both_halves_positive": metrics["first_half_multiple"] > 1 and metrics["second_half_multiple"] > 1,
        "positive_windows_at_least_75pct": metrics["positive_window_fraction"] >= 0.75,
        "trades_per_year_at_least_250": metrics["trades_per_effective_year"] >= 250,
        "top_symbol_at_most_15pct": metrics["top_symbol_absolute_pnl_share"] <= 0.15,
        "top_five_at_most_40pct": metrics["top_five_absolute_pnl_share"] <= 0.40,
        "ruin_probability_zero": metrics["ruin_50pct_probability"] == 0,
        "cost_stress_positive": stressed["geometric_annual_equity_multiple"] > 1,
    }
    frontier = {
        "annual_multiple_at_least_10": metrics["geometric_annual_equity_multiple"] >= 10,
        "median_rolling_365_at_least_10": (metrics["median_rolling_365_multiple"] or 0) >= 10,
        "minimum_rolling_365_at_least_1": (metrics["minimum_rolling_365_multiple"] or 0) >= 1,
        "serious_gate_pass": all(serious.values()),
    }
    return {"serious": serious, "serious_pass": all(serious.values()),
            "frontier": frontier, "frontier_pass": all(frontier.values())}


def run_campaign(panel: dict[str, np.ndarray], config: Config = Config()) -> dict[str, object]:
    state = causal_state(panel, config)
    add_price_distances(state, panel)
    labels = first_passage_labels(panel, state, config)
    scored_from = config.min_train + config.purge
    actual_rate = labels["log_payoff"] / labels["duration"]
    eligible_rate = actual_rate[scored_from:-config.horizon][
        np.repeat(state["eligible"][scored_from:-config.horizon, :, None], 2, axis=2)
    ]
    eligible_rate = eligible_rate[np.isfinite(eligible_rate)]
    oracle_threshold = float(np.quantile(eligible_rate, 0.90))
    oracle_scores = np.where(actual_rate >= oracle_threshold, actual_rate, np.nan).astype(np.float32)
    oracle_scores[:scored_from] = np.nan
    oracle = replay({"score": oracle_scores}, labels, panel, state, config, hurdle=oracle_threshold)
    oracle_metrics = economic_metrics(oracle, [], config)
    substrate_outcomes = labels["outcome"][scored_from:-config.horizon]
    substrate_mask = np.repeat(state["eligible"][scored_from:-config.horizon, :, None], 2, axis=2)
    substrate_mask &= substrate_outcomes >= 0
    substrate = {
        "eligible_side_events": int(len(eligible_rate)), "oracle_top_decile_rate_threshold": oracle_threshold,
        "target_base_rate": float(np.mean(substrate_outcomes[substrate_mask] == 2)),
        "invalidation_base_rate": float(np.mean(np.isin(substrate_outcomes[substrate_mask], (0, 3)))),
        "oracle_top_decile_final_multiple": oracle_metrics["final_equity_multiple"],
        "oracle_top_decile_annual_multiple": oracle_metrics["geometric_annual_equity_multiple"],
        "substrate_gate_pass": oracle_metrics["geometric_annual_equity_multiple"] >= 10,
        "warning": "oracle uses future outcomes and is only an unattainable ceiling/capacity check",
    }
    scores = walk_forward_scores(state, labels, config)
    candidate_replay = replay(scores, labels, panel, state, config)
    candidate = economic_metrics(candidate_replay, scores["windows"], config)
    _window_stability(candidate, candidate_replay, state, scores["windows"])
    stress_config = Config(**{**vars(config), "round_trip_cost": 84e-4, "funding_per_day": 2e-4})
    stressed_replay = replay(scores, labels, panel, state, stress_config)
    stressed = economic_metrics(stressed_replay, scores["windows"], stress_config)
    _window_stability(stressed, stressed_replay, state, scores["windows"])
    gates = _gate(candidate, stressed)
    return {
        "substrate": substrate, "candidate": candidate, "cost_stress": stressed, "gates": gates,
        "model_windows": scores["windows"], "trades": candidate_replay["trades"],
        "stress_trades": stressed_replay["trades"], "feature_names": FEATURE_NAMES,
    }
