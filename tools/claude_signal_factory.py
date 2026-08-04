"""Industrial screen over signal families the project has never tested.

Twenty-four lineages have searched one signal family -- cross-sectional price
momentum -- across horizons, venues, breadths, overlays and holds. The panel
carries daily high, low and quote volume, sixteen intraday bars and funding, and
almost none of it has ever been used to predict anything.

This screens many families at once instead of hand-crafting another lineage. Every
signal is causal: it ends at the close of day t-1 and trades the 00:30 open of day
t, exactly the convention the frozen engine uses. Every family has an ex-ante
economic rationale recorded next to it, so a survivor can be judged on whether its
story was written before or after the number.

Hold is fixed at 5 days for every family. That is deliberate: the tail-spread
proxy undercharges turnover, so holding it constant removes that bias from the
CROSS-SIGNAL comparison, which is the comparison this tool exists to make. The
proxy still cannot rank across holds and must not be used to.

Screening is not promotion. Survivors go to the full engine and then to a
reality check over this whole family, because screening 90 configurations is a
search and gets charged as one. TRAIN only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import ANNUALIZATION_DAYS, LEGS_PER_SIDE, load_panel

HOLD = 5
LOOKBACKS = [3, 7, 14, 28, 60]
COST_BPS_PER_SIDE = 5.5 + 1.0 + 1.5

RATIONALES = {
    "MOM": "price momentum; the incumbent family",
    "RESID_MOM": "momentum on returns orthogonalised to the equal-weighted market",
    "RANGE_POS": "position inside the L-day high-low range; breakout versus exhaustion",
    "VOL_RATIO": "short-window volatility over long-window; volatility regime change",
    "INV_VOL": "negative realised volatility; the low-volatility anomaly",
    "VOL_SHOCK": "dollar volume against its trailing median; attention and flow",
    "AMIHUD": "absolute return per unit dollar volume; illiquidity premium",
    "MOM_RISK_ADJ": "momentum divided by realised volatility; risk-adjusted trend",
    "SKEW": "skewness of daily returns; lottery preference is paid for",
    "MAX_RET": "largest single daily return in the window; the MAX effect",
    "INTRADAY_MOM": "return inside the 00:30-04:15 execution window",
    "OVERNIGHT": "return from the prior window close to the current window open",
    "FUNDING": "trailing funding cash per unit notional; carry",
    "FUNDING_CHG": "change in trailing funding; carry momentum",
    "PARKINSON": "negative high-low range volatility; an alternative low-volatility proxy",
    "DOLLAR_VOL_TREND": "trend in dollar volume; participation building or fading",
    "UP_DAY_FRACTION": "share of positive days; trend quality rather than magnitude",
    "DISTANCE_HIGH": "distance below the L-day high; proximity to breakout",
}


def _safe(a):
    return np.where(np.isfinite(a), a, np.nan)


def build_signals(panel: dict, L: int) -> dict:
    """All families at lookback L, each ending at day t-1 and indexed by trade day t."""
    close = panel["close"]
    high = panel["high"]
    low = panel["low"]
    qv = panel["quote_volume"]
    eo = panel["execution_open"]
    n_days, n_sym = close.shape
    out = {}

    with np.errstate(invalid="ignore", divide="ignore"):
        ret1 = close / np.roll(close, 1, axis=0) - 1.0
    ret1[0] = np.nan

    def roll(fn, arr, w):
        res = np.full_like(arr, np.nan, dtype=float)
        for t in range(w, arr.shape[0]):
            res[t] = fn(arr[t - w:t])
        return res

    with np.errstate(invalid="ignore", divide="ignore"):
        out["MOM"] = close / np.roll(close, L, axis=0) - 1.0

        mkt = np.nanmean(_safe(ret1), axis=1, keepdims=True)
        resid = ret1 - mkt
        out["RESID_MOM"] = roll(lambda a: np.nansum(a, axis=0), resid, L)

        hi = roll(lambda a: np.nanmax(a, axis=0), high, L)
        lo = roll(lambda a: np.nanmin(a, axis=0), low, L)
        out["RANGE_POS"] = (close - lo) / (hi - lo)
        out["DISTANCE_HIGH"] = close / hi - 1.0

        vol_l = roll(lambda a: np.nanstd(a, axis=0, ddof=1), ret1, L)
        vol_short = roll(lambda a: np.nanstd(a, axis=0, ddof=1), ret1, max(2, L // 4))
        out["VOL_RATIO"] = vol_short / vol_l
        out["INV_VOL"] = -vol_l
        out["MOM_RISK_ADJ"] = (close / np.roll(close, L, axis=0) - 1.0) / vol_l

        med_qv = roll(lambda a: np.nanmedian(a, axis=0), qv, L)
        out["VOL_SHOCK"] = qv / med_qv
        out["AMIHUD"] = roll(lambda a: np.nanmean(a, axis=0), np.abs(ret1), L) / med_qv
        out["DOLLAR_VOL_TREND"] = med_qv / roll(lambda a: np.nanmedian(a, axis=0), qv, L * 2)

        mu = roll(lambda a: np.nanmean(a, axis=0), ret1, L)
        sd = vol_l
        out["SKEW"] = roll(lambda a: np.nanmean(a**3, axis=0), ret1 - mu, L) / sd**3
        out["MAX_RET"] = roll(lambda a: np.nanmax(a, axis=0), ret1, L)
        out["UP_DAY_FRACTION"] = roll(lambda a: np.nanmean(a > 0, axis=0), ret1, L)

        pk = (np.log(high / low) ** 2) / (4.0 * np.log(2.0))
        out["PARKINSON"] = -np.sqrt(roll(lambda a: np.nanmean(a, axis=0), pk, L))

        intraday = eo[:, :, -1] / eo[:, :, 0] - 1.0
        out["INTRADAY_MOM"] = roll(lambda a: np.nansum(a, axis=0), intraday, L)
        overnight = eo[:, :, 0] / np.roll(eo[:, :, -1], 1, axis=0) - 1.0
        overnight[0] = np.nan
        out["OVERNIGHT"] = roll(lambda a: np.nansum(a, axis=0), overnight, L)

        fund = (panel["funding_before"] + panel["funding_during"].sum(axis=2)
                + panel["funding_after"])
        fnorm = fund / close
        out["FUNDING"] = roll(lambda a: np.nansum(a, axis=0), fnorm, L)
        out["FUNDING_CHG"] = out["FUNDING"] - np.roll(out["FUNDING"], L, axis=0)

    # Shift every signal by one day so day t trades on information through t-1.
    for k in out:
        s = np.roll(out[k], 1, axis=0)
        s[0] = np.nan
        out[k] = _safe(s)
    return out


def evaluate(sig: np.ndarray, px: np.ndarray, member: np.ndarray, ret: np.ndarray) -> dict:
    n_days, n_sym = px.shape
    b = np.zeros((n_days, n_sym))
    for t in range(n_days):
        ok = member[t] & np.isfinite(sig[t]) & np.isfinite(px[t])
        idx = np.nonzero(ok)[0]
        if idx.size < 2 * LEGS_PER_SIDE:
            continue
        order = idx[np.argsort(sig[t][idx], kind="stable")]
        b[t, order[-LEGS_PER_SIDE:]] = 0.5 / LEGS_PER_SIDE
        b[t, order[:LEGS_PER_SIDE]] = -0.5 / LEGS_PER_SIDE

    csum = np.cumsum(np.vstack([np.zeros((1, n_sym)), b]), axis=0)
    w = np.zeros((n_days, n_sym))
    w[HOLD:] = (csum[HOLD:-1] - csum[:-HOLD - 1]) / HOLD
    gross = (w[:-1] * ret).sum(axis=1)
    turn = np.abs(np.diff(w, axis=0, prepend=np.zeros((1, n_sym)))).sum(axis=1)
    pnl = gross - (turn * COST_BPS_PER_SIDE / 1e4)[:-1]

    sd = pnl.std(ddof=1)
    sharpe = float(pnl.mean() / sd * np.sqrt(ANNUALIZATION_DAYS)) if sd > 0 else 0.0
    years = len(pnl) / ANNUALIZATION_DAYS
    return {"sharpe": sharpe, "annualized": float(pnl.mean() * ANNUALIZATION_DAYS),
            "t": float(sharpe * np.sqrt(years)), "series": pnl}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--dump-series", default=None)
    args = ap.parse_args()

    panel = load_panel()
    px = panel["execution_open"][:, :, 0]
    px = np.where(np.isfinite(px) & (px > 0), px, np.nan)
    member = panel["membership"]
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = np.nan_to_num(px[1:] / px[:-1] - 1.0, nan=0.0)

    rows, series = [], {}
    for L in LOOKBACKS:
        sigs = build_signals(panel, L)
        for name, s in sigs.items():
            r = evaluate(s, px, member, ret)
            series[f"{name}_{L}"] = r.pop("series")
            rows.append({"family": name, "lookback": L, **r})

    rows.sort(key=lambda r: -abs(r["sharpe"]))
    print(f"{len(rows)} configurations screened, hold fixed at {HOLD} days, "
          f"cost {COST_BPS_PER_SIDE:.1f} bp per side\n")
    print(f"{'family':18s} {'L':>3s} {'Sharpe':>8s} {'ann %':>8s} {'t':>6s}  rationale")
    for r in rows[:25]:
        print(f"{r['family']:18s} {r['lookback']:3d} {r['sharpe']:8.3f} "
              f"{r['annualized']*100:7.2f}% {r['t']:6.2f}  {RATIONALES[r['family']][:44]}")

    best_by_family = {}
    for r in rows:
        f = r["family"]
        if f not in best_by_family or abs(r["sharpe"]) > abs(best_by_family[f]["sharpe"]):
            best_by_family[f] = r
    print(f"\nbest lookback per family, by |Sharpe|")
    for f, r in sorted(best_by_family.items(), key=lambda kv: -abs(kv[1]["sharpe"])):
        direction = "long-top" if r["sharpe"] > 0 else "REVERSED"
        print(f"  {f:18s} L={r['lookback']:2d}  Sharpe {r['sharpe']:+7.3f}  {direction}")

    if args.dump_series:
        np.savez_compressed(args.dump_series, **series)
    if args.out:
        Path(args.out).write_text(json.dumps(
            {"hold": HOLD, "lookbacks": LOOKBACKS, "cost_bps_per_side": COST_BPS_PER_SIDE,
             "rationales": RATIONALES, "rows": rows}, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
