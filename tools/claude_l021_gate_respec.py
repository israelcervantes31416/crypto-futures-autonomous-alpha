"""Diagnose which Lineage-021 2026H1 floors are sample-size artefacts, and price
a re-specification by measured power and measured size.

The frozen gate cb5fe635... has size 1.2% and power 13.7% on 154-day windows.
Raising power is only legitimate if size stays low, so every variant here is
scored on both:

  power = share of contiguous 154-day DEVELOPMENT windows that pass
  size  = share of contiguous 154-day zero-alpha null windows that pass

Thresholds proposed below are read off the DEVELOPMENT window distribution.
That is calibration on already-consumed TRAIN data and is disclosed as such; the
null size measurement is what stops it from becoming a rubber stamp. No 2026
data is touched.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_gate_power import (
    ANNUALIZATION_DAYS,
    SCENARIOS,
    WINDOW_DAYS,
    demean,
    load,
)


def window_stats(data: dict, lo: int, hi: int) -> dict:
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
    sd = float(np.std(pnl, ddof=1))
    pos = float(pnl[pnl > 0].sum())
    neg = float(-pnl[pnl < 0].sum())
    half = len(pnl) // 2

    def bucket(keys):
        agg = {}
        for k, v in zip(keys, pnl):
            agg[int(k)] = agg.get(int(k), 0.0) + float(v)
        return agg

    by_month = bucket(months)
    by_quarter = bucket(quarters)
    sym = base["symbol_daily"][lo:hi].sum(axis=0)
    best_sym = float(sym.max()) if sym.size else 0.0

    def ann(name):
        d = data[name]
        return float(d["daily"][lo:hi].sum()) / d["capital"] / years

    dly = data["DELAYED_SIGNAL_ONE_DAY_ADVERSE_100K"]["daily"][lo:hi]

    return {
        "baseline_annual": ann("BASELINE_100K"),
        "adverse_annual": ann("ADVERSE_100K"),
        "one_million_baseline_annual": ann("BASELINE_1M"),
        "one_million_adverse_annual": ann("ADVERSE_1M"),
        "sharpe": float(np.mean(pnl)) / sd * np.sqrt(ANNUALIZATION_DAYS) if sd > 0 else 0.0,
        "profit_factor": pos / neg if neg > 0 else float("inf"),
        "drawdown": float(np.max(peak - equity)) / cap,
        "worst_half": min(float(pnl[:half].sum()), float(pnl[half:].sum())),
        "worst_half_delayed": min(float(dly[:half].sum()), float(dly[half:].sum())),
        "positive_months": sum(1 for v in by_month.values() if v > 0),
        "total_months": len(by_month),
        "positive_quarters": sum(1 for v in by_quarter.values() if v > 0),
        "leave_best_month": total - (max(by_month.values()) if by_month else 0.0),
        "leave_best_symbol": total - best_sym,
        "best_symbol_share": best_sym / total if total > 0 else float("inf"),
        "zero_funding_retention": (
            float(data["ZERO_FUNDING_100K"]["daily"][lo:hi].sum()) / total if total > 0 else -1.0
        ),
        "inverted_total": float(data["INVERTED_ZERO_COST_100K"]["daily"][lo:hi].sum()),
        "half_volume_total": float(data["HALF_EXECUTION_VOLUME_BASELINE_100K"]["daily"][lo:hi].sum()),
    }


FROZEN = {
    "baseline_annual": (">=", 0.05),
    "adverse_annual": (">=", 0.03),
    "one_million_baseline_annual": (">=", 0.05),
    "one_million_adverse_annual": (">=", 0.03),
    "sharpe": (">=", 0.80),
    "profit_factor": (">=", 1.20),
    "drawdown": ("<=", 0.10),
    "worst_half": (">", 0.0),
    "worst_half_delayed": (">", 0.0),
    "positive_months": (">=", 4),
    "positive_quarters": (">=", 2),
    "leave_best_month": (">", 0.0),
    "leave_best_symbol": (">", 0.0),
    "best_symbol_share": ("<=", 0.40),
    "zero_funding_retention": (">=", 0.70),
    "inverted_total": ("<", 0.0),
    "half_volume_total": (">", 0.0),
}

# Sample-length-aware replacement. Economic return floors, hard risk floors and
# the falsification controls are deliberately UNCHANGED; only the breadth and
# concentration statistics whose null distribution depends on window length move.
RESPEC = {
    **FROZEN,
    "best_symbol_share": ("<=", 0.75),
    "positive_months": (">=", 3),
    "worst_half": (">", -0.01),          # fraction of capital, not raw currency
    "worst_half_delayed": (">", -0.015),
    "leave_best_month": (">", 0.0),
    "leave_best_symbol": (">", 0.0),
}
FRACTIONAL = {"worst_half", "worst_half_delayed"}


def passes(stats: dict, spec: dict, capital: float) -> bool:
    for key, (op, thr) in spec.items():
        v = stats[key]
        if key in FRACTIONAL and abs(thr) < 1.0:
            v = v / capital
        if op == ">=" and not v >= thr:
            return False
        if op == ">" and not v > thr:
            return False
        if op == "<=" and not v <= thr:
            return False
        if op == "<" and not v < thr:
            return False
    return True


def sweep(data: dict) -> list[dict]:
    n = len(data["BASELINE_100K"]["daily"])
    return [window_stats(data, s, s + WINDOW_DAYS) for s in range(0, n - WINDOW_DAYS + 1)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump-dir", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    data = load(Path(args.dump_dir))
    null = demean(data)
    cap = data["BASELINE_100K"]["capital"]

    dev = sweep(data)
    nul = sweep(null)

    print(f"{WINDOW_DAYS}-day DEVELOPMENT window distribution of each gate statistic\n")
    print(f"{'statistic':30s} {'p05':>10s} {'p10':>10s} {'p50':>10s} {'p90':>10s} {'frozen':>10s}")
    dist = {}
    for key in FROZEN:
        vals = np.array([d[key] for d in dev], dtype=float)
        vals = vals[np.isfinite(vals)]
        q = np.percentile(vals, [5, 10, 50, 90])
        dist[key] = {"p05": q[0], "p10": q[1], "p50": q[2], "p90": q[3]}
        thr = FROZEN[key][1]
        print(f"{key:30s} {q[0]:10.3f} {q[1]:10.3f} {q[2]:10.3f} {q[3]:10.3f} {thr:10.3f}")

    def score(spec):
        p = sum(passes(d, spec, cap) for d in dev) / len(dev)
        s = sum(passes(d, spec, cap) for d in nul) / len(nul)
        return p, s

    p_frozen, s_frozen = score(FROZEN)
    p_re, s_re = score(RESPEC)

    print(f"\n{'gate':28s} {'power':>8s} {'size':>8s} {'power/size':>12s}")
    print(f"{'frozen cb5fe635':28s} {p_frozen*100:7.1f}% {s_frozen*100:7.1f}% {p_frozen/max(s_frozen,1e-9):11.1f}x")
    print(f"{'sample-aware respec':28s} {p_re*100:7.1f}% {s_re*100:7.1f}% {p_re/max(s_re,1e-9):11.1f}x")

    print("\nleave-one-floor-out on the frozen gate (power if that floor is dropped):")
    rows = []
    for key in FROZEN:
        spec = {k: v for k, v in FROZEN.items() if k != key}
        p, s = score(spec)
        rows.append((key, p, s))
    for key, p, s in sorted(rows, key=lambda r: -r[1]):
        print(f"  drop {key:30s} power {p*100:6.1f}%  size {s*100:5.1f}%")

    payload = {
        "window_days": WINDOW_DAYS,
        "development_window_distribution": dist,
        "frozen_gate": {"power": p_frozen, "size": s_frozen},
        "respec_gate": {"power": p_re, "size": s_re},
        "respec_spec": {k: list(v) for k, v in RESPEC.items()},
        "leave_one_floor_out": {k: {"power": p, "size": s} for k, p, s in rows},
        "disclosure": "thresholds read off consumed TRAIN windows; size measured on a zero-alpha null",
    }
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
