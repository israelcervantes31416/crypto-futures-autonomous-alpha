"""Does the screening procedure generalise, or does it just fit five years?

The 90-configuration screen put RANGE_POS on top, but its reality-check p over the
whole screen is 0.32: the winner does not clear a best-of-90 null. Four distinct
normalised-trend constructions all beating raw momentum is a pattern that a
single-cell reality check cannot price, but that pattern was spotted after the
fact, so it cannot be claimed as evidence either.

The question that can be answered without any sealed data is different and
better: **would the screen, run blind on the first years, have chosen a signal
that then worked on the later ones?** That tests the procedure rather than the
cell, and the later years are untouched by the selection.

The split is declared before any result is read: select on 2020-01-01 through
2022-12-31, evaluate on 2023-01-01 onward, no peeking either way. Whatever the
screen picks on the first window is what gets evaluated on the second -- including
if it picks something disappointing. Raw momentum is carried through as the
incumbent control.

This is out-of-sample only with respect to the signal search. Both windows are
inside B24 TRAIN, which the project has used before, so it is a test of
generalisation and not a clean holdout.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import ANNUALIZATION_DAYS, load_panel
from claude_signal_factory import HOLD, LOOKBACKS, build_signals, evaluate

SPLIT_DATE = np.datetime64("2023-01-01")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    panel = load_panel()
    px = panel["execution_open"][:, :, 0]
    px = np.where(np.isfinite(px) & (px > 0), px, np.nan)
    member = panel["membership"]
    dates = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = np.nan_to_num(px[1:] / px[:-1] - 1.0, nan=0.0)

    split = int(np.searchsorted(dates, SPLIT_DATE))
    print(f"select on days 0..{split - 1} ({dates[0]} .. {dates[split - 1]})")
    print(f"evaluate on days {split}.. ({dates[split]} .. {dates[-1]})\n")

    def sharpe_of(series: np.ndarray) -> float:
        sd = series.std(ddof=1)
        return float(series.mean() / sd * np.sqrt(ANNUALIZATION_DAYS)) if sd > 0 else 0.0

    rows = []
    for L in LOOKBACKS:
        sigs = build_signals(panel, L)
        for name, s in sigs.items():
            full = evaluate(s, px, member, ret)["series"]
            rows.append({"family": name, "lookback": L,
                         "in_sample": sharpe_of(full[:split - 1]),
                         "out_sample": sharpe_of(full[split - 1:]),
                         "out_ann": float(full[split - 1:].mean() * ANNUALIZATION_DAYS)})

    ranked = sorted(rows, key=lambda r: -abs(r["in_sample"]))
    pick = ranked[0]
    print(f"{'rank':>4s} {'family':18s} {'L':>3s} {'in-sample':>10s} {'OUT-SAMPLE':>11s} {'out ann%':>9s}")
    for i, r in enumerate(ranked[:10], 1):
        print(f"{i:4d} {r['family']:18s} {r['lookback']:3d} {r['in_sample']:10.3f} "
              f"{r['out_sample']:11.3f} {r['out_ann']*100:8.2f}%")

    mom = [r for r in rows if r["family"] == "MOM"]
    mom_pick = max(mom, key=lambda r: abs(r["in_sample"]))

    print(f"\nthe screen, blind on the first window, picks: "
          f"{pick['family']} L={pick['lookback']}")
    print(f"  in-sample Sharpe  {pick['in_sample']:+.3f}")
    print(f"  OUT-OF-SAMPLE     {pick['out_sample']:+.3f}   ({pick['out_ann']*100:.2f}% annual)")
    print(f"\nincumbent control, best MOM on the same first window: L={mom_pick['lookback']}")
    print(f"  in-sample Sharpe  {mom_pick['in_sample']:+.3f}")
    print(f"  OUT-OF-SAMPLE     {mom_pick['out_sample']:+.3f}   ({mom_pick['out_ann']*100:.2f}% annual)")

    top10 = ranked[:10]
    hit = sum(1 for r in top10 if np.sign(r["out_sample"]) == np.sign(r["in_sample"]))
    corr = float(np.corrcoef([r["in_sample"] for r in rows],
                             [r["out_sample"] for r in rows])[0, 1])
    print(f"\nsign agreement among the top ten in-sample: {hit}/10")
    print(f"rank correlation of in-sample and out-of-sample Sharpe across all "
          f"{len(rows)} configurations: {corr:+.3f}")
    print("\nA procedure that generalises shows a positive correlation and a winner that")
    print("survives. A procedure that only fits shows neither.")

    payload = {"split_date": str(SPLIT_DATE), "hold": HOLD, "rows": rows,
               "screen_pick": pick, "momentum_control": mom_pick,
               "top10_sign_agreement": hit,
               "in_out_correlation": corr}
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
