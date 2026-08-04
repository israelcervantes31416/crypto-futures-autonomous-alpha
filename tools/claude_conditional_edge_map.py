"""Does anything causal predict WHEN the momentum edge is large?

Lineage-024 bets the same size whenever it trades. The volatility overlay only
scales down in high-volatility regimes, so the system has no mechanism that says
"this setup is unusually favourable, bet more". That throws away conditional
variation this project has already measured: the tail spread is +305 bp on
risk-on days against +144 bp on risk-off.

Constant sizing earns E[edge]. Sizing proportional to predicted edge earns
E[edge^2]/E[edge], so the gain scales with how much the edge varies AND with how
well that variation can be predicted in advance. Both have to be measured before
any conditional architecture is worth building.

Ten conditioners are declared here with their rationales, all computable from
closes, highs, lows, volume and funding known before the trade. Each is tested the
same way: bucket days into quintiles by the conditioner, then measure the realised
forward tail spread per bucket. A conditioner that works shows monotonicity, not
just a spread between extremes.

Walk-forward is built in. The signal screen showed zero out-of-sample skill on this
panel, so an in-sample quintile pattern means nothing on its own: everything is
reported on 2020-2022 and 2023-2024 separately, and the ranking must transfer.
TRAIN only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import LEGS_PER_SIDE, load_panel

LOOKBACK, HOLD = 14, 5
SPLIT_DATE = np.datetime64("2023-01-01")
N_BUCKETS = 5

RATIONALES = {
    "SPREAD_WIDTH": "momentum of the top legs minus the bottom legs; the signal's own magnitude",
    "DISPERSION": "cross-sectional stdev of momentum; how much there is to sort on",
    "MKT_VOL": "28-day annualised market volatility, the current overlay input",
    "VOL_CHANGE": "short over long market volatility; regime acceleration",
    "HORIZON_AGREE": "overlap of the 7, 14, 28 and 60-day rankings; signal confidence",
    "IDIO_SHARE": "one minus the average pairwise return correlation; how idiosyncratic the cross-section is",
    "FUNDING_DISPERSION": "cross-sectional stdev of trailing funding; crowding disagreement",
    "LIQUIDITY_STATE": "median dollar volume against its trailing median; participation regime",
    "TREND_PERSISTENCE": "lag-1 autocorrelation of market returns; is the tape trending or chopping",
    "XS_SKEW": "cross-sectional skew of recent returns; asymmetry of the opportunity set",
}


def build(panel: dict):
    close = panel["close"]
    member = panel["membership"]
    qv = panel["quote_volume"]
    px = panel["execution_open"][:, :, 0]
    px = np.where(np.isfinite(px) & (px > 0), px, np.nan)
    n_days, n_sym = close.shape

    with np.errstate(invalid="ignore", divide="ignore"):
        ret1 = close / np.roll(close, 1, axis=0) - 1.0
        logret = np.log(close / np.roll(close, 1, axis=0))
    ret1[0] = np.nan
    logret[0] = np.nan
    market = np.nanmedian(np.where(member & np.isfinite(logret), logret, np.nan), axis=1)

    fund = (panel["funding_before"] + panel["funding_during"].sum(axis=2)
            + panel["funding_after"]) / close

    rows = []
    for t in range(70, n_days - HOLD):
        sig_day = t - 1
        with np.errstate(invalid="ignore", divide="ignore"):
            mom = close[sig_day] / close[sig_day - LOOKBACK] - 1.0
        elig = (member[t] & np.isfinite(mom) & np.isfinite(px[t]) & np.isfinite(px[t + HOLD]))
        idx = np.nonzero(elig)[0]
        if idx.size < 2 * LEGS_PER_SIDE:
            continue
        order = idx[np.argsort(mom[idx], kind="stable")]
        top, bot = order[-LEGS_PER_SIDE:], order[:LEGS_PER_SIDE]
        with np.errstate(invalid="ignore", divide="ignore"):
            fwd = px[t + HOLD] / px[t] - 1.0
        target = float(np.nanmean(fwd[top]) - np.nanmean(fwd[bot]))
        if not np.isfinite(target):
            continue

        # --- conditioners, all from information available at sig_day -------------
        c = {}
        c["SPREAD_WIDTH"] = float(np.nanmean(mom[top]) - np.nanmean(mom[bot]))
        c["DISPERSION"] = float(np.nanstd(mom[idx], ddof=1))
        win = market[sig_day - 27:sig_day + 1]
        c["MKT_VOL"] = float(np.std(win, ddof=1) * np.sqrt(365.25)) if np.isfinite(win).all() else np.nan
        short = market[sig_day - 6:sig_day + 1]
        c["VOL_CHANGE"] = (float(np.std(short, ddof=1) / np.std(win, ddof=1))
                           if np.isfinite(win).all() and np.isfinite(short).all()
                           and np.std(win, ddof=1) > 0 else np.nan)

        agree = []
        for lb in (7, 28, 60):
            if sig_day - lb < 0:
                continue
            with np.errstate(invalid="ignore", divide="ignore"):
                m2 = close[sig_day] / close[sig_day - lb] - 1.0
            ok2 = elig & np.isfinite(m2)
            i2 = np.nonzero(ok2)[0]
            if i2.size < 2 * LEGS_PER_SIDE:
                continue
            o2 = i2[np.argsort(m2[i2], kind="stable")]
            agree.append(len(set(o2[-LEGS_PER_SIDE:]) & set(top))
                         + len(set(o2[:LEGS_PER_SIDE]) & set(bot)))
        c["HORIZON_AGREE"] = float(np.mean(agree)) if agree else np.nan

        block = ret1[sig_day - 27:sig_day + 1][:, idx]
        good = np.isfinite(block).all(axis=0)
        if good.sum() >= 6:
            cm = np.corrcoef(block[:, good].T)
            off = cm[np.triu_indices_from(cm, k=1)]
            c["IDIO_SHARE"] = float(1.0 - np.nanmean(off))
        else:
            c["IDIO_SHARE"] = np.nan

        fw = fund[sig_day - 6:sig_day + 1][:, idx]
        c["FUNDING_DISPERSION"] = float(np.nanstd(np.nansum(fw, axis=0), ddof=1))
        v = np.nanmedian(qv[sig_day - 6:sig_day + 1][:, idx])
        vlong = np.nanmedian(qv[sig_day - 59:sig_day + 1][:, idx])
        c["LIQUIDITY_STATE"] = float(v / vlong) if vlong and np.isfinite(vlong) else np.nan
        mw = market[sig_day - 27:sig_day + 1]
        c["TREND_PERSISTENCE"] = (float(np.corrcoef(mw[:-1], mw[1:])[0, 1])
                                  if np.isfinite(mw).all() and mw[:-1].std() > 0 else np.nan)
        r7 = np.nansum(ret1[sig_day - 6:sig_day + 1][:, idx], axis=0)
        sd = np.nanstd(r7, ddof=1)
        c["XS_SKEW"] = float(np.nanmean((r7 - np.nanmean(r7)) ** 3) / sd ** 3) if sd > 0 else np.nan

        rows.append({"t": t, "target": target, **c})
    return rows, panel["day_ms"]


def quintile_profile(rows, name, mask=None):
    vals = np.array([r[name] for r in rows], dtype=float)
    tgt = np.array([r["target"] for r in rows], dtype=float)
    ok = np.isfinite(vals) & np.isfinite(tgt)
    if mask is not None:
        ok &= mask
    if ok.sum() < 100:
        return None
    v, y = vals[ok], tgt[ok]
    edges = np.quantile(v, np.linspace(0, 1, N_BUCKETS + 1))
    means, counts = [], []
    for i in range(N_BUCKETS):
        lo, hi = edges[i], edges[i + 1]
        sel = (v >= lo) & (v <= hi) if i == N_BUCKETS - 1 else (v >= lo) & (v < hi)
        means.append(float(y[sel].mean()) if sel.sum() else np.nan)
        counts.append(int(sel.sum()))
    m = np.array(means)
    spread = float(m[-1] - m[0])
    rho = float(np.corrcoef(v, y)[0, 1])
    # Monotonicity matters more than a gap between extremes.
    mono = float(np.corrcoef(np.arange(N_BUCKETS), m)[0, 1]) if np.isfinite(m).all() else np.nan
    return {"means_bp": [x * 1e4 for x in means], "counts": counts,
            "top_minus_bottom_bp": spread * 1e4, "rho": rho, "monotonicity": mono}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    panel = load_panel()
    rows, day_ms = build(panel)
    days = day_ms.astype("datetime64[ms]").astype("datetime64[D]")
    t_idx = np.array([r["t"] for r in rows])
    is_early = days[t_idx] < SPLIT_DATE

    tgt = np.array([r["target"] for r in rows])
    print(f"{len(rows)} decision days; realised {HOLD}-day tail spread mean "
          f"{tgt.mean()*1e4:.1f} bp, stdev {tgt.std()*1e4:.1f} bp")
    print(f"conditional variation is what makes sizing worth it: "
          f"E[x^2]/E[x] = {np.mean(tgt**2)/np.mean(tgt)*1e4:.1f} bp against E[x] "
          f"{tgt.mean()*1e4:.1f} bp\n")

    print(f"{'conditioner':20s} {'rho':>7s} {'mono':>6s} {'Q1 bp':>8s} {'Q5 bp':>8s} "
          f"{'Q5-Q1':>8s} {'OOS Q5-Q1':>10s} {'transfers':>10s}")
    out = {}
    for name in RATIONALES:
        full = quintile_profile(rows, name)
        early = quintile_profile(rows, name, is_early)
        late = quintile_profile(rows, name, ~is_early)
        if not (full and early and late):
            print(f"{name:20s} insufficient data")
            continue
        transfers = "yes" if np.sign(early["top_minus_bottom_bp"]) == \
                             np.sign(late["top_minus_bottom_bp"]) else "NO"
        out[name] = {"rationale": RATIONALES[name], "full": full,
                     "in_sample_2020_22": early, "out_sample_2023_24": late,
                     "sign_transfers": transfers == "yes"}
        print(f"{name:20s} {full['rho']:7.3f} {full['monotonicity']:6.2f} "
              f"{full['means_bp'][0]:8.1f} {full['means_bp'][-1]:8.1f} "
              f"{full['top_minus_bottom_bp']:8.1f} {late['top_minus_bottom_bp']:10.1f} "
              f"{transfers:>10s}")

    survivors = [k for k, v in out.items()
                 if v["sign_transfers"] and abs(v["full"]["monotonicity"]) > 0.7
                 and abs(v["out_sample_2023_24"]["top_minus_bottom_bp"]) > 20]
    print(f"\nconditioners that are monotone, transfer sign, and keep a >20 bp "
          f"out-of-sample gap: {len(survivors)}")
    for s in survivors:
        print(f"  {s}: {RATIONALES[s]}")
    if not survivors:
        print("  none -- conditional sizing has nothing predictable to size on")

    if args.out:
        Path(args.out).write_text(json.dumps(
            {"hold": HOLD, "lookback": LOOKBACK, "buckets": N_BUCKETS,
             "decision_days": len(rows),
             "target_mean_bp": float(tgt.mean() * 1e4),
             "target_stdev_bp": float(tgt.std() * 1e4),
             "e_x2_over_e_x_bp": float(np.mean(tgt**2) / np.mean(tgt) * 1e4),
             "conditioners": out, "survivors": survivors}, indent=2, sort_keys=True),
            encoding="utf-8")


if __name__ == "__main__":
    main()
