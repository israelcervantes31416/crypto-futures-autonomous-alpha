"""Size gross against the DISTRIBUTION of drawdown, not one realised path.

The risk-budget derivation picks the largest gross at which all twenty floors
pass, and that lands on 0.70 with a drawdown of 9.99% against a 10% floor. Zero
headroom. The flaw is mine: the frozen floor tests the single realised maximum
drawdown of one five-year path, and the maximum of one path is a downward-biased
estimate of what the next five years can produce. Sizing to it guarantees a
breach on any degradation.

The honest question is distributional: at each gross, what does the max-drawdown
distribution look like over resampled five-year paths, and where does its upper
tail sit against the 10% budget? A stationary bootstrap preserves the volatility
clustering that drives drawdown, which an iid resample would destroy and would
make drawdown look far tamer than it is.

Declared rule, fixed before reading any number: the operating gross is the
largest on the ladder whose bootstrapped **95th percentile** max drawdown stays
within the 10% budget. That leaves the realised path comfortably inside the floor
by construction rather than sitting on it. TRAIN only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

import claude_l021_independent_replay as rep
from claude_l021_independent_replay import Scenario, load_panel, run

LOOKBACK, HOLD = 14, 5
GROSS_LADDER = [0.25, 0.30, 0.35, 0.40, 0.50]
DRAWDOWN_BUDGET = 0.10
DRAWS = 2000
BLOCK_DAYS = 20          # drawdown is driven by clustered stress, so blocks matter
SEED = 20260802


def max_drawdown(pnl: np.ndarray, capital: float) -> float:
    equity = np.cumsum(pnl)
    peak = np.maximum.accumulate(np.concatenate([[0.0], equity]))[1:]
    return float(np.max(peak - equity)) / capital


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
    ap.add_argument("--out", default=None)
    ap.add_argument("--draws", type=int, default=DRAWS)
    args = ap.parse_args()

    panel = load_panel()
    original = rep.GROSS_FRACTION_RISK_ON
    rng = np.random.default_rng(SEED)
    rows = []

    print(f"{'gross':>6s} {'ann%':>7s} {'realised DD%':>13s} {'boot p50':>9s} {'boot p95':>9s} "
          f"{'boot p99':>9s} {'P(DD>10%)':>10s} {'verdict':>9s}")
    for gross in GROSS_LADDER:
        rep.GROSS_FRACTION_RISK_ON = gross
        r = run(panel, Scenario("BASELINE_100K"), lookback_days=LOOKBACK,
                hold_days=HOLD, causal_volume=True)
        pnl = r["_daily_pnl"]
        cap = r["capital"]
        realised = r["max_drawdown_fraction"]
        n = len(pnl)

        boots = np.empty(args.draws)
        for d in range(args.draws):
            boots[d] = max_drawdown(pnl[stationary_indices(n, BLOCK_DAYS, rng)], cap)
        p50, p95, p99 = np.percentile(boots, [50, 95, 99])
        breach = float((boots > DRAWDOWN_BUDGET).mean())
        ok = p95 <= DRAWDOWN_BUDGET
        rows.append({"gross": gross, "annualized_return": r["annualized_return"],
                     "sharpe": r["daily_sharpe"], "realised_drawdown": realised,
                     "boot_p50": float(p50), "boot_p95": float(p95), "boot_p99": float(p99),
                     "prob_breach_budget": breach, "within_budget_at_p95": bool(ok)})
        print(f"{gross:6.2f} {r['annualized_return']*100:6.2f}% {realised*100:12.2f}% "
              f"{p50*100:8.2f}% {p95*100:8.2f}% {p99*100:8.2f}% {breach*100:9.1f}% "
              f"{'PASS' if ok else 'FAIL':>9s}")

    rep.GROSS_FRACTION_RISK_ON = original

    ok_rows = [r for r in rows if r["within_budget_at_p95"]]
    if ok_rows:
        best = max(ok_rows, key=lambda r: r["gross"])
        base = rows[0]
        print(f"\noperating gross under the declared p95 rule: {best['gross']:.2f}")
        print(f"  annualised {best['annualized_return']*100:.2f}% against "
              f"{base['annualized_return']*100:.2f}% at the inherited 0.50")
        print(f"  realised drawdown {best['realised_drawdown']*100:.2f}%, "
              f"p95 {best['boot_p95']*100:.2f}%, p99 {best['boot_p99']*100:.2f}%")
        print(f"  probability a five-year path breaches the 10% budget: "
              f"{best['prob_breach_budget']*100:.1f}%")
    else:
        print("\nno gross on the ladder keeps the p95 drawdown inside the budget")

    print("\nThe realised drawdown of a single path understates the distribution, so a")
    print("gross chosen by the realised maximum alone sits on the floor with no margin.")

    if args.out:
        Path(args.out).write_text(
            json.dumps({"rule": "largest gross whose bootstrapped p95 max drawdown <= 10%",
                        "drawdown_budget": DRAWDOWN_BUDGET, "draws": args.draws,
                        "block_days": BLOCK_DAYS, "rows": rows}, indent=2, sort_keys=True),
            encoding="utf-8")


if __name__ == "__main__":
    main()
