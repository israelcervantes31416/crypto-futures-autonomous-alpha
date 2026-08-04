"""Reality check over the FULL-ENGINE search, replacing the proxy version.

The first reality check ran on a tail-spread proxy with a flat 16 bp cost: no
market impact, no liquidity bound, no 16-slice execution, no funding, no overlay.
That proxy systematically undercharges high-turnover configurations, and it shows
-- the proxy ranked lookback 14 / hold 1 highest, while the full engine puts it at
6.18% and Sharpe 0.769 against 9.79% and 1.189 for hold 5. The proxy misranks the
very axis being searched, so its p-value of 0.187 was attached to the wrong
object. MISSION-06 section 8.5 anticipated this.

Selection happened over configurations replayed through the promotable engine, so
that is the correct set to bootstrap. Every configuration here carries real
impact, liquidity bounds, participation caps, funding, netting, the overlay and
the fail-closed gap policy, and each is replayed with causal volume sizing.

Caveat kept in view: the 144-cell proxy map narrowed the field before the engine
ran, so the honest penalty is somewhat larger than what a bootstrap over these
configurations alone can show. TRAIN only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import ANNUALIZATION_DAYS, Scenario, load_panel, run

# Every (lookback, hold) pair this project has replayed through the full engine.
EVALUATED = [
    (7, 14), (10, 1), (10, 10), (10, 14), (14, 1), (14, 2), (14, 3), (14, 5),
    (14, 10), (14, 14), (21, 1), (21, 2), (21, 5), (21, 7), (21, 10),
    (28, 1), (28, 2), (28, 3), (28, 5), (28, 7),
]
BOOTSTRAP_DRAWS = 2000
BLOCK_DAYS = 10
SEED = 20260802


def stationary_bootstrap_indices(n: int, block: int, rng) -> np.ndarray:
    idx = np.empty(n, dtype=np.int64)
    p = 1.0 / block
    i = rng.integers(n)
    for k in range(n):
        idx[k] = i
        i = rng.integers(n) if rng.random() < p else (i + 1) % n
    return idx


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--draws", type=int, default=BOOTSTRAP_DRAWS)
    args = ap.parse_args()

    panel = load_panel()
    series, labels = [], []
    print(f"replaying {len(EVALUATED)} configurations through the full engine")
    for lookback, hold in EVALUATED:
        r = run(panel, Scenario("BASELINE_100K"), lookback_days=lookback,
                hold_days=hold, causal_volume=True)
        series.append(r["_daily_pnl"])
        labels.append((lookback, hold))
        print(f"  L={lookback:2d} H={hold:2d}  {r['annualized_return']*100:6.2f}%  "
              f"Sharpe {r['daily_sharpe']:.3f}")

    n = min(len(s) for s in series)
    X = np.array([s[-n:] for s in series])
    years = n / ANNUALIZATION_DAYS
    sharpe = X.mean(axis=1) / X.std(axis=1, ddof=1) * np.sqrt(ANNUALIZATION_DAYS)
    best = int(np.argmax(sharpe))

    print(f"\nbest: L={labels[best][0]} H={labels[best][1]}  Sharpe {sharpe[best]:.3f}  "
          f"t={sharpe[best]*np.sqrt(years):.2f}")

    centred = X - X.mean(axis=1, keepdims=True)
    rng = np.random.default_rng(SEED)
    max_null = np.empty(args.draws)
    single_null = np.empty(args.draws)
    for d in range(args.draws):
        idx = stationary_bootstrap_indices(n, BLOCK_DAYS, rng)
        boot = centred[:, idx]
        bs = boot.mean(axis=1) / boot.std(axis=1, ddof=1) * np.sqrt(ANNUALIZATION_DAYS)
        max_null[d] = bs.max()
        single_null[d] = bs[best]

    p_single = float((single_null >= sharpe[best]).mean())
    p_reality = float((max_null >= sharpe[best]).mean())
    eff_k = (np.log1p(-p_reality) / np.log1p(-p_single)
             if 0 < p_single < 1 and p_reality < 1 else float("nan"))

    print(f"\nstationary bootstrap, {args.draws:,} draws, expected block {BLOCK_DAYS} days")
    print(f"  single-configuration p                     {p_single:.4f}")
    print(f"  reality-check p over the engine search     {p_reality:.4f}")
    print(f"  null maximum Sharpe, mean / p95            {max_null.mean():.3f} / "
          f"{np.percentile(max_null, 95):.3f}")
    print(f"  effective independent tries                {eff_k:.1f} of {len(labels)}")
    print("\nThe proxy map narrowed the field before the engine ran, so the true")
    print("penalty is larger than a bootstrap over these configurations alone shows.")

    payload = {
        "configurations": [list(lbl) for lbl in labels],
        "sharpe": {f"{a}_{b}": float(s) for (a, b), s in zip(labels, sharpe)},
        "best": {"lookback": labels[best][0], "hold": labels[best][1],
                 "sharpe": float(sharpe[best]), "t": float(sharpe[best] * np.sqrt(years))},
        "p_single_configuration": p_single,
        "p_reality_check_engine_search": p_reality,
        "effective_independent_tries": float(eff_k),
        "supersedes": "m03_white_reality_check.json, which used a tail-spread proxy that "
                      "undercharges high-turnover configurations and misranked hold 1 first",
        "caveat": "the 144-cell proxy map narrowed the field first, so the honest penalty is larger",
    }
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
