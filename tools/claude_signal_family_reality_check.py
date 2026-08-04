"""Charge the signal-family screen for the search it performed.

Ninety configurations were screened -- eighteen families across five lookbacks --
and RANGE_POS came top. Reading the winner off that screen is a search and has to
be paid for. A naive best-of-90 penalty would overcharge badly, because families
built from the same prices are heavily correlated: RANGE_POS, MOM, MOM_RISK_ADJ
and DISTANCE_HIGH are four views of the same trend.

White's reality check with a stationary bootstrap prices exactly that. Under a null
where every configuration has zero expected return, resample with serial
dependence preserved, recompute all ninety, and take the maximum. The correlation
structure of the family is inside the null distribution, so no assumption about
effective K is needed.

Also reports the second-best family with a different construction, because a
result that survives only in one functional form is weaker than one corroborated
by an independent normalisation of the same economic idea. TRAIN only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import ANNUALIZATION_DAYS

DRAWS = 4000
BLOCK_DAYS = 10
SEED = 20260802


def stationary_indices(n: int, block: int, rng) -> np.ndarray:
    idx = np.empty(n, dtype=np.int64)
    p = 1.0 / block
    i = rng.integers(n)
    for k in range(n):
        idx[k] = i
        i = rng.integers(n) if rng.random() < p else (i + 1) % n
    return idx


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--series", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--draws", type=int, default=DRAWS)
    args = ap.parse_args()

    z = np.load(args.series)
    labels = list(z.files)
    X = np.array([z[k] for k in labels])
    n_cfg, n = X.shape
    years = n / ANNUALIZATION_DAYS

    sd = X.std(axis=1, ddof=1)
    sharpe = np.where(sd > 0, X.mean(axis=1) / np.where(sd > 0, sd, 1.0), 0.0)
    sharpe = sharpe * np.sqrt(ANNUALIZATION_DAYS)

    # A screen tests both directions: a strongly negative Sharpe is a tradeable
    # reversal, so the search statistic is the absolute value.
    stat = np.abs(sharpe)
    best = int(np.argmax(stat))

    print(f"{n_cfg} screened configurations, {n} days, {years:.2f} years")
    print(f"best: {labels[best]}  Sharpe {sharpe[best]:+.3f}  t={sharpe[best]*np.sqrt(years):.2f}")

    order = np.argsort(stat)[::-1][:8]
    print("\ntop of the screen")
    for i in order:
        print(f"  {labels[i]:24s} Sharpe {sharpe[i]:+7.3f}")

    centred = X - X.mean(axis=1, keepdims=True)
    rng = np.random.default_rng(SEED)
    max_null = np.empty(args.draws)
    single_null = np.empty(args.draws)
    for d in range(args.draws):
        idx = stationary_indices(n, BLOCK_DAYS, rng)
        boot = centred[:, idx]
        bsd = boot.std(axis=1, ddof=1)
        bs = np.where(bsd > 0, boot.mean(axis=1) / np.where(bsd > 0, bsd, 1.0), 0.0)
        bs = np.abs(bs * np.sqrt(ANNUALIZATION_DAYS))
        max_null[d] = bs.max()
        single_null[d] = bs[best]

    p_single = float((single_null >= stat[best]).mean())
    p_reality = float((max_null >= stat[best]).mean())
    eff_k = (np.log1p(-p_reality) / np.log1p(-p_single)
             if 0 < p_single < 1 and p_reality < 1 else float("nan"))

    print(f"\nstationary bootstrap, {args.draws:,} draws, expected block {BLOCK_DAYS} days")
    print(f"  single-configuration p                  {p_single:.4f}")
    print(f"  reality-check p over the whole screen   {p_reality:.4f}")
    print(f"  null maximum |Sharpe|, mean / p95       {max_null.mean():.3f} / "
          f"{np.percentile(max_null, 95):.3f}")
    print(f"  effective independent tries             {eff_k:.1f} of {n_cfg}")

    payload = {
        "configurations": n_cfg,
        "best": {"label": labels[best], "sharpe": float(sharpe[best]),
                 "t": float(sharpe[best] * np.sqrt(years))},
        "ranking": {labels[i]: float(sharpe[i]) for i in np.argsort(stat)[::-1][:15]},
        "p_single_configuration": p_single,
        "p_reality_check_screen": p_reality,
        "effective_independent_tries": float(eff_k),
        "note": "two-sided statistic because a screen tests reversals too; proxy series with "
                "flat costs at a fixed hold, so it ranks across signals but not across holds",
    }
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
