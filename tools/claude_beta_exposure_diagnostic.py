"""Is the Lineage-021 book market-neutral, or is part of its alpha disguised beta?

The book is dollar-neutral by construction -- four longs and four shorts at one
common notional -- but nothing in the contract makes it *beta*-neutral. In crypto
the cross-sectional beta spread is wide, and momentum winners during an advance
are typically high-beta alts while losers are laggards. If so the book carries a
standing net long exposure, and the yearly pattern would follow the market rather
than the signal:

    2020 $4,398 | 2021 $3,617 | 2022 $2,016 | 2023 $18,060 | 2024 $5,905

2022 was crypto's bear year and 2023 its recovery. That is what net long beta
looks like, and it would mean part of the measured edge is market exposure that
is not remunerated as alpha and is far cheaper to obtain directly.

Two independent tests:

  ex-post   regress daily strategy PnL on the daily market return
  ex-ante   compute the book's intended net beta from causal trailing betas

Measurement only. Nothing is fitted, selected or promoted. TRAIN only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import (
    ANNUALIZATION_DAYS,
    LEGS_PER_SIDE,
    LOOKBACK_DAYS,
    MINIMUM_ELIGIBLE_SYMBOLS,
    RISK_THRESHOLD_ANNUAL_VOL,
    Scenario,
    load_panel,
    market_volatility_series,
    run,
)

BETA_WINDOW = 90  # causal trailing window for symbol betas


def market_returns(panel: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Equal-weighted market portfolio in SIMPLE returns, plus per-symbol simple returns.

    The frozen overlay uses the cross-sectional median of daily *log* returns, which
    is correct for measuring dispersion but is not the return of any portfolio: its
    level is dominated by volatility drag, roughly -sigma^2/2 per asset per year, and
    these perps run above 100% annualised. Over 2021 that series sums to -1.575 while
    BTC returned +0.454 in logs. Regressing on it would estimate a beta against a drag
    artefact, so beta is measured against a genuinely tradeable equal-weighted book,
    with BTC as an independent second benchmark.
    """
    close = panel["close"]
    prev = np.roll(close, 1, axis=0)
    prev[0] = np.nan
    with np.errstate(invalid="ignore", divide="ignore"):
        simple = close / prev - 1.0
    eligible = panel["membership"] & np.isfinite(simple)
    with np.errstate(invalid="ignore"):
        ew = np.nanmean(np.where(eligible, simple, np.nan), axis=1)
    btc = simple[:, list(panel["symbols"]).index("BTCUSDT")]
    return np.nan_to_num(ew, nan=0.0), simple, np.nan_to_num(btc, nan=0.0)


def regress(y: np.ndarray, x: np.ndarray) -> dict:
    xc = x - x.mean()
    var = float((xc * xc).sum())
    if var <= 0:
        return {"beta": 0.0, "t": 0.0, "r2": 0.0, "alpha_daily": float(y.mean()), "resid": y - y.mean()}
    beta = float((xc * (y - y.mean())).sum() / var)
    alpha = float(y.mean() - beta * x.mean())
    resid = y - (alpha + beta * x)
    se = float(np.sqrt(resid.var(ddof=2) / var))
    return {
        "beta": beta,
        "t": beta / se if se > 0 else 0.0,
        "r2": 1.0 - float(resid.var(ddof=1) / y.var(ddof=1)),
        "alpha_daily": alpha,
        "resid": resid,
    }


