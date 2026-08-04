"""White's Reality Check over the whole horizon grid, with a stationary bootstrap.

The horizon sweep found a broad ridge at lookback 14-28 days with holds of 3-10
days that beats the corner all 23 lineages sat in. Reading the best cell off that
sweep is selection, and the naive best-of-K adjustment used earlier in this
project is wrong here for a specific reason: adjacent cells of an (L, H) grid are
massively correlated, so treating 172 configurations as 172 independent tries
enormously overstates the penalty. The same criticism applies retrospectively to
the K=23 figure computed for Lineage-021.

White's Reality Check handles this properly. Under a null where every
configuration has zero expected return, resample the data with a stationary
bootstrap that preserves serial dependence, recompute every configuration on each
resample, and take the maximum. The distribution of that maximum already contains
the correlation structure of the search, so no assumption about effective K is
needed.

Reports the reality-check p-value for the best configuration and, as a by-product,
an empirical estimate of the effective number of independent tries the grid really
represents. TRAIN only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import ANNUALIZATION_DAYS, LEGS_PER_SIDE, load_panel

LOOKBACKS = [1, 2, 3, 5, 7, 10, 14, 21, 28, 45, 60, 90]
HOLDS = [1, 2, 3, 5, 7, 10, 14, 21, 28, 45, 60, 90]
COST_BPS_PER_SIDE = 5.5 + 1.0 + 1.5
BOOTSTRAP_DRAWS = 2000
SEED = 20260802


def build_series(panel: dict) -> tuple[list[tuple[int, int]], np.ndarray]:
    """Daily net PnL series for every (lookback, hold) configuration.

    A book with hold H carries H overlapping vintages, so its weight on day t is
    the average of the baskets formed on days t-H..t-1. Costs are charged on the
    realised change in weights, which is what a netted account actually trades.
    """
    px = panel["execution_open"][:, :, 0]
    px = np.where(np.isfinite(px) & (px > 0), px, np.nan)
    member = panel["membership"]
    n_days, n_sym = px.shape

    with np.errstate(invalid="ignore", divide="ignore"):
        ret = px[1:] / px[:-1] - 1.0
    ret = np.nan_to_num(ret, nan=0.0)

    baskets = {}
    for L in LOOKBACKS:
        b = np.zeros((n_days, n_sym))
        for t in range(L + 1, n_days):
            with np.errstate(invalid="ignore", divide="ignore"):
                sig = px[t - 1] / px[t - 1 - L] - 1.0      # causal: ends before the fill
            ok = member[t] & np.isfinite(sig) & np.isfinite(px[t])
            idx = np.nonzero(ok)[0]
            if idx.size < 2 * LEGS_PER_SIDE:
                continue
            order = idx[np.argsort(sig[idx], kind="stable")]
            b[t, order[-LEGS_PER_SIDE:]] = 0.5 / LEGS_PER_SIDE
            b[t, order[:LEGS_PER_SIDE]] = -0.5 / LEGS_PER_SIDE
        baskets[L] = b

    configs, series = [], []
    for L in LOOKBACKS:
        b = baskets[L]
        csum = np.cumsum(np.vstack([np.zeros((1, n_sym)), b]), axis=0)
        for H in HOLDS:
            w = np.zeros((n_days, n_sym))
            w[H:] = (csum[H:-1] - csum[:-H - 1]) / H if H < n_days else 0.0
            gross_pnl = (w[:-1] * ret).sum(axis=1)
            turn = np.abs(np.diff(w, axis=0, prepend=np.zeros((1, n_sym)))).sum(axis=1)
            cost = turn * COST_BPS_PER_SIDE / 1e4
            configs.append((L, H))
            series.append(gross_pnl - cost[:-1])
    return configs, np.array(series)


def stationary_bootstrap_indices(n: int, block: int, rng) -> np.ndarray:
    """Politis-Romano: geometric block lengths preserve serial dependence."""
    idx = np.empty(n, dtype=np.int64)
    p = 1.0 / block
    i = rng.integers(n)
    for k in range(n):
        idx[k] = i
        if rng.random() < p:
            i = rng.integers(n)
        else:
            i = (i + 1) % n
    return idx


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--draws", type=int, default=BOOTSTRAP_DRAWS)
    args = ap.parse_args()

    panel = load_panel()
    configs, series = build_series(panel)
    n_cfg, n_days = series.shape
    years = n_days / ANNUALIZATION_DAYS

    mean = series.mean(axis=1)
    sd = series.std(axis=1, ddof=1)
    sharpe = mean / sd * np.sqrt(ANNUALIZATION_DAYS)
    best = int(np.argmax(sharpe))
    bL, bH = configs[best]

    print(f"{n_cfg} configurations, {n_days} days, {years:.2f} years")
    print(f"best by Sharpe: L={bL} H={bH}  Sharpe {sharpe[best]:.3f}  "
          f"annualised {mean[best]*ANNUALIZATION_DAYS*100:.2f}%  t={sharpe[best]*np.sqrt(years):.2f}")

    order = np.argsort(sharpe)[::-1][:8]
    print("\ntop configurations by Sharpe (a broad ridge, not an isolated peak)")
    print(f"{'L':>4s} {'H':>4s} {'Sharpe':>8s} {'ann %':>8s}")
    for i in order:
        L, H = configs[i]
        print(f"{L:4d} {H:4d} {sharpe[i]:8.3f} {mean[i]*ANNUALIZATION_DAYS*100:7.2f}%")

    # Reality check: null of zero expected return for every configuration.
    centred = series - mean[:, None]
    rng = np.random.default_rng(SEED)
    block = 10
    max_null = np.empty(args.draws)
    for d in range(args.draws):
        idx = stationary_bootstrap_indices(n_days, block, rng)
        boot = centred[:, idx]
        bs = boot.mean(axis=1) / boot.std(axis=1, ddof=1) * np.sqrt(ANNUALIZATION_DAYS)
        max_null[d] = bs.max()

    p_reality = float((max_null >= sharpe[best]).mean())
    p_single = float((max_null[:1] * 0 + 1).mean())  # placeholder, replaced below

    # Single-configuration p for the same statistic, no search adjustment.
    single_null = np.empty(args.draws)
    for d in range(args.draws):
        idx = stationary_bootstrap_indices(n_days, block, rng)
        b = centred[best, idx]
        single_null[d] = b.mean() / b.std(ddof=1) * np.sqrt(ANNUALIZATION_DAYS)
    p_single = float((single_null >= sharpe[best]).mean())

    print(f"\nstationary bootstrap, {args.draws:,} draws, expected block {block} days")
    print(f"  single-configuration p (no search adjustment)  {p_single:.4f}")
    print(f"  White reality-check p (whole grid searched)    {p_reality:.4f}")
    print(f"  mean of the null maximum Sharpe                {max_null.mean():.3f}")
    print(f"  95th percentile of the null maximum            {np.percentile(max_null, 95):.3f}")

    # What effective independent K would reproduce this reality-check p?
    eff_k = np.log1p(-p_reality) / np.log1p(-p_single) if 0 < p_single < 1 and p_reality < 1 else float("nan")
    print(f"\n  effective independent tries implied by the grid {eff_k:.1f}")
    print(f"  (the grid contains {n_cfg} cells, so correlation absorbs most of the search)")

    payload = {
        "configurations": n_cfg,
        "days": n_days,
        "best": {"lookback": bL, "hold": bH, "sharpe": float(sharpe[best]),
                 "annualized_pct": float(mean[best] * ANNUALIZATION_DAYS * 100)},
        "p_single_configuration": p_single,
        "p_white_reality_check": p_reality,
        "null_max_sharpe_mean": float(max_null.mean()),
        "null_max_sharpe_p95": float(np.percentile(max_null, 95)),
        "effective_independent_tries": float(eff_k),
        "bootstrap_draws": args.draws,
        "expected_block_days": block,
        "cost_bps_per_side": COST_BPS_PER_SIDE,
        "note": "spread-level series with linear costs; no impact, funding or participation cap",
    }
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
