"""Do the conditioners predict the edge's MEAN or its SHARPE?

Lineage-025 sized on three conditioners that are genuinely predictive of the
realised tail spread -- IDIO_SHARE reaches monotonicity 0.97 with a +503 bp
out-of-sample quintile gap -- and it still lost to the crude binary overlay at both
matched exposure and matched risk.

The mechanical hypothesis is that the earlier quintile map measured only the MEAN
of the tail spread. If the spread's volatility rises with the conditioner just as
fast as its mean does, then sizing up on high conviction buys proportionally more
variance and cannot improve risk-adjusted return. High idiosyncratic share means
high cross-sectional dispersion, which is exactly a high-variance state.

This measures mean, stdev and the ratio per quintile. A flat ratio means these
conditioners can never help Sharpe no matter how they are combined, and any future
conditional architecture has to find variables that predict risk-adjusted edge
rather than raw edge. TRAIN only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_conditional_edge_map import N_BUCKETS, RATIONALES, build
from claude_l021_independent_replay import load_panel


def profile(rows, name):
    v = np.array([r[name] for r in rows], dtype=float)
    y = np.array([r["target"] for r in rows], dtype=float)
    ok = np.isfinite(v) & np.isfinite(y)
    if ok.sum() < 200:
        return None
    v, y = v[ok], y[ok]
    edges = np.quantile(v, np.linspace(0, 1, N_BUCKETS + 1))
    means, sds, ratios = [], [], []
    for i in range(N_BUCKETS):
        lo, hi = edges[i], edges[i + 1]
        sel = (v >= lo) & (v <= hi) if i == N_BUCKETS - 1 else (v >= lo) & (v < hi)
        if sel.sum() < 20:
            return None
        m, s = float(y[sel].mean()), float(y[sel].std(ddof=1))
        means.append(m)
        sds.append(s)
        ratios.append(m / s if s > 0 else np.nan)
    r = np.array(ratios)
    mono_mean = float(np.corrcoef(np.arange(N_BUCKETS), means)[0, 1])
    mono_ratio = (float(np.corrcoef(np.arange(N_BUCKETS), r)[0, 1])
                  if np.isfinite(r).all() else np.nan)
    return {"mean_bp": [x * 1e4 for x in means], "stdev_bp": [x * 1e4 for x in sds],
            "ratio": ratios, "monotonicity_mean": mono_mean,
            "monotonicity_ratio": mono_ratio,
            "ratio_top_minus_bottom": float(r[-1] - r[0])}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    panel = load_panel()
    rows, _ = build(panel)
    print(f"{len(rows)} decision days\n")
    print(f"{'conditioner':20s} {'mono(mean)':>11s} {'mono(ratio)':>12s} "
          f"{'Q1 m/s':>8s} {'Q5 m/s':>8s} {'delta':>8s}")
    out = {}
    for name in RATIONALES:
        p = profile(rows, name)
        if not p:
            continue
        out[name] = p
        print(f"{name:20s} {p['monotonicity_mean']:11.2f} {p['monotonicity_ratio']:12.2f} "
              f"{p['ratio'][0]:8.3f} {p['ratio'][-1]:8.3f} {p['ratio_top_minus_bottom']:8.3f}")

    print("\nper-quintile detail for the three Lineage-025 conditioners")
    for name in ("IDIO_SHARE", "LIQUIDITY_STATE", "MKT_VOL"):
        p = out.get(name)
        if not p:
            continue
        print(f"\n  {name}")
        print(f"    {'quintile':>9s} {'mean bp':>9s} {'stdev bp':>10s} {'mean/stdev':>11s}")
        for i in range(N_BUCKETS):
            print(f"    {'Q'+str(i+1):>9s} {p['mean_bp'][i]:9.1f} {p['stdev_bp'][i]:10.1f} "
                  f"{p['ratio'][i]:11.3f}")

    strong = [k for k, v in out.items()
              if np.isfinite(v["monotonicity_ratio"]) and abs(v["monotonicity_ratio"]) > 0.7
              and abs(v["ratio_top_minus_bottom"]) > 0.05]
    print(f"\nconditioners monotone in the RATIO, not just the mean: {len(strong)}")
    for s in strong:
        print(f"  {s}: {RATIONALES[s]}")
    if not strong:
        print("  none -- these variables predict how much the edge pays, not how")
        print("  favourably it pays per unit of risk, so sizing on them cannot lift Sharpe")

    if args.out:
        Path(args.out).write_text(json.dumps({"conditioners": out, "ratio_monotone": strong},
                                             indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
