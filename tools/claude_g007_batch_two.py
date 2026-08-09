"""G007: batch two, with an arithmetic pre-filter instead of a backtest for every idea.

Batch one's placebos all landed near -110 percent a year, which showed the placebo was the
COST floor rather than a signal benchmark: at 0.67 to 1.39 of gross turnover per day, cost
alone is 51 to 106 percent a year and nothing can be measured through it.

So this batch rejects on arithmetic first. For each candidate, turnover is measured without
computing any PnL, cost follows from it, and anything whose cost exceeds the best gross this
project has ever measured at daily horizon -- about 40 percent a year, the funding cash flow --
is rejected before a backtest runs. Only signals that could in principle pay are priced.

New information: the premium index, acquired as monthly archives for 40 symbols, 77,962 daily
rows. Premium is the raw perp-versus-index gap. Funding is a CLAMPED and averaged function of
it, so when premium runs past the clamp the funding actually paid under-compensates the gap --
a divergence that is not either series alone. Funding carry itself is closed and is not retested.

Everything is a measured association on TRAIN. Nothing here is a demonstrated cause and
nothing is promoted.
"""

from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alpha_engine.shared_data import binance_um_path  # noqa: E402
from tools.claude_g006_batch_harness import (  # noqa: E402
    COST_ONE_WAY, MIN_DOLLAR_VOL, MIN_NAMES, VOL_WIN, daily_panel, evaluate, funding_panel,
    zscore,
)

OUT = ROOT / "artifacts" / "results" / "g007_batch_two.json"
BEST_GROSS_EVER_PCT = 40.0            # funding cash flow, the largest daily-horizon gross seen
MAX_TURNOVER = BEST_GROSS_EVER_PCT / (COST_ONE_WAY * 365 * 100)
SEED = 20260807


def premium_root() -> pathlib.Path:
    return binance_um_path("premiumIndexKlines", "1h", "normalized_numpy")


