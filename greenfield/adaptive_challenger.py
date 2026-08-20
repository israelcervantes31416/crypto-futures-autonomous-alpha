"""G009 shared adaptive champion--challenger harness (NumPy only).

The frozen contract is artifacts/freezes/g009_adaptive_challenger_contract.json.
This module owns one causal feature pipeline, one walk-forward loop, one portfolio
constructor and one economic report for every model. It never reads sealed data.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class Config:
    min_train: int = 504
    test_days: int = 126
    purge: int = 5
    max_train: int = 1008
    horizon: int = 5
    rebalance: int = 5
    legs: int = 8
    gross: float = 0.5
    min_liquidity: float = 5e6
    cost_one_way: float = 21 / 1e4
    capital: float = 100_000.0
    seed: int = 20260807


FEATURE_NAMES = (
    "ret_1d", "mom_5d", "mom_14d", "mom_60d", "vol_20d", "vol_60d",
    "vol_ratio", "funding_1d", "funding_5d", "premium_level",
    "premium_change_5d", "taker_imbalance", "volume_shock", "log_liquidity",
    "breadth", "dispersion", "kalman_residual", "kalman_trend",
    "market_trend", "market_vol_regime",
)


def _rolling_sum(x: np.ndarray, window: int) -> np.ndarray:
    out = np.full_like(x, np.nan, dtype=float)
    for d in range(window, len(x)):
        a = x[d - window + 1:d + 1]
        good = np.isfinite(a).sum(axis=0) == window
        out[d, good] = np.sum(a[:, good], axis=0)
    return out


def _rolling_std(x: np.ndarray, window: int) -> np.ndarray:
    out = np.full_like(x, np.nan, dtype=float)
    for d in range(window, len(x)):
        a = x[d - window + 1:d + 1]
        good = np.isfinite(a).sum(axis=0) == window
        out[d, good] = np.std(a[:, good], axis=0)
    return out


def causal_features(panel: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Build features using values no later than each row's close."""
    close = np.asarray(panel["close"], float)
    qv = np.asarray(panel["quote_volume"], float)
    funding = np.asarray(panel["funding_rate"], float)
    premium = np.asarray(panel["premium_close"], float)
    flow = np.asarray(panel["taker_imbalance"], float)
    membership = np.asarray(panel["membership"], bool)
    d_count, n_count = close.shape
    logc = np.where(close > 0, np.log(close), np.nan)
    ret = np.full_like(logc, np.nan)
    ret[1:] = logc[1:] - logc[:-1]

    def lagdiff(k: int) -> np.ndarray:
        z = np.full_like(logc, np.nan)
        z[k:] = logc[k:] - logc[:-k]
        return z

    vol20, vol60 = _rolling_std(ret, 20), _rolling_std(ret, 60)
    fund5 = _rolling_sum(funding, 5)
    prem5 = np.full_like(premium, np.nan)
    prem5[5:] = premium[5:] - premium[:-5]
    logq = np.where(qv > 0, np.log(qv), np.nan)
    volume_shock = np.full_like(logq, np.nan)
    liquidity = np.full_like(qv, np.nan)
    for d in range(20, d_count):
        hist = logq[d - 20:d]
        mu, sd = np.nanmean(hist, axis=0), np.nanstd(hist, axis=0)
        volume_shock[d] = np.where(sd > 0, (logq[d] - mu) / sd, np.nan)
        liquidity[d] = np.nanmedian(qv[d - 20:d], axis=0)

    masked_ret = np.where(membership, ret, np.nan)
    breadth = np.nanmean(np.where(membership, ret > 0, np.nan), axis=1)
    dispersion = np.nanstd(masked_ret, axis=1)
    market = np.nanmedian(masked_ret, axis=1)
    market_trend = np.full(d_count, np.nan)
    market_vol = np.full(d_count, np.nan)
    for d in range(60, d_count):
        market_trend[d] = np.nanmean(market[d - 20 + 1:d + 1])
        market_vol[d] = np.nanstd(market[d - 60 + 1:d + 1])

    # Fixed-gain local-level filter. The prediction is formed before seeing close[d];
    # residual and updated trend then become available at close[d].
    level = np.full(n_count, np.nan)
    previous_level = np.full(n_count, np.nan)
    kres = np.full_like(logc, np.nan)
    ktrend = np.full_like(logc, np.nan)
    for d in range(d_count):
        obs = logc[d]
        initialise = np.isfinite(obs) & ~np.isfinite(level)
        level[initialise] = obs[initialise]
        previous_level[initialise] = obs[initialise]
        valid = np.isfinite(obs) & np.isfinite(level)
        residual = obs[valid] - level[valid]
        new_level = level[valid] + 0.10 * residual
        kres[d, valid] = residual
        ktrend[d, valid] = new_level - previous_level[valid]
        previous_level[valid] = level[valid]
        level[valid] = new_level

    features = np.stack((
        ret, lagdiff(5), lagdiff(14), lagdiff(60), vol20, vol60,
        vol20 / np.where(vol60 > 0, vol60, np.nan), funding, fund5, premium,
        prem5, flow, volume_shock, np.log(np.where(liquidity > 0, liquidity, np.nan)),
        np.broadcast_to(breadth[:, None], close.shape),
        np.broadcast_to(dispersion[:, None], close.shape), kres, ktrend,
        np.broadcast_to(market_trend[:, None], close.shape),
        np.broadcast_to(market_vol[:, None], close.shape),
    ), axis=2)

    open_ = np.asarray(panel["execution_open"], float)
    target = np.full_like(close, np.nan)
    h = 5
    target[:-h - 1] = np.log(open_[h + 1:] / open_[1:-h])
    next_open_return = np.full_like(close, np.nan)
    next_open_return[:-2] = np.log(open_[2:] / open_[1:-1])
    eligible = membership & np.isfinite(vol20) & (vol20 > 0) & (liquidity >= 5e6)
    return {
        "features": features, "target": target, "next_open_return": next_open_return,
        "vol20": vol20, "liquidity": liquidity, "eligible": eligible,
        "funding": funding, "day_ms": np.asarray(panel["day_ms"]),
        "symbols": np.asarray(panel["symbols"]),
    }