def trailing_betas(simple: np.ndarray, mkt: np.ndarray) -> np.ndarray:
    """Causal beta of each symbol to the market over the prior BETA_WINDOW days."""
    n_days, n_sym = simple.shape
    betas = np.full((n_days, n_sym), np.nan)
    for t in range(BETA_WINDOW, n_days):
        y = simple[t - BETA_WINDOW:t]
        x = mkt[t - BETA_WINDOW:t]
        ok_x = np.isfinite(x)
        if ok_x.sum() < BETA_WINDOW // 2:
            continue
        xc = x[ok_x] - x[ok_x].mean()
        var = float((xc * xc).sum())
        if var <= 0:
            continue
        block = y[ok_x]
        good = np.isfinite(block).all(axis=0)
        if not good.any():
            continue
        yc = block[:, good] - block[:, good].mean(axis=0)
        betas[t, good] = (xc[:, None] * yc).sum(axis=0) / var
    return betas


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    panel = load_panel()
    mkt, simple, btc = market_returns(panel)
    betas = trailing_betas(simple, mkt)
    vol = market_volatility_series(panel)

    result = run(panel, Scenario("BASELINE_100K"))
    pnl = result["_daily_pnl"]
    days = result["_days"]
    cap = result["capital"]
    start = len(panel["day_ms"]) - len(pnl)

    y = pnl
    fits = {"equal-weighted market": regress(y, mkt[start:]), "BTCUSDT": regress(y, btc[start:])}

    print("=== ex-post regression of daily PnL on a tradeable market return ===")
    print(f"{'benchmark':24s} {'beta $':>12s} {'net long %':>11s} {'t':>7s} {'R^2':>8s} "
          f"{'beta PnL':>10s} {'share':>7s}")
    for name, f in fits.items():
        x = mkt[start:] if name.startswith("equal") else btc[start:]
        bp = f["beta"] * float(x.sum())
        print(f"{name:24s} {f['beta']:12,.0f} {f['beta']/cap*100:10.1f}% {f['t']:7.2f} "
              f"{f['r2']*100:7.2f}% {bp:10,.0f} {bp/float(y.sum())*100:6.1f}%")

    ew = fits["equal-weighted market"]
    raw_sharpe = float(y.mean() / y.std(ddof=1) * np.sqrt(ANNUALIZATION_DAYS))
    resid = ew["resid"]
    resid_sharpe = float(resid.mean() / resid.std(ddof=1) * np.sqrt(ANNUALIZATION_DAYS))
    print(f"\n  Sharpe raw {raw_sharpe:.3f}  ->  market-residual {resid_sharpe:.3f}")

    dates = days.astype("datetime64[ms]").astype("datetime64[D]")
    years = dates.astype("datetime64[Y]").astype(int) + 1970
    print("\n=== by year, against the equal-weighted market ===")
    print(f"{'year':>6s} {'pnl':>10s} {'beta pnl':>10s} {'residual':>10s} {'mkt cum simple':>15s}")
    by_year = []
    x_ew = mkt[start:]
    for yy in sorted(set(years.tolist())):
        m = years == yy
        cum = float(np.prod(1.0 + x_ew[m]) - 1.0)
        bp = ew["beta"] * float(x_ew[m].sum())
        by_year.append({"year": int(yy), "pnl": float(y[m].sum()), "beta_pnl": bp,
                        "residual_pnl": float(y[m].sum()) - bp,
                        "market_cumulative_simple_return": cum})
        print(f"{yy:6d} {y[m].sum():10,.0f} {bp:10,.0f} {y[m].sum()-bp:10,.0f} {cum*100:14.1f}%")

    # ---- ex-ante intended net beta of the book -------------------------------
    close = panel["close"]
    member = panel["membership"]
    exec_open = panel["execution_open"]
    net_betas = []
    for t in range(LOOKBACK_DAYS + 1, len(close)):
        sig = t - 1
        with np.errstate(invalid="ignore", divide="ignore"):
            mom = close[sig] / close[sig - LOOKBACK_DAYS] - 1.0
        elig = (member[t] & np.isfinite(mom) & np.isfinite(exec_open[t, :, 0])
                & np.isfinite(betas[t]))
        idx = np.nonzero(elig)[0]
        if idx.size < MINIMUM_ELIGIBLE_SYMBOLS:
            continue
        order = idx[np.argsort(mom[idx], kind="stable")]
        w = float(betas[t][order[-LEGS_PER_SIDE:]].mean() - betas[t][order[:LEGS_PER_SIDE]].mean())
        net_betas.append({"t": t, "net_beta": w,
                          "risk_off": bool(np.isfinite(vol[t]) and vol[t] > RISK_THRESHOLD_ANNUAL_VOL)})

    nb = np.array([r["net_beta"] for r in net_betas])
    off = np.array([r["risk_off"] for r in net_betas])
    print("\n=== ex-ante intended beta spread, winners minus losers ===")
    print(f"  mean {nb.mean():+.4f}   median {np.median(nb):+.4f}   "
          f"share positive {100*(nb > 0).mean():.1f}%   days {len(nb)}")
    print(f"  risk-on days {nb[~off].mean():+.4f}   risk-off days {nb[off].mean():+.4f}")
    print("\nA persistently positive spread means the dollar-neutral book is structurally")
    print("long beta, and part of the measured edge is market exposure, not alpha.")

    payload = {
        "benchmarks": {
            name: {"beta_dollars": f["beta"], "net_long_fraction_of_capital": f["beta"] / cap,
                   "t_stat": f["t"], "r_squared": f["r2"]}
            for name, f in fits.items()
        },
        "sharpe_raw": raw_sharpe,
        "sharpe_market_residual": resid_sharpe,
        "by_year": by_year,
        "ex_ante_beta_spread_mean": float(nb.mean()),
        "ex_ante_beta_spread_median": float(np.median(nb)),
        "ex_ante_share_positive": float((nb > 0).mean()),
        "beta_window_days": BETA_WINDOW,
        "note": "measurement only; nothing fitted, selected or promoted",
    }
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