def premium_panel(syms: list, day: np.ndarray) -> np.ndarray:
    P = np.full((day.size, len(syms)), np.nan)
    pos = {d: i for i, d in enumerate(day)}
    for j, s in enumerate(syms):
        f = premium_root() / f"{s}.npy"
        if not f.exists():
            continue
        a = np.load(f)
        pd = (a[:, 0] // 86_400_000).astype(np.int64)
        for k, dd in enumerate(pd):
            if dd in pos:
                P[pos[dd], j] = a[k, 2]           # daily close of the premium index
    return P


def turnover_of(sig: np.ndarray, elig: np.ndarray, vol: np.ndarray) -> float:
    """Turnover of the book this signal would build, without pricing anything."""
    D, N = sig.shape
    prev = np.zeros(N)
    acc = []
    for d in range(D):
        m = elig[d] & np.isfinite(sig[d])
        w = np.zeros(N)
        if m.sum() >= MIN_NAMES:
            v = (sig[d][m] - sig[d][m].mean()) / vol[d][m]
            g = np.abs(v).sum()
            if g > 0:
                w[np.flatnonzero(m)] = v / g
        if w.any() or prev.any():
            acc.append(float(np.abs(w - prev).sum()))
        prev = w
    return float(np.mean(acc)) if acc else np.nan


def autocorr(sig: np.ndarray) -> float:
    """Cross-sectional day-to-day autocorrelation of the signal."""
    acc = []
    for d in range(sig.shape[0] - 1):
        m = np.isfinite(sig[d]) & np.isfinite(sig[d + 1])
        if m.sum() >= MIN_NAMES and sig[d][m].std() > 0 and sig[d + 1][m].std() > 0:
            acc.append(float(np.corrcoef(sig[d][m], sig[d + 1][m])[0, 1]))
    return float(np.mean(acc)) if acc else np.nan


def smooth(x: np.ndarray, days: int) -> np.ndarray:
    out = np.full_like(x, np.nan)
    for d in range(days + 1, x.shape[0]):
        out[d] = np.nanmean(x[d - days - 1:d - 1], axis=0)
    return out


def main() -> int:
    p = daily_panel()
    close, open_, qv, tr = p["close"], p["open"], p["quote_volume"], p["trades"]
    D, N = close.shape
    with np.errstate(invalid="ignore", divide="ignore"):
        cret = np.full((D, N), np.nan); cret[1:] = np.log(close[1:] / close[:-1])
        oret = np.full((D, N), np.nan); oret[:-1] = np.log(open_[1:] / open_[:-1])
        ticket = np.where(tr > 0, qv / tr, np.nan)
    vol = np.full((D, N), np.nan)
    for d in range(VOL_WIN + 1, D):
        vol[d] = np.nanstd(cret[d - VOL_WIN - 1:d - 1], axis=0)
    liq = np.full((D, N), np.nan)
    for d in range(31, D):
        liq[d] = np.nanmedian(qv[d - 31:d - 1], axis=0)
    elig = (np.isfinite(close) & np.isfinite(vol) & (vol > 0) & np.isfinite(oret)
            & np.isfinite(liq) & (liq >= MIN_DOLLAR_VOL))

    P = premium_panel(p["symbols"], p["day"])
    F = funding_panel(p["symbols"], p["day"])
    print(f"panel {N} symbols x {D} days; premium finite {np.isfinite(P).mean():.3f}, "
          f"funding finite {np.isfinite(F).mean():.3f}")
    print(f"pre-filter: reject turnover above {MAX_TURNOVER:.3f}/day, which is "
          f"{BEST_GROSS_EVER_PCT:.0f}%/yr of cost")

    # premium minus the funding actually paid: what the clamp failed to compensate
    with np.errstate(invalid="ignore"):
        gap = np.where(np.isfinite(P) & np.isfinite(F), P - F / 3.0, np.nan)

    cands = {
        "BASIS_LEVEL_7D": smooth(P, 7),
        "BASIS_CHANGE": P - smooth(P, 7),
        "CLAMP_GAP_7D": smooth(gap, 7),
        "TICKET_SIZE_21D": smooth(zscore(ticket), 21),
        "VOLUME_SHOCK_21D": smooth(zscore(qv), 21),
    }

    res, priced = {}, []
    print(f"\n{'candidate':18s}{'autocorr':>10s}{'turnover':>10s}{'cost%/yr':>10s}  filter")
    for name, sig in cands.items():
        rho, t = autocorr(sig), turnover_of(sig, elig, vol)
        cost = t * COST_ONE_WAY * 365 * 100
        passes = np.isfinite(t) and t <= MAX_TURNOVER
        res[name] = {"autocorr": rho, "turnover": t, "implied_cost_annual_pct": cost,
                     "prefilter": "PRICED" if passes else "REJECTED_ON_ARITHMETIC"}
        if passes:
            priced.append(name)
        print(f"{name:18s}{rho:>10.4f}{t:>10.3f}{cost:>10.1f}  "
              f"{'PRICED' if passes else 'REJECTED'}")

    if priced:
        rng = np.random.default_rng(SEED)
        print(f"\n{'candidate':18s}{'net%':>8s}{'placebo%':>10s}{'Sharpe':>8s}{'DD%':>7s}"
              f"{'topsym':>8s}{'H1%':>8s}{'H2%':>8s}  verdict")
        for name in priced:
            r = evaluate(cands[name], elig, vol, oret, rng)
            res[name].update(r)
            print(f"{name:18s}{r['net_annual_pct']:>8.2f}{r['placebo_annual_pct']:>10.2f}"
                  f"{(r['sharpe'] or 0):>8.3f}{r['max_dd_pct']:>7.1f}"
                  f"{r['top_symbol_share']:>8.3f}{r['first_half_annual_pct']:>8.2f}"
                  f"{r['second_half_annual_pct']:>8.2f}  {r['verdict']}")

    survivors = [k for k, v in res.items() if v.get("verdict") == "SURVIVOR"]
    print(f"\nsurvivors: {survivors or 'NONE'}")
    OUT.write_text(json.dumps({
        "id": "G007-BATCH-TWO", "mission": "MISSION-12", "phase": "screening batch",
        "split": "TRAIN-equivalent, screening. Cannot promote.",
        "prefilter": {"rule": "reject before pricing if turnover implies cost above the best "
                              "daily-horizon gross this project has measured",
                      "max_turnover_per_day": MAX_TURNOVER,
                      "best_gross_ever_annual_pct": BEST_GROSS_EVER_PCT},
        "new_information": "premium index, 40 symbols, monthly archives, 77,962 daily rows",
        "results": res, "survivors": survivors,
        "measured_vs_interpretation": "all numbers are measured associations on TRAIN; none "
                                      "is a demonstrated cause and nothing is promoted",
    }, indent=2, sort_keys=True), encoding="utf-8")
    print(f"wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
