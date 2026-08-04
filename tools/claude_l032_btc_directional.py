"""Lineage-032: a directional BTC book, benchmarked against the thing that makes it honest.

BTC went from roughly $7k to $94k across 2020-2024. Any long-biased timing rule looks
excellent in that sample, so the benchmark is NOT Lineage-028's 9.44% -- it is buy and
hold the perpetual, funding drag included, scaled down to the same bootstrap drawdown
budget. Comparing anything else would be self-serving.

Three variants of one architecture, declared before measurement:

  V1  multi-horizon expectancy, long only (short exposure clipped to zero)
  V2  multi-horizon expectancy, long and short
  V3  V2 with the cost deadband, so the book is flat when the predicted per-day edge
      does not clear its own round-trip cost

Everything is compared at the risk-honest exposure: the largest declared mean absolute
exposure whose stationary-block-bootstrap p95 five-year drawdown fits inside 10%. Both
benchmarks are scaled the same way, so the comparison is of skill and not of leverage.

Reads only TRAIN. No sealed split, no credentials, no network.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import claude_l021_independent_replay as rep  # noqa: E402
from claude_btc_sensors import FAMILY_OF, FEATURES, HORIZONS  # noqa: E402
from claude_l029_dispersion_conditional_overlay import (  # noqa: E402
    BLOCK_DAYS, DRAWDOWN_BUDGET, N_BOOT, SEED, bootstrap_p95_drawdown,
)

BTC_FEATURES = REPO / "data" / "derived" / "btc_sensors" / "btc_features.npz"
OUT = REPO / "artifacts" / "results" / "m03_lineage_032_btc_directional.json"

SYMBOL = "BTCUSDT"
CAPITAL = 100_000.0
N_SLICES = rep.N_SLICES
PARTICIPATION_CAP = rep.HARD_PARTICIPATION_PER_SLICE
WALK_FORWARD_SPLIT = np.datetime64("2023-01-01")

# --- fixed before any number was computed ------------------------------------------
REFIT_EVERY = 21
MIN_TRAIN_DAYS = 504
RIDGE_GRID = [10.0, 30.0, 100.0, 300.0, 1000.0, 3000.0]
INNER_VALIDATION_FRACTION = 0.25
# Extended DOWNWARD after the first run, because at the originally declared floor of
# 0.10 no book at all fitted the 10% drawdown budget -- not even buy and hold -- which
# left the primary metric undefined for four of five books rather than favouring any of
# them. A single instrument at BTC's volatility simply operates at lower exposure than a
# forty-name dollar-neutral book. The extension is applied symmetrically to benchmarks
# and variants and cannot advantage either, since every book is rescaled by the same rule.
EXPOSURE_LADDER = [0.02, 0.04, 0.06, 0.08, 0.10, 0.15, 0.20, 0.30]
VOL_FLOOR = 0.20
TREND_MA_DAYS = 100
CALIBRATION_DECILES = 10


# ------------------------------------------------------------------ the engine
def replay(close, exec_open, exec_qv, f_before, f_during, f_after, exposure,
           capital=CAPITAL, costs=None, funding_on=True):
    """Single-instrument signed-exposure replay on the validated 00:30 sixteen-slice grid.

    Deliberately NOT the cross-sectional engine with n_sym=1: a directional book has no
    legs, no dollar neutrality and no rank, and forcing it through that machinery would
    hide the one thing that matters here, which is that funding is paid on a net long.
    """
    costs = costs or dict(rep.BASELINE_COSTS)
    fee, spread = costs["fee_bps"] / 1e4, costs["half_spread_bps"] / 1e4
    slip, impact_coeff = costs["slippage_bps"] / 1e4, costs["impact_coefficient"]
    n = close.shape[0]

    position = 0.0
    daily = np.zeros(n)
    d_price, d_cost, d_fund = np.zeros(n), np.zeros(n), np.zeros(n)
    exposure_used = np.zeros(n)
    traded_notional = 0.0
    trades = 0
    partial_slices = 0
    max_participation = 0.0

    for t in range(1, n):
        px_now, px_prev = close[t], close[t - 1]
        pnl_price = pnl_cost = pnl_fund = 0.0

        if funding_on and position != 0.0:
            # Engine convention: f is signed cash per unit held, so a long paying
            # funding shows up as negative. Applied before execution on the carry.
            pnl_fund += position * f_before[t]

        target_exposure = exposure[t] if np.isfinite(exposure[t]) else 0.0
        px0 = exec_open[t, 0]
        if not np.isfinite(px0) or px0 <= 0 or not np.isfinite(px_now) or not np.isfinite(px_prev):
            daily[t] = pnl_fund
            d_fund[t] = pnl_fund
            exposure_used[t] = position * (px_prev if np.isfinite(px_prev) else 0.0) / capital
            continue

        target_units = target_exposure * capital / px0
        remaining = target_units - position
        if abs(remaining) * px0 > 1e-9:
            trades += 1
        carried = position

        for s in range(N_SLICES):
            if abs(remaining) <= 1e-12:
                break
            px, qv = exec_open[t, s], exec_qv[t, s]
            if not np.isfinite(px) or px <= 0 or not np.isfinite(qv) or qv <= 0:
                continue
            request = remaining / (N_SLICES - s)
            cap_qty = PARTICIPATION_CAP * qv / px
            fill = np.sign(request) * min(abs(request), cap_qty)
            if fill == 0.0:
                continue
            if abs(request) > cap_qty:
                partial_slices += 1
            notional = abs(fill) * px
            participation = notional / qv
            max_participation = max(max_participation, participation)
            pnl_cost += notional * (fee + spread + slip + impact_coeff * participation)
            pnl_price += fill * (px_now - px)
            traded_notional += notional
            position += fill
            remaining = target_units - position
            if funding_on and f_during[t, s] != 0.0:
                pnl_fund += position * f_during[t, s]

        pnl_price += carried * (px_now - px_prev)
        if funding_on and position != 0.0:
            pnl_fund += position * f_after[t]

        d_price[t], d_cost[t], d_fund[t] = pnl_price, pnl_cost, pnl_fund
        daily[t] = pnl_price - pnl_cost + pnl_fund
        exposure_used[t] = position * px_now / capital

    return {"daily_pnl": daily, "price_pnl": d_price, "cost_pnl": d_cost,
            "funding_pnl": d_fund, "exposure": exposure_used,
            "traded_notional": traded_notional, "trades": trades,
            "partial_slices": partial_slices, "max_participation": max_participation}


def metrics(pnl, capital=CAPITAL):
    years = len(pnl) / rep.ANNUALIZATION_DAYS
    total = float(pnl.sum())
    eq = np.cumsum(pnl)
    peak = np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]
    sd = float(np.std(pnl, ddof=1)) if len(pnl) > 1 else 0.0
    pos, neg = float(pnl[pnl > 0].sum()), float(-pnl[pnl < 0].sum())
    return {"annualized_return": total / capital / years if years else 0.0,
            "total_pnl": total,
            "daily_sharpe": float(np.mean(pnl) / sd * np.sqrt(rep.ANNUALIZATION_DAYS)) if sd else 0.0,
            "daily_profit_factor": pos / neg if neg > 0 else float("inf"),
            "max_drawdown_fraction": float(np.max(peak - eq)) / capital if len(eq) else 0.0,
            "scored_days": int(len(pnl))}


def beta_alpha(pnl, btc_ret, capital=CAPITAL):
    """Regress daily PnL on BTC's daily return times capital. Alpha is what is left."""
    ok = np.isfinite(pnl) & np.isfinite(btc_ret)
    y, x = pnl[ok], btc_ret[ok] * capital
    if y.size < 60 or x.std() < 1e-12:
        return {"n": int(y.size)}
    X = np.column_stack([np.ones_like(x), x])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ coef
    dof = max(y.size - 2, 1)
    s2 = float(resid @ resid) / dof
    cov = s2 * np.linalg.inv(X.T @ X)
    ss_tot = float(((y - y.mean()) ** 2).sum())
    return {"n": int(y.size), "alpha_dollars_per_day": float(coef[0]),
            "alpha_annualized_fraction": float(coef[0] * rep.ANNUALIZATION_DAYS / capital),
            "alpha_t_stat": float(coef[0] / np.sqrt(cov[0, 0])) if cov[0, 0] > 0 else 0.0,
            "beta_to_btc": float(coef[1]),
            "beta_t_stat": float(coef[1] / np.sqrt(cov[1, 1])) if cov[1, 1] > 0 else 0.0,
            "r_squared": float(1.0 - (resid @ resid) / ss_tot) if ss_tot > 0 else 0.0}


