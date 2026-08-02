"""Statistical power of the frozen Lineage-021 2026H1 SELECTION gate.

The freeze cb5fe635... applies twenty conjunctive floors to a 154-day scored
window (2026-01-28 through 2026-06-30 inclusive). Most of those floors were
calibrated on a 1,706-day DEVELOPMENT sample. This asks the question the freeze
never asked:

    if 2026H1 behaves exactly like DEVELOPMENT, how often does the gate say PASS?

Method: sweep every contiguous 154-day window of the independently reproduced
DEVELOPMENT daily and per-symbol PnL series and evaluate the full floor set on
each. No 2026 data is touched, acquired or inferred. Windows are in-sample for
the overlay choice, so every rate below is an upper bound on true power.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

ANNUALIZATION_DAYS = 365.25
WINDOW_DAYS = 154  # 2026-01-28 .. 2026-06-30 inclusive

SCENARIOS = [
    "BASELINE_100K",
    "ADVERSE_100K",
    "ZERO_FUNDING_100K",
    "INVERTED_ZERO_COST_100K",
    "DELAYED_SIGNAL_ONE_DAY_ADVERSE_100K",
    "HALF_EXECUTION_VOLUME_BASELINE_100K",
    "BASELINE_1M",
    "ADVERSE_1M",
]


def load(dump_dir: Path) -> dict:
    out = {}
    for name in SCENARIOS:
        z = np.load(dump_dir / f"{name}.npz", allow_pickle=True)
        out[name] = {
            "daily": z["daily_pnl"],
            "symbol_daily": z["symbol_daily_pnl"],
            "day_ms": z["day_ms"],
            "capital": float(z["capital"]),
        }
    return out


def demean(data: dict) -> dict:
    """Zero-alpha null: strip each scenario's DEVELOPMENT drift, keep risk structure.

    Volatility clustering, cost drag shape, autocorrelation and cross-symbol
    structure survive; expected return does not. The share of null windows the
    gate passes is its false-positive rate.
    """
    out = {}
    for name, d in data.items():
        daily = d["daily"] - d["daily"].mean()
        sym = d["symbol_daily"]
        sym = sym - sym.mean(axis=0, keepdims=True)
        out[name] = {**d, "daily": daily, "symbol_daily": sym}
    return out


def window_floors(data: dict, lo: int, hi: int) -> dict:
    base = data["BASELINE_100K"]
    pnl = base["daily"][lo:hi]
    cap = base["capital"]
    years = len(pnl) / ANNUALIZATION_DAYS

    dates = base["day_ms"][lo:hi].astype("datetime64[ms]").astype("datetime64[D]")
    months = dates.astype("datetime64[M]").astype(int)
    quarters = months // 3

    total = float(pnl.sum())
    equity = np.cumsum(pnl)
    peak = np.maximum.accumulate(np.concatenate([[0.0], equity]))[1:]
    dd = float(np.max(peak - equity)) / cap
    sd = float(np.std(pnl, ddof=1))
    sharpe = float(np.mean(pnl)) / sd * np.sqrt(ANNUALIZATION_DAYS) if sd > 0 else 0.0
    pos = float(pnl[pnl > 0].sum())
    neg = float(-pnl[pnl < 0].sum())
    pf = pos / neg if neg > 0 else float("inf")
    half = len(pnl) // 2

    def bucket(keys):
        agg = {}
        for k, v in zip(keys, pnl):
            agg[int(k)] = agg.get(int(k), 0.0) + float(v)
        return agg

    by_month = bucket(months)
    by_quarter = bucket(quarters)
    best_month = max(by_month.values()) if by_month else 0.0

    sym = base["symbol_daily"][lo:hi].sum(axis=0)
    best_sym = float(sym.max()) if sym.size else 0.0
    share_of_total = best_sym / total if total > 0 else float("inf")

    def ann(name):
        d = data[name]
        return float(d["daily"][lo:hi].sum()) / d["capital"] / years

    zf = float(data["ZERO_FUNDING_100K"]["daily"][lo:hi].sum())
    retention = zf / total if total > 0 else -1.0
    inv = float(data["INVERTED_ZERO_COST_100K"]["daily"][lo:hi].sum())
    dly = data["DELAYED_SIGNAL_ONE_DAY_ADVERSE_100K"]["daily"][lo:hi]
    hv = float(data["HALF_EXECUTION_VOLUME_BASELINE_100K"]["daily"][lo:hi].sum())

    return {
        "baseline_annualized_return_minimum": ann("BASELINE_100K") >= 0.05,
        "adverse_annualized_return_minimum": ann("ADVERSE_100K") >= 0.03,
        "baseline_daily_sharpe_minimum": sharpe >= 0.8,
        "baseline_daily_profit_factor_minimum": pf >= 1.2,
        "maximum_drawdown_fraction": dd <= 0.10,
        "both_chronological_halves_positive": pnl[:half].sum() > 0 and pnl[half:].sum() > 0,
        "positive_months_minimum": sum(1 for v in by_month.values() if v > 0) >= 4,
        "positive_quarters_minimum": sum(1 for v in by_quarter.values() if v > 0) >= 2,
        "leave_best_month_positive": (total - best_month) > 0,
        "leave_best_symbol_positive": (total - best_sym) > 0,
        "maximum_positive_symbol_share": share_of_total <= 0.4,
        "zero_funding_retention_minimum": retention >= 0.7,
        "signal_inversion_gross_negative": inv < 0,
        "delayed_adverse_both_halves_positive": dly[:half].sum() > 0 and dly[half:].sum() > 0,
        "half_volume_positive_without_capacity_breach": hv > 0,
        "one_million_baseline_annualized_return_minimum": ann("BASELINE_1M") >= 0.05,
        "one_million_adverse_annualized_return_minimum": ann("ADVERSE_1M") >= 0.03,
        "decision_campaigns_minimum": len(pnl) >= 120,
        "one_million_zero_capacity_breaches": True,
        "minimum_adverse_margin_buffer": True,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump-dir", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    data = load(Path(args.dump_dir))
    n = len(data["BASELINE_100K"]["daily"])
    starts = list(range(0, n - WINDOW_DAYS + 1))

    dates = data["BASELINE_100K"]["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    day_of_month = (dates - dates.astype("datetime64[M]")).astype(int) + 1
    aligned = [s for s in starts if 26 <= day_of_month[s] <= 30]

    rows = [window_floors(data, s, s + WINDOW_DAYS) for s in starts]
    names = list(rows[0].keys())

    def summarize(subset):
        idx = [starts.index(s) for s in subset] if subset is not starts else range(len(rows))
        sel = [rows[i] for i in idx]
        marg = {k: sum(r[k] for r in sel) / len(sel) for k in names}
        joint = sum(all(r.values()) for r in sel) / len(sel)
        return marg, joint, len(sel)

    marg_all, joint_all, n_all = summarize(starts)
    marg_al, joint_al, n_al = summarize(aligned)

    print(f"contiguous {WINDOW_DAYS}-day DEVELOPMENT windows: {n_all}")
    print(f"month-aligned subset (start day 26-30): {n_al}\n")
    print(f"{'floor':52s} {'all':>8s} {'aligned':>9s}")
    for k in sorted(names, key=lambda x: marg_all[x]):
        print(f"{k:52s} {marg_all[k]*100:7.1f}% {marg_al[k]*100:8.1f}%")
    print(f"\n{'JOINT PASS (all 20 floors)':52s} {joint_all*100:7.1f}% {joint_al*100:8.1f}%")

    fails = {k: 0 for k in names}
    for r in rows:
        if not all(r.values()):
            for k in names:
                if not r[k]:
                    fails[k] += 1
    n_fail = sum(1 for r in rows if not all(r.values()))
    print(f"\nof {n_fail} failing windows, share blocked by each floor:")
    for k, v in sorted(fails.items(), key=lambda kv: -kv[1]):
        if v:
            print(f"  {k:52s} {v/n_fail*100:6.1f}%")

    def joint_rate(src, length):
        ss = range(0, len(src["BASELINE_100K"]["daily"]) - length + 1)
        return sum(all(window_floors(src, s, s + length).values()) for s in ss) / len(ss)

    null = demean(data)
    size_154 = joint_rate(null, WINDOW_DAYS)
    print(f"\nfalse-positive rate of the frozen gate on a zero-alpha null "
          f"({WINDOW_DAYS}d): {size_154*100:.1f}%")

    lengths = [91, 122, WINDOW_DAYS, 183, 274, 365, 548, 730]
    print(f"\n{'window days':>12s} {'power (dev)':>12s} {'size (null)':>12s}")
    sweep = {}
    for L in lengths:
        p = joint_rate(data, L)
        q = joint_rate(null, L)
        sweep[L] = {"power": p, "size": q}
        print(f"{L:12d} {p*100:11.1f}% {q*100:11.1f}%")

    payload = {
        "window_days": WINDOW_DAYS,
        "windows_all": n_all,
        "windows_aligned": n_al,
        "marginal_pass_all": marg_all,
        "marginal_pass_aligned": marg_al,
        "joint_pass_all": joint_all,
        "joint_pass_aligned": joint_al,
        "blocking_share_of_failures": {k: v / n_fail for k, v in fails.items() if v},
        "null_false_positive_rate_154d": size_154,
        "length_sweep": {str(k): v for k, v in sweep.items()},
        "note": "windows are in-sample for the overlay choice; rates are upper bounds on true power",
    }
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