def _standardise_fit(x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mu = np.nanmean(x, axis=0)
    sd = np.nanstd(x, axis=0)
    sd = np.where(np.isfinite(sd) & (sd > 1e-12), sd, 1.0)
    return (x - mu) / sd, mu, sd


def _ridge_fit(x: np.ndarray, y: np.ndarray, lam: float = 10.0) -> tuple[float, np.ndarray]:
    ym = float(np.mean(y))
    a = x.T @ x + lam * np.eye(x.shape[1])
    return ym, np.linalg.solve(a, x.T @ (y - ym))


def _logistic_fit(x: np.ndarray, y: np.ndarray) -> tuple[float, np.ndarray]:
    prevalence = float(np.clip(np.mean(y), 1e-4, 1 - 1e-4))
    b0 = float(np.log(prevalence / (1 - prevalence)))
    b = np.zeros(x.shape[1])
    n = max(len(y), 1)
    for i in range(160):
        z = np.clip(b0 + x @ b, -30, 30)
        p = 1 / (1 + np.exp(-z))
        rate = 0.25 / np.sqrt(i + 1)
        b0 -= rate * float(np.mean(p - y))
        b -= rate * ((x.T @ (p - y)) / n + b)
    return b0, b


def _boost_fit(x: np.ndarray, y: np.ndarray, rounds: int = 40) -> tuple[float, list[tuple]]:
    base = float(np.mean(y))
    pred = np.full(len(y), base)
    trees: list[tuple] = []
    thresholds = [np.quantile(x[:, j], (0.25, 0.5, 0.75)) for j in range(x.shape[1])]
    for _ in range(rounds):
        residual = y - pred
        best = None
        for j, cuts in enumerate(thresholds):
            for cut in cuts:
                left = x[:, j] <= cut
                if left.sum() < 20 or (~left).sum() < 20:
                    continue
                lv, rv = float(np.mean(residual[left])), float(np.mean(residual[~left]))
                err = float(np.mean((residual - np.where(left, lv, rv)) ** 2))
                if best is None or err < best[0]:
                    best = (err, j, float(cut), lv, rv)
        if best is None:
            break
        _, j, cut, lv, rv = best
        lv, rv = 0.05 * lv, 0.05 * rv
        pred += np.where(x[:, j] <= cut, lv, rv)
        trees.append((j, cut, lv, rv))
    return base, trees


def _boost_predict(x: np.ndarray, model: tuple[float, list[tuple]]) -> np.ndarray:
    out = np.full(len(x), model[0])
    for j, cut, lv, rv in model[1]:
        out += np.where(x[:, j] <= cut, lv, rv)
    return out


def _quantile_fit(x: np.ndarray, y: np.ndarray, q: float) -> tuple[float, np.ndarray]:
    b0 = float(np.quantile(y, q))
    b = np.zeros(x.shape[1])
    n = max(len(y), 1)
    for i in range(120):
        residual = y - (b0 + x @ b)
        grad = q - (residual < 0).astype(float)
        rate = 0.015 / np.sqrt(i + 1)
        b0 += rate * float(np.mean(grad))
        b += rate * ((x.T @ grad) / n - 0.1 * b)
    return b0, b


def fit_predict_models(x_train: np.ndarray, y: np.ndarray, x_test: np.ndarray,
                       hurdle: float = 42 / 1e4) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    xs, mu, sd = _standardise_fit(x_train)
    xt = (x_test - mu) / sd
    intercept, coef = _ridge_fit(xs, y)
    ridge = intercept + xt @ coef
    label = (y > hurdle).astype(float)
    li, lc = _logistic_fit(xs, label)
    logistic = 1 / (1 + np.exp(-np.clip(li + xt @ lc, -30, 30))) - 0.5
    boost_model = _boost_fit(xs, y)
    boost = _boost_predict(xt, boost_model)
    quantiles = []
    for q in (0.25, 0.5, 0.75):
        qi, qc = _quantile_fit(xs, y, q)
        quantiles.append(qi + xt @ qc)
    q25, q50, q75 = quantiles
    uncertainty = np.maximum(np.abs(q75 - q25), 1e-4)
    raw = {"RIDGE": ridge, "LOGISTIC": logistic, "BOOSTED_STUMPS": boost,
           "QUANTILE": q50}
    ranks = []
    for values in raw.values():
        order = np.argsort(np.argsort(values, kind="stable"), kind="stable")
        ranks.append(order / max(len(values) - 1, 1) - 0.5)
    ensemble = np.mean(ranks, axis=0)
    return {
        "RIDGE": (ridge, np.ones_like(ridge)),
        "LOGISTIC": (logistic, np.ones_like(logistic)),
        "BOOSTED_STUMPS": (boost, np.ones_like(boost)),
        "QUANTILE": (q50, uncertainty),
        "ENSEMBLE": (ensemble, uncertainty),
    }


def construct_weights(score: np.ndarray, vol: np.ndarray, eligible: np.ndarray,
                      uncertainty: np.ndarray, config: Config) -> np.ndarray:
    w = np.zeros_like(score)
    good = eligible & np.isfinite(score) & np.isfinite(vol) & (vol > 0)
    ids = np.flatnonzero(good)
    if len(ids) < 2 * config.legs:
        return w
    ordered = ids[np.argsort(score[ids], kind="stable")]
    shorts, longs = ordered[:config.legs], ordered[-config.legs:]
    for chosen, sign in ((longs, 1.0), (shorts, -1.0)):
        raw = 1 / vol[chosen]
        raw /= np.maximum(uncertainty[chosen], 1e-4)
        if np.isfinite(raw).all() and raw.sum() > 0:
            w[chosen] = sign * config.gross * 0.5 * raw / raw.sum()
    return w


def economic_metrics(net: np.ndarray, gross: np.ndarray, turnover: np.ndarray,
                     symbol_pnl: np.ndarray) -> dict[str, float | int | bool | None]:
    good = np.isfinite(net)
    x, g, t = net[good], gross[good], turnover[good]
    if len(x) == 0:
        return {"days": 0}
    equity = np.cumprod(np.maximum(1 + x, 1e-12))
    peak = np.maximum.accumulate(equity)
    half = len(x) // 2
    tail_n = max(1, int(np.ceil(0.05 * len(x))))
    top = float(np.max(np.abs(symbol_pnl)) / np.sum(np.abs(symbol_pnl))) \
        if np.sum(np.abs(symbol_pnl)) else 1.0
    return {
        "days": int(len(x)),
        "net_annual_pct": float(np.mean(x) * 365 * 100),
        "gross_annual_pct": float(np.mean(g) * 365 * 100),
        "geometric_annual_pct": float((np.exp(np.mean(np.log(np.maximum(1 + x, 1e-12))) * 365) - 1) * 100),
        "sharpe": float(np.mean(x) / np.std(x) * np.sqrt(365)) if np.std(x) else None,
        "max_dd_pct": float(np.max(1 - equity / peak) * 100),
        "es95_daily_pct": float(np.mean(np.sort(x)[:tail_n]) * 100),
        "worst_day_pct": float(np.min(x) * 100),
        "turnover_per_day": float(np.mean(t)),
        "transaction_cost_annual_pct": float(np.mean(t) * 21e-4 * 365 * 100),
        "first_half_annual_pct": float(np.mean(x[:half]) * 365 * 100),
        "second_half_annual_pct": float(np.mean(x[half:]) * 365 * 100),
        "top_symbol_share": top,
        "ruined_50pct": bool(np.min(equity) <= 0.5),
    }


def block_ruin_probability(x: np.ndarray, seed: int, paths: int = 2000,
                           block: int = 20) -> float:
    x = np.asarray(x)[np.isfinite(x)]
    if not len(x):
        return 1.0
    rng = np.random.default_rng(seed)
    ruined = 0
    for _ in range(paths):
        sample = []
        while len(sample) < len(x):
            start = int(rng.integers(0, max(1, len(x) - block + 1)))
            sample.extend(x[start:start + block])
        equity = np.cumprod(np.maximum(1 + np.asarray(sample[:len(x)]), 1e-12))
        ruined += bool(np.min(equity) <= 0.5)
    return ruined / paths


def walk_forward(data: dict[str, np.ndarray], config: Config) -> dict[str, dict]:
    f, y = data["features"], data["target"]
    d_count, n_count, p_count = f.shape
    model_names = ("RIDGE", "LOGISTIC", "BOOSTED_STUMPS", "QUANTILE", "ENSEMBLE")
    series = {m: {"net": np.full(d_count, np.nan), "gross": np.full(d_count, np.nan),
                  "turn": np.full(d_count, np.nan), "sym": np.zeros(n_count), "windows": []}
              for m in model_names}

    for start in range(config.min_train + config.purge, d_count - 2, config.test_days):
        stop = min(start + config.test_days, d_count - 2)
        train_stop = start - config.purge
        train_start = max(60, train_stop - config.max_train)
        train_mask = data["eligible"][train_start:train_stop] & np.isfinite(y[train_start:train_stop])
        train_x = f[train_start:train_stop][train_mask]
        train_y = y[train_start:train_stop][train_mask]
        finite = np.isfinite(train_x).all(axis=1) & np.isfinite(train_y)
        train_x, train_y = train_x[finite], train_y[finite]
        if len(train_y) < 1000:
            continue
        test_x = f[start:stop].reshape(-1, p_count)
        valid_x = np.isfinite(test_x).all(axis=1)
        predictions = {m: (np.full(len(test_x), np.nan), np.ones(len(test_x))) for m in model_names}
        fitted = fit_predict_models(train_x, train_y, test_x[valid_x])
        for m in model_names:
            predictions[m][0][valid_x] = fitted[m][0]
            predictions[m][1][valid_x] = fitted[m][1]

        for m in model_names:
            score = predictions[m][0].reshape(stop - start, n_count)
            unc = predictions[m][1].reshape(stop - start, n_count)
            previous = np.zeros(n_count)
            window_net = []
            for local, d in enumerate(range(start, stop)):
                if local % config.rebalance == 0:
                    current = construct_weights(score[local], data["vol20"][d],
                                                data["eligible"][d], unc[local], config)
                    turn = float(np.sum(np.abs(current - previous)))
                    previous = current
                else:
                    turn = 0.0
                    current = previous
                r = data["next_open_return"][d]
                valid = np.isfinite(r) & (current != 0)
                price = float(np.sum(current[valid] * r[valid]))
                fund_day = min(d + 1, d_count - 1)
                fund = data["funding"][fund_day]
                funding_pnl = float(-np.sum(current[np.isfinite(fund)] * fund[np.isfinite(fund)]))
                gross = price + funding_pnl
                net = gross - turn * config.cost_one_way
                series[m]["gross"][d], series[m]["net"][d], series[m]["turn"][d] = gross, net, turn
                series[m]["sym"][valid] += current[valid] * r[valid]
                window_net.append(net)
            series[m]["windows"].append({
                "start_day_ms": int(data["day_ms"][start]), "end_day_ms": int(data["day_ms"][stop - 1]),
                "train_samples": int(len(train_y)), "net_annual_pct": float(np.mean(window_net) * 365 * 100),
            })

    out = {}
    for m, s in series.items():
        metrics = economic_metrics(s["net"], s["gross"], s["turn"], s["sym"])
        metrics["bootstrap_ruin_probability"] = block_ruin_probability(s["net"], config.seed)
        metrics["windows"] = s["windows"]
        metrics["all_windows_positive"] = bool(s["windows"] and all(w["net_annual_pct"] > 0 for w in s["windows"]))
        metrics["_net"] = s["net"]
        out[m] = metrics
    return out


def meta_features(data: dict[str, np.ndarray]) -> np.ndarray:
    """Aggregate the shared causal panel into a daily state vector."""
    f, eligible = data["features"], data["eligible"]
    d_count, _, p_count = f.shape
    out = np.full((d_count, 2 * p_count + 1), np.nan)
    for d in range(d_count):
        good = eligible[d] & np.isfinite(f[d]).all(axis=1)
        if good.sum() < 10:
            continue
        out[d, :p_count] = np.median(f[d, good], axis=0)
        out[d, p_count:2 * p_count] = np.std(f[d, good], axis=0)
        out[d, -1] = float(good.mean())
    return out


def meta_schedules(data: dict[str, np.ndarray], base_daily: np.ndarray,
                   config: Config) -> tuple[dict[str, np.ndarray], list[dict]]:
    """Fit frozen meta-models and emit causal gross multipliers."""
    x = meta_features(data)
    d_count = len(x)
    y = np.full(d_count, np.nan)
    for d in range(d_count - config.horizon - 1):
        block = base_daily[d + 1:d + 1 + config.horizon]
        if np.isfinite(block).all():
            y[d] = float(np.sum(block))
    names = ("RIDGE_META", "LOGISTIC_META", "BOOSTED_META", "ENSEMBLE_META")
    schedules = {name: np.zeros(d_count) for name in names}
    windows = []
    for start in range(config.min_train + config.purge, d_count - 2, config.test_days):
        stop = min(start + config.test_days, d_count - 2)
        train_stop = start - config.purge
        train_start = max(60, train_stop - config.max_train)
        good = np.isfinite(x[train_start:train_stop]).all(axis=1) & np.isfinite(y[train_start:train_stop])
        xt, yt = x[train_start:train_stop][good], y[train_start:train_stop][good]
        test_good = np.isfinite(x[start:stop]).all(axis=1)
        if len(yt) < 250:
            continue
        xs, mu, sd = _standardise_fit(xt)
        xv = (x[start:stop][test_good] - mu) / sd
        target_sd = max(float(np.std(yt)), 1e-6)
        ri, rc = _ridge_fit(xs, yt)
        ridge_z = (ri + xv @ rc) / target_sd
        li, lc = _logistic_fit(xs, (yt > 0).astype(float))
        prob = 1 / (1 + np.exp(-np.clip(li + xv @ lc, -30, 30)))
        logistic_z = 2 * (prob - 0.5)
        boost_z = _boost_predict(xv, _boost_fit(xs, yt)) / target_sd
        z_by_name = {"RIDGE_META": ridge_z, "LOGISTIC_META": logistic_z,
                     "BOOSTED_META": boost_z}
        for name, z in z_by_name.items():
            action = np.where(z < 0, 0.5, np.where(z > 0.25, 1.5, 1.0))
            schedules[name][start:stop][test_good] = action
        components = np.stack((ridge_z, logistic_z, boost_z))
        ensemble_action = np.where(np.all(components < 0, axis=0), 0.5,
                                   np.where(np.all(components > 0.25, axis=0), 1.5, 1.0))
        schedules["ENSEMBLE_META"][start:stop][test_good] = ensemble_action
        windows.append({"start": start, "stop": stop, "train_observations": int(len(yt)),
                        "start_day_ms": int(data["day_ms"][start]),
                        "end_day_ms": int(data["day_ms"][stop - 1])})
    return schedules, windows


def regime_observations(data: dict[str, np.ndarray]) -> np.ndarray:
    """Six low-dimensional market observations from the shared causal features."""
    f, eligible = data["features"], data["eligible"]
    indices = (0, 4, 15, 14, 7, 9)
    out = np.full((len(f), len(indices)), np.nan)
    for d in range(len(f)):
        good = eligible[d]
        if good.sum() < 10:
            continue
        for k, j in enumerate(indices):
            values = f[d, good, j]
            values = values[np.isfinite(values)]
            if len(values) >= 10:
                out[d, k] = float(np.median(values))
    return out


def _emission(x: np.ndarray, means: np.ndarray, variances: np.ndarray) -> np.ndarray:
    diff = x[:, None, :] - means[None, :, :]
    logp = -0.5 * np.sum(np.log(2 * np.pi * variances)[None, :, :] +
                         diff * diff / variances[None, :, :], axis=2)
    logp -= np.max(logp, axis=1, keepdims=True)
    return np.exp(logp)


def _forward(emission: np.ndarray, transition: np.ndarray,
             initial: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    n, states = emission.shape
    alpha = np.zeros((n, states)); scale = np.ones(n)
    alpha[0] = initial * emission[0]
    scale[0] = max(float(alpha[0].sum()), 1e-300); alpha[0] /= scale[0]
    for t in range(1, n):
        alpha[t] = (alpha[t - 1] @ transition) * emission[t]
        scale[t] = max(float(alpha[t].sum()), 1e-300); alpha[t] /= scale[t]
    return alpha, scale


def hmm_fit(x: np.ndarray, iterations: int = 50) -> dict[str, np.ndarray]:
    """Deterministic two-state diagonal Gaussian HMM."""
    xs, mu, sd = _standardise_fit(x)
    split = xs[:, 1] <= np.median(xs[:, 1])
    means = np.stack((np.mean(xs[split], axis=0), np.mean(xs[~split], axis=0)))
    variances = np.stack((np.var(xs[split], axis=0), np.var(xs[~split], axis=0)))
    variances = np.maximum(variances, 1e-4)
    transition = np.array([[0.95, 0.05], [0.05, 0.95]])
    initial = np.array([0.5, 0.5])
    for _ in range(iterations):
        emission = _emission(xs, means, variances)
        alpha, scale = _forward(emission, transition, initial)
        beta = np.ones_like(alpha)
        for t in range(len(xs) - 2, -1, -1):
            beta[t] = transition @ (emission[t + 1] * beta[t + 1])
            beta[t] /= max(float(beta[t].sum()), 1e-300)
        gamma = alpha * beta
        gamma /= np.maximum(gamma.sum(axis=1, keepdims=True), 1e-300)
        xi_sum = np.full((2, 2), 1e-3)
        for t in range(len(xs) - 1):
            xi = alpha[t, :, None] * transition * (emission[t + 1] * beta[t + 1])[None, :]
            xi_sum += xi / max(float(xi.sum()), 1e-300)
        transition = xi_sum / xi_sum.sum(axis=1, keepdims=True)
        initial = gamma[0]
        weight = gamma.sum(axis=0)
        means = (gamma.T @ xs) / weight[:, None]
        for s in range(2):
            variances[s] = np.sum(gamma[:, s, None] * (xs - means[s]) ** 2, axis=0) / weight[s]
        variances = np.maximum(variances, 1e-4)
    filtered, _ = _forward(_emission(xs, means, variances), transition, initial)
    return {"mu": mu, "sd": sd, "means": means, "variances": variances,
            "transition": transition, "initial": initial, "filtered": filtered}


def hmm_filter(model: dict[str, np.ndarray], x: np.ndarray) -> np.ndarray:
    xs = (x - model["mu"]) / model["sd"]
    emission = _emission(xs, model["means"], model["variances"])
    initial = model["filtered"][-1] @ model["transition"]
    filtered, _ = _forward(emission, model["transition"], initial)
    return filtered


def hidden_regime_schedule(data: dict[str, np.ndarray], base_daily: np.ndarray,
                           config: Config) -> tuple[np.ndarray, list[dict]]:
    observations = regime_observations(data)
    y = np.full(len(base_daily), np.nan)
    for d in range(len(y) - config.horizon - 1):
        block = base_daily[d + 1:d + 1 + config.horizon]
        if np.isfinite(block).all():
            y[d] = float(np.sum(block))
    schedule = np.zeros(len(y)); windows = []
    for start in range(config.min_train + config.purge, len(y) - 2, config.test_days):
        stop = min(start + config.test_days, len(y) - 2)
        train_stop = start - config.purge
        train_start = max(60, train_stop - config.max_train)
        good = np.isfinite(observations[train_start:train_stop]).all(axis=1)
        xtrain = observations[train_start:train_stop][good]
        ytrain = y[train_start:train_stop][good]
        resolved = np.isfinite(ytrain)
        if resolved.sum() < 400 or not np.isfinite(observations[start:stop]).all(axis=1).any():
            continue
        model = hmm_fit(xtrain)
        gamma = model["filtered"][resolved]
        yr = ytrain[resolved]
        effective = gamma.sum(axis=0)
        state_utility = (gamma.T @ yr) / np.maximum(effective, 1e-12)
        test_good = np.isfinite(observations[start:stop]).all(axis=1)
        probs = hmm_filter(model, observations[start:stop][test_good])
        expected = probs @ state_utility
        action = np.where((expected > 0) & np.all(effective >= 100), 1.0, 0.0)
        schedule[start:stop][test_good] = action
        windows.append({"start": start, "stop": stop, "start_day_ms": int(data["day_ms"][start]),
                        "end_day_ms": int(data["day_ms"][stop - 1]),
                        "effective_state_observations": effective.tolist(),
                        "state_utility": state_utility.tolist()})
    return schedule, windows


def load_panel(path: Path) -> dict[str, np.ndarray]:
    z = np.load(path, allow_pickle=True)
    return {name: z[name] for name in z.files}