# ------------------------------------------------------------------ the model
def ridge(X, y, alpha):
    return np.linalg.solve(X.T @ X + alpha * np.eye(X.shape[1]), X.T @ y)


def pick_alpha(X, y, order):
    idx = np.unique(order)
    cut = idx[int(len(idx) * (1.0 - INNER_VALIDATION_FRACTION))]
    tr, va = order < cut, order >= cut
    if tr.sum() < 200 or va.sum() < 50:
        return RIDGE_GRID[len(RIDGE_GRID) // 2]
    best, best_score = RIDGE_GRID[0], -np.inf
    for a in RIDGE_GRID:
        p = X[va] @ ridge(X[tr], y[tr], a)
        if p.std() < 1e-12:
            continue
        score = float(np.corrcoef(p, y[va])[0, 1])
        if score > best_score:
            best, best_score = a, score
    return best


def fit_multi_horizon(X, targets, rv21):
    """Walk-forward ridge per horizon, aggregated into a per-day expected return."""
    n = X.shape[0]
    mu_h = {h: np.full(n, np.nan) for h in HORIZONS}
    betas = {h: [] for h in HORIZONS}
    for h in HORIZONS:
        y_raw = targets[f"fwd_{h}"]
        # Standardise the target by trailing volatility so the fit is not dominated by
        # high-volatility episodes; the prediction is rescaled back before use.
        scale = np.where(np.isfinite(rv21) & (rv21 > VOL_FLOOR), rv21, np.nan) * np.sqrt(h / 365.25)
        y = y_raw / scale
        usable = np.isfinite(y) & np.isfinite(X).all(axis=1)
        for start in range(MIN_TRAIN_DAYS, n, REFIT_EVERY):
            cut = start - h
            rows = np.nonzero(usable[:cut])[0]
            if rows.size < 300:
                continue
            a = pick_alpha(X[rows], y[rows], rows)
            b = ridge(X[rows], y[rows], a)
            betas[h].append(b)
            stop = min(start + REFIT_EVERY, n)
            block = np.arange(start, stop)
            live = block[np.isfinite(X[block]).all(axis=1) & np.isfinite(scale[block])]
            mu_h[h][live] = (X[live] @ b) * scale[live]
    stacked = np.vstack([mu_h[h] / h for h in HORIZONS])
    with np.errstate(invalid="ignore"):
        mu_daily = np.nanmean(stacked, axis=0)
    return {"mu_h": mu_h, "mu_daily": mu_daily,
            "betas": {h: np.array(v) for h, v in betas.items()}}


def calibration(mu, realized):
    ok = np.isfinite(mu) & np.isfinite(realized)
    if ok.sum() < 200:
        return {"n": int(ok.sum())}
    m, r = mu[ok], realized[ok]
    edges = np.quantile(m, np.linspace(0, 1, CALIBRATION_DECILES + 1))
    rows = []
    for i in range(CALIBRATION_DECILES):
        sel = (m >= edges[i]) & (m <= edges[i + 1] if i == CALIBRATION_DECILES - 1 else m < edges[i + 1])
        if sel.sum() >= 10:
            rows.append({"decile": i + 1, "mean_predicted": float(m[sel].mean()),
                         "mean_realized": float(r[sel].mean()), "n": int(sel.sum())})
    pred = np.array([x["mean_predicted"] for x in rows])
    real = np.array([x["mean_realized"] for x in rows])
    slope = float(np.polyfit(pred, real, 1)[0]) if len(rows) >= 3 else float("nan")
    mono = float(np.corrcoef(np.arange(len(rows)), real)[0, 1]) if len(rows) >= 3 else float("nan")
    return {"deciles": rows, "slope_realized_on_predicted": slope,
            "monotonicity_rank_correlation": mono,
            "top_minus_bottom_decile_realized": float(real[-1] - real[0]) if len(rows) >= 3 else float("nan")}


def scaled_exposure(raw, target_mean_abs):
    """Scale a raw exposure signal so its realised mean absolute value hits the target."""
    live = np.isfinite(raw) & (np.abs(raw) > 0)
    if not live.any():
        return np.zeros_like(raw)
    current = float(np.abs(raw[live]).mean())
    if current <= 1e-12:
        return np.zeros_like(raw)
    out = np.where(np.isfinite(raw), raw * (target_mean_abs / current), 0.0)
    return np.clip(out, -1.0, 1.0)


def main() -> None:
    z = np.load(BTC_FEATURES, allow_pickle=True)
    day_ms = z["day_ms"]
    X = z[f"{SYMBOL}__features"]
    targets = {f"fwd_{h}": z[f"{SYMBOL}__target_fwd_{h}"] for h in HORIZONS}
    rv21_z = z[f"{SYMBOL}__rv"]

    panel = rep.load_panel()
    symbols = [str(s) for s in panel["symbols"]]
    j = symbols.index(SYMBOL)
    assert (panel["day_ms"] == day_ms).all(), "feature and execution panels must align"
    close = panel["close"][:, j]
    exec_open = panel["execution_open"][:, j, :]
    exec_qv = panel["execution_quote_volume"][:, j, :]
    f_before = panel["funding_before"][:, j]
    f_during = panel["funding_during"][:, j, :]
    f_after = panel["funding_after"][:, j]

    n = close.shape[0]
    with np.errstate(invalid="ignore", divide="ignore"):
        btc_ret = close / np.roll(close, 1) - 1.0
    btc_ret[0] = np.nan

    # Trailing realised annualised volatility, causal, as the risk forecast.
    rv21 = np.full(n, np.nan)
    for t in range(22, n):
        seg = z[f"{SYMBOL}__rv"][t - 21:t]
        seg = seg[np.isfinite(seg)]
        if seg.size >= 10:
            rv21[t] = float(np.sqrt(max(seg.mean(), 0.0) * rep.ANNUALIZATION_DAYS))

    print(f"BTC features {X.shape}, close days {int(np.isfinite(close).sum())}")
    fit = fit_multi_horizon(X, targets, rv21)
    mu = fit["mu_daily"]

    # Direct test of what was actually fitted: does mu_h predict fwd_h? The blended
    # per-day forecast is a derived object, so its calibration alone cannot tell whether
    # the underlying horizon models have any signal.
    per_horizon = {}
    dates_all = day_ms.astype("datetime64[ms]").astype("datetime64[D]")
    for h in HORIZONS:
        pred, real = fit["mu_h"][h], targets[f"fwd_{h}"]
        ok = np.isfinite(pred) & np.isfinite(real)
        row = {"n": int(ok.sum())}
        if ok.sum() > 60 and pred[ok].std() > 0 and real[ok].std() > 0:
            ic = float(np.corrcoef(pred[ok], real[ok])[0, 1])
            # Overlapping h-day targets inflate the naive t-statistic; deflate by sqrt(h).
            row["ic"] = ic
            row["t_stat_overlap_adjusted"] = float(ic * np.sqrt(ok.sum() / h))
            row["sign_agreement"] = float((np.sign(pred[ok]) == np.sign(real[ok])).mean())
            early = ok & (dates_all < WALK_FORWARD_SPLIT)
            late = ok & (dates_all >= WALK_FORWARD_SPLIT)
            for lab, m in (("ic_2020_22", early), ("ic_2023_24", late)):
                row[lab] = (float(np.corrcoef(pred[m], real[m])[0, 1])
                            if m.sum() > 60 and pred[m].std() > 0 and real[m].std() > 0 else None)
        per_horizon[h] = row
    print("\nper-horizon IC of the fitted model (the direct test of signal):")
    for h, r in per_horizon.items():
        if "ic" in r:
            print(f"  h={h:2d}  IC {r['ic']:+.4f}  t {r['t_stat_overlap_adjusted']:+.2f}  "
                  f"sign {r['sign_agreement']:.3f}  early {r['ic_2020_22']:+.4f}  "
                  f"late {r['ic_2023_24']:+.4f}")
    predicted_days = int(np.isfinite(mu).sum())
    print(f"walk-forward complete: {predicted_days} predicted days, "
          f"{sum(len(v) for v in fit['betas'].values())} refits across {len(HORIZONS)} horizons")

    # Round-trip cost per day, used for the deadband. BTC's measured half-spread is
    # 0.019 bp; the charged 1.0 bp is kept for comparability with every prior lineage.
    c = rep.BASELINE_COSTS
    round_trip = 2.0 * (c["fee_bps"] + c["half_spread_bps"] + c["slippage_bps"]) / 1e4
    expected_hold = float(np.mean(HORIZONS))
    deadband = round_trip / expected_hold
    print(f"round-trip cost {round_trip*1e4:.1f} bp, deadband {deadband*1e4:.2f} bp/day")

    sigma2 = np.where(np.isfinite(rv21) & (rv21 > VOL_FLOOR), rv21 ** 2, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        raw = mu / sigma2
    raw = np.where(np.isfinite(raw), raw, 0.0)

    variants = {
        "V1_LONG_ONLY": np.where(raw > 0, raw, 0.0),
        "V2_LONG_SHORT": raw.copy(),
        "V3_LONG_SHORT_COST_DEADBAND": np.where(np.abs(mu) > deadband, raw, 0.0),
    }

    first = int(np.argmax(np.isfinite(mu)))
    scored = slice(first, n)
    print(f"common window from {day_ms[first].astype('datetime64[ms]').astype('datetime64[D]')}")

    trend = np.zeros(n)
    for t in range(TREND_MA_DAYS + 1, n):
        seg = close[t - TREND_MA_DAYS:t]
        seg = seg[np.isfinite(seg)]
        if seg.size >= TREND_MA_DAYS // 2 and np.isfinite(close[t - 1]):
            trend[t] = 1.0 if close[t - 1] > seg.mean() else 0.0

    benchmarks = {"BUY_AND_HOLD_PERP": np.ones(n), "TREND_LONG_FLAT": trend}

    rng = np.random.default_rng(SEED)
    dates = day_ms.astype("datetime64[ms]").astype("datetime64[D]")

    def evaluate(name, signal, is_benchmark):
        ladder = []
        for target in EXPOSURE_LADDER:
            exp = scaled_exposure(signal, target) if not is_benchmark else signal * target
            r = replay(close, exec_open, exec_qv, f_before, f_during, f_after, exp)
            pnl = r["daily_pnl"][scored]
            boot = bootstrap_p95_drawdown(pnl, CAPITAL, rng)
            m = metrics(pnl)
            ladder.append({"target_mean_abs_exposure": target,
                           "realised_mean_abs_exposure": float(np.abs(r["exposure"][scored]).mean()),
                           **m, **boot,
                           "within_budget_at_p95": bool(boot["boot_p95"] <= DRAWDOWN_BUDGET),
                           "turnover": r["traded_notional"], "trades": r["trades"],
                           "funding_pnl": float(r["funding_pnl"][scored].sum())})
        inside = [row for row in ladder if row["within_budget_at_p95"]]
        entry = {"ladder": ladder, "is_benchmark": is_benchmark}
        if not inside:
            entry["operating_point"] = None
            print(f"  {name:30s} no exposure on the ladder fits the drawdown budget")
            return entry
        best = max(inside, key=lambda r: r["target_mean_abs_exposure"])
        target = best["target_mean_abs_exposure"]
        exp = scaled_exposure(signal, target) if not is_benchmark else signal * target
        r = replay(close, exec_open, exec_qv, f_before, f_during, f_after, exp)
        pnl = r["daily_pnl"][scored]
        early = dates[scored] < WALK_FORWARD_SPLIT
        entry["operating_point"] = {
            **best,
            "beta_alpha": beta_alpha(pnl, btc_ret[scored]),
            "windows": {"in_2020_22": metrics(pnl[early]), "out_2023_24": metrics(pnl[~early])},
            "long_days": int((r["exposure"][scored] > 1e-9).sum()),
            "short_days": int((r["exposure"][scored] < -1e-9).sum()),
            "flat_days": int((np.abs(r["exposure"][scored]) <= 1e-9).sum()),
            "long_pnl": float(pnl[r["exposure"][scored] > 1e-9].sum()),
            "short_pnl": float(pnl[r["exposure"][scored] < -1e-9].sum()),
        }
        op = entry["operating_point"]
        ba = op["beta_alpha"]
        print(f"  {name:30s} exp {target:.2f} -> ann {op['annualized_return']*100:6.2f}%  "
              f"sharpe {op['daily_sharpe']:5.3f}  p95DD {op['boot_p95']*100:5.2f}%  "
              f"beta {ba.get('beta_to_btc', float('nan')):+.3f}  "
              f"alpha {ba.get('alpha_annualized_fraction', float('nan'))*100:+.2f}%/yr "
              f"(t {ba.get('alpha_t_stat', float('nan')):+.2f})")
        print(f"  {'':30s} early {op['windows']['in_2020_22']['annualized_return']*100:6.2f}%  "
              f"late {op['windows']['out_2023_24']['annualized_return']*100:6.2f}%  "
              f"long/short/flat {op['long_days']}/{op['short_days']}/{op['flat_days']}  "
              f"funding ${op['funding_pnl']:,.0f}")
        return entry

    print("\n=== benchmarks ===")
    bench_results = {k: evaluate(k, v, True) for k, v in benchmarks.items()}
    print("\n=== variants ===")
    var_results = {k: evaluate(k, v, False) for k, v in variants.items()}

    realized_next = np.full(n, np.nan)
    realized_next[:-1] = btc_ret[1:]
    calib = calibration(mu[scored], realized_next[scored])

    bh = bench_results["BUY_AND_HOLD_PERP"]["operating_point"]
    tr = bench_results["TREND_LONG_FLAT"]["operating_point"]
    verdicts = {}
    for name, entry in var_results.items():
        op = entry["operating_point"]
        if op is None:
            verdicts[name] = {"verdict": "NO_PASS", "reason": "no exposure fits the drawdown budget"}
            continue
        ba = op["beta_alpha"]
        checks = {
            "primary_beats_buy_and_hold": bool(bh and op["annualized_return"] > bh["annualized_return"]),
            "primary_beats_trend": bool(tr and op["annualized_return"] > tr["annualized_return"]),
            "confirmatory_A_alpha_t_ge_2": bool(ba.get("alpha_annualized_fraction", -1) > 0
                                                and ba.get("alpha_t_stat", 0) >= 2.0),
            "confirmatory_B_both_halves_beat_buy_and_hold": bool(
                bh and op["windows"]["in_2020_22"]["annualized_return"]
                > bh["windows"]["in_2020_22"]["annualized_return"]
                and op["windows"]["out_2023_24"]["annualized_return"]
                > bh["windows"]["out_2023_24"]["annualized_return"]),
            "confirmatory_C_calibration_positive": bool(calib.get("slope_realized_on_predicted", -1) > 0
                                                        and calib.get("monotonicity_rank_correlation", -1) > 0),
        }
        verdicts[name] = {"verdict": "PASS" if all(checks.values()) else "NO_PASS",
                          "checks": checks,
                          "failed": [k for k, v in checks.items() if not v]}

    imp = {}
    for h, arr in fit["betas"].items():
        if arr.size:
            imp[h] = {FEATURES[i]: {"mean_beta": float(arr[:, i].mean()),
                                    "sign_agreement": float(max((arr[:, i] > 0).mean(),
                                                                (arr[:, i] < 0).mean())),
                                    "family": FAMILY_OF[FEATURES[i]]}
                      for i in range(len(FEATURES))}
    h5 = imp.get(5, {})
    ranked = sorted(h5.items(), key=lambda kv: -abs(kv[1]["mean_beta"]))[:15]

    print(f"\ncalibration: slope {calib.get('slope_realized_on_predicted', float('nan')):+.4f}  "
          f"monotonicity {calib.get('monotonicity_rank_correlation', float('nan')):+.3f}  "
          f"top-bottom decile {calib.get('top_minus_bottom_decile_realized', float('nan'))*1e4:+.1f} bp")
    print("\ntop features at horizon 5:")
    for name, v in ranked:
        print(f"  {name:24s} {v['family']:24s} beta {v['mean_beta']:+.4f}  "
              f"sign {v['sign_agreement']:.2f}")
    print("\nverdicts:")
    for k, v in verdicts.items():
        print(f"  {k:30s} {v['verdict']}" + (f"  failed: {','.join(v['failed'])}" if v.get("failed") else ""))

    payload = {
        "lineage": "M03-LINEAGE-032-BTC-DIRECTIONAL-CONDITIONAL-DISTRIBUTION",
        "contract": "artifacts/freezes/m03_lineage_032_btc_directional_development_contract.json",
        "execution_universe": [SYMBOL],
        "information_universe_size": len(symbols),
        "cache_sha256": panel["cache_sha256"],
        "model": {"horizons": HORIZONS, "features": len(FEATURES), "refit_every": REFIT_EVERY,
                  "min_train_days": MIN_TRAIN_DAYS, "ridge_grid": RIDGE_GRID,
                  "predicted_days": predicted_days,
                  "leakage_rule": "a model used from day T learns only from days t <= T - h"},
        "costs": {"round_trip_bps": round_trip * 1e4, "deadband_bps_per_day": deadband * 1e4,
                  "charged": rep.BASELINE_COSTS,
                  "measured_on_venue": {"taker_bps": 4.0, "btc_half_spread_bps": 0.019}},
        "benchmarks": bench_results,
        "variants": var_results,
        "calibration": calib,
        "per_horizon_ic": per_horizon,
        "feature_importance_horizon_5": dict(ranked),
        "verdicts": verdicts,
        "bootstrap": {"block_days": BLOCK_DAYS, "resamples": N_BOOT, "seed": SEED},
        "lineage_028_independent_reference": {"annualized": 0.0924, "boot_p95_drawdown": 0.0901,
                                              "note": "market-neutral cross-sectional book, "
                                                      "reported for context only; not the bar"},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
