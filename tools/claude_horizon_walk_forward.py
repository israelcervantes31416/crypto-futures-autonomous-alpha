"""Apply to my own horizon discovery the test that just killed RANGE_POS.

The signal screen had zero walk-forward skill: rank correlation between in-sample
and out-of-sample Sharpe was -0.016 and its blind pick lost money. The horizon map
is a different procedure but there is no entitlement to assume it is better, and
Lineage-024 was selected by it. If the horizon search also has no walk-forward
skill then Lineage-024's advantage over Lineage-021 is not selectable either, and
the standing candidate rests on nothing.

Unlike the signal screen this runs through the **full engine**, because the
tail-spread proxy demonstrably misranks across holds and hold is the axis being
searched here. Twenty (lookback, hold) pairs, each replayed with real costs,
liquidity bounds, participation caps, impact, funding, netting, the overlay, the
fail-closed gap policy and causal volume sizing.

Declared before reading anything: select on 2020-01-01 through 2022-12-31,
evaluate on 2023 onward. Whatever the search picks on the first window is what
gets judged on the second, including if that is not (14, 5).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import ANNUALIZATION_DAYS, Scenario, load_panel, run

EVALUATED = [
    (7, 14), (10, 1), (10, 10), (10, 14), (14, 1), (14, 2), (14, 3), (14, 5),
    (14, 10), (14, 14), (21, 1), (21, 2), (21, 5), (21, 7), (21, 10),
    (28, 1), (28, 2), (28, 3), (28, 5), (28, 7),
]
SPLIT_DATE = np.datetime64("2023-01-01")


def sharpe(x: np.ndarray) -> float:
    sd = x.std(ddof=1)
    return float(x.mean() / sd * np.sqrt(ANNUALIZATION_DAYS)) if sd > 0 and len(x) > 1 else 0.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    panel = load_panel()
    rows = []
    for lookback, hold in EVALUATED:
        r = run(panel, Scenario("BASELINE_100K"), lookback_days=lookback,
                hold_days=hold, causal_volume=True)
        pnl = r["_daily_pnl"]
        days = r["_days"].astype("datetime64[ms]").astype("datetime64[D]")
        k = int(np.searchsorted(days, SPLIT_DATE))
        cap = r["capital"]
        rows.append({
            "lookback": lookback, "hold": hold,
            "in_sample": sharpe(pnl[:k]), "out_sample": sharpe(pnl[k:]),
            "out_annualized": float(pnl[k:].sum() / cap / (len(pnl[k:]) / ANNUALIZATION_DAYS)),
            "full_sample": r["daily_sharpe"],
        })
        print(f"  L={lookback:2d} H={hold:2d}  in {rows[-1]['in_sample']:+.3f}  "
              f"OUT {rows[-1]['out_sample']:+.3f}  ({rows[-1]['out_annualized']*100:6.2f}%)")

    ranked = sorted(rows, key=lambda r: -r["in_sample"])
    pick = ranked[0]
    incumbent = next(r for r in rows if (r["lookback"], r["hold"]) == (7, 14))
    standing = next(r for r in rows if (r["lookback"], r["hold"]) == (14, 5))

    print(f"\n{'rank':>4s} {'L':>3s} {'H':>3s} {'in-sample':>10s} {'OUT-SAMPLE':>11s} {'out ann%':>9s}")
    for i, r in enumerate(ranked[:8], 1):
        print(f"{i:4d} {r['lookback']:3d} {r['hold']:3d} {r['in_sample']:10.3f} "
              f"{r['out_sample']:11.3f} {r['out_annualized']*100:8.2f}%")

    corr = float(np.corrcoef([r["in_sample"] for r in rows],
                             [r["out_sample"] for r in rows])[0, 1])
    top5 = ranked[:5]
    rest = ranked[5:]

    print(f"\nblind pick on the first window: L={pick['lookback']} H={pick['hold']}")
    print(f"  out-of-sample Sharpe {pick['out_sample']:+.3f} ({pick['out_annualized']*100:.2f}% annual)")
    print(f"Lineage-021 (7,14):   out-of-sample {incumbent['out_sample']:+.3f} "
          f"({incumbent['out_annualized']*100:.2f}%)")
    print(f"Lineage-024 (14,5):   out-of-sample {standing['out_sample']:+.3f} "
          f"({standing['out_annualized']*100:.2f}%)")
    print(f"\nin-sample / out-of-sample Sharpe correlation across {len(rows)} configs: {corr:+.3f}")
    print(f"mean out-of-sample Sharpe, top five in-sample: "
          f"{np.mean([r['out_sample'] for r in top5]):+.3f}")
    print(f"mean out-of-sample Sharpe, remaining {len(rest)}: "
          f"{np.mean([r['out_sample'] for r in rest]):+.3f}")
    print(f"positive out-of-sample: {sum(1 for r in rows if r['out_sample'] > 0)}/{len(rows)}")

    payload = {"split_date": str(SPLIT_DATE), "rows": rows, "blind_pick": pick,
               "lineage_021": incumbent, "lineage_024": standing,
               "in_out_correlation": corr,
               "mean_out_top5": float(np.mean([r["out_sample"] for r in top5])),
               "mean_out_rest": float(np.mean([r["out_sample"] for r in rest]))}
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
