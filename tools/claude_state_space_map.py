"""Beyond a gate: does the market state predict SIGN, optimal HOLD, and persistence?

Lineage-026 uses idiosyncratic share as an on/off switch, which is the poorest use
of what the measurement showed. The realised 5-day tail spread has mean 101 bp and
standard deviation 796 bp, so it is negative roughly 45% of the time. If any causal
state predicts the SIGN, the response is not to stand down but to invert the book,
which doubles an edge instead of trimming it.

The one-dimensional map found only one meaningfully negative bucket (VOL_CHANGE Q1
at -41 bp). Combinations were never examined, and neither was whether the state
predicts how long the move lasts or whether the state itself can be anticipated.

Three questions, all causal, all walk-forward checked:

  1. do JOINT states isolate regions of negative expected spread
  2. does the optimal holding horizon depend on the state
  3. is the state persistent enough to be anticipated rather than merely observed

A cell only counts if its sign transfers between 2020-2022 and 2023-2024. With 9 or
16 cells the per-cell sample is small, so anything that fails transfer is noise.
TRAIN only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import LEGS_PER_SIDE, RISK_WINDOW_DAYS, load_panel

LOOKBACK = 14
HOLDS = [1, 2, 3, 5, 10, 14, 21]
SPLIT_DATE = np.datetime64("2023-01-01")


def build(panel: dict):
    close = panel["close"]
    member = panel["membership"]
    px = panel["execution_open"][:, :, 0]
    px = np.where(np.isfinite(px) & (px > 0), px, np.nan)
    n_days = close.shape[0]

    with np.errstate(invalid="ignore", divide="ignore"):
        ret1 = close / np.roll(close, 1, axis=0) - 1.0
        logret = np.log(close / np.roll(close, 1, axis=0))
    ret1[0] = np.nan
    logret[0] = np.nan
    market = np.nanmedian(np.where(member & np.isfinite(logret), logret, np.nan), axis=1)

    rows = []
    for t in range(70, n_days - max(HOLDS)):
        s = t - 1
        with np.errstate(invalid="ignore", divide="ignore"):
            mom = close[s] / close[s - LOOKBACK] - 1.0
        elig = member[t] & np.isfinite(mom) & np.isfinite(px[t])
        idx = np.nonzero(elig)[0]
        if idx.size < 2 * LEGS_PER_SIDE:
            continue
        order = idx[np.argsort(mom[idx], kind="stable")]
        top, bot = order[-LEGS_PER_SIDE:], order[:LEGS_PER_SIDE]

        block = ret1[s - RISK_WINDOW_DAYS + 1:s + 1][:, idx]
        good = np.isfinite(block).all(axis=0)
        if good.sum() < 6:
            continue
        cm = np.corrcoef(block[:, good].T)
        idio = 1.0 - float(np.nanmean(cm[np.triu_indices_from(cm, k=1)]))

        win = market[s - RISK_WINDOW_DAYS + 1:s + 1]
        if not np.isfinite(win).all():
            continue
        mvol = float(np.std(win, ddof=1) * np.sqrt(365.25))

        spreads = {}
        for h in HOLDS:
            with np.errstate(invalid="ignore", divide="ignore"):
                fwd = px[t + h] / px[t] - 1.0
            v = float(np.nanmean(fwd[top]) - np.nanmean(fwd[bot]))
            if np.isfinite(v):
                spreads[h] = v
        if len(spreads) != len(HOLDS):
            continue
        rows.append({"t": t, "idio": idio, "mvol": mvol, **{f"h{h}": spreads[h] for h in HOLDS}})
    return rows


def terciles(v):
    q = np.quantile(v, [1 / 3, 2 / 3])
    return np.digitize(v, q)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    panel = load_panel()
    rows = build(panel)
    days = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    t_idx = np.array([r["t"] for r in rows])
    early = days[t_idx] < SPLIT_DATE

    idio = np.array([r["idio"] for r in rows])
    mvol = np.array([r["mvol"] for r in rows])
    y5 = np.array([r["h5"] for r in rows])
    bi, bm = terciles(idio), terciles(mvol)
    print(f"{len(rows)} decision days; 5-day spread negative on "
          f"{(y5 < 0).mean()*100:.1f}% of them\n")

    print("=== question 1: do joint idio x volatility states isolate a negative region ===")
    print("mean 5-day spread in bp, full sample / 2020-22 / 2023-24 (n)")
    print(f"{'':14s}" + "".join(f"{'vol '+lbl:>26s}" for lbl in ("low", "mid", "high")))
    cells = {}
    for i, ilbl in enumerate(("idio low", "idio mid", "idio high")):
        line = f"{ilbl:14s}"
        for m in range(3):
            sel = (bi == i) & (bm == m)
            if sel.sum() < 40:
                line += f"{'--':>26s}"
                continue
            full = y5[sel].mean() * 1e4
            e = y5[sel & early].mean() * 1e4 if (sel & early).sum() >= 15 else np.nan
            l = y5[sel & ~early].mean() * 1e4 if (sel & ~early).sum() >= 15 else np.nan
            cells[f"{i}_{m}"] = {"full_bp": float(full), "in_bp": float(e), "out_bp": float(l),
                                 "n": int(sel.sum()),
                                 "sign_transfers": bool(np.isfinite(e) and np.isfinite(l)
                                                        and np.sign(e) == np.sign(l))}
            line += f"{full:8.0f} /{e:7.0f} /{l:7.0f}"
        print(line)

    neg = {k: v for k, v in cells.items()
           if v["full_bp"] < 0 and v["sign_transfers"]}
    print(f"\ncells negative in the full sample AND sign-consistent across windows: {len(neg)}")
    for k, v in neg.items():
        print(f"  cell {k}: {v['full_bp']:.0f} bp full, {v['in_bp']:.0f} / {v['out_bp']:.0f}, n={v['n']}")
    if not neg:
        print("  none -- no joint state flips the sign reliably, so inverting the book")
        print("  has nothing to trigger on")

    print("\n=== question 2: does the optimal holding horizon depend on idio state ===")
    print(f"{'state':12s} {'n':>5s}" + "".join(f"{'h'+str(h):>9s}" for h in HOLDS))
    hold_rows = {}
    for i, lbl in enumerate(("idio low", "idio mid", "idio high")):
        sel = bi == i
        # Per-day-of-exposure spread, so horizons are comparable.
        per_day = [float(np.mean([r[f"h{h}"] for r, s in zip(rows, sel) if s]) / h * 1e4)
                   for h in HOLDS]
        best = HOLDS[int(np.argmax(per_day))]
        hold_rows[lbl] = {"per_day_bp": per_day, "best_hold": best, "n": int(sel.sum())}
        print(f"{lbl:12s} {sel.sum():5d}" + "".join(f"{v:9.1f}" for v in per_day)
              + f"   best h={best}")

    best_by_state = {k: v["best_hold"] for k, v in hold_rows.items()}
    print(f"\nbest hold per state: {best_by_state}")
    if len(set(best_by_state.values())) == 1:
        print("  the optimal horizon does not move with the state, so a state-dependent")
        print("  hold has nothing to exploit")

    print("\n=== question 3: is the state persistent enough to anticipate ===")
    for name, v in (("idio", idio), ("mvol", mvol)):
        ac = [float(np.corrcoef(v[:-k], v[k:])[0, 1]) for k in (1, 5, 10, 21, 63)]
        print(f"  {name:6s} autocorrelation at 1/5/10/21/63 days: "
              + " ".join(f"{a:+.3f}" for a in ac))
    print("  high persistence means the state is knowable in advance, not just")
    print("  contemporaneously; low persistence would make anticipation impossible")

    if args.out:
        Path(args.out).write_text(json.dumps(
            {"decision_days": len(rows), "share_negative_h5": float((y5 < 0).mean()),
             "joint_cells": cells, "negative_transferring_cells": neg,
             "hold_by_state": hold_rows,
             "autocorrelation": {
                 name: [float(np.corrcoef(v[:-k], v[k:])[0, 1]) for k in (1, 5, 10, 21, 63)]
                 for name, v in (("idio", idio), ("mvol", mvol))}},
            indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
