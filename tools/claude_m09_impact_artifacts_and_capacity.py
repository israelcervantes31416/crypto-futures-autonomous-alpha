"""Screen the impact measurement for artifacts, then price capacity per symbol.

Two claims from the impact run need verifying before either is written down, because both
are the kind of number that is easy to state and easy to be wrong about:

* the largest implied-mid move observed is 7.38%, which at a snapshot cadence of about 43
  seconds would be a genuine cascade. If those jumps sit across gaps in the snapshot
  series -- a day boundary, a feed outage -- they are arithmetic, not market events, and
  the claim that the sample reaches event scale collapses;
* the worst single snapshot on ETHUSDT prices a $500 round trip at 113bp. ETHUSDT has a
  $106M band-1 book. One snapshot that thin is far more likely a partial write than a
  market state, and treating it as the decision number would be as dishonest in one
  direction as ignoring it would be in the other. So it gets counted, not argued about.

Then the deliverable that makes any of this reusable: for each symbol, the largest notional
whose round trip still fits under a declared bar. That is a capacity table, and capacity --
not edge -- is what a growing account runs into first.
"""

from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from claude_m09_execution_impact_at_size import (  # noqa: E402
    DEPTH_DIR, EXCLUDED_FROM_FORWARD_BOOK, FEE_BPS_PER_SIDE, HALF_SPREAD_FLOOR_BPS, ROOT,
    incremental, load_symbol, measured_half_spreads, pivot_book, walk_book,
)

OUT = ROOT / "artifacts" / "results" / "m09_impact_artifacts_and_capacity.json"
GAP_TOLERANCE_S = 300.0          # a jump spanning more than 5 minutes is not one 43s move
THIN_ARTIFACT_RATIO = 0.01       # a book under 1% of its own median is a suspect write
CAPACITY_BARS_BP = (16.0, 26.0, 42.0)


def screen(symbol: str) -> dict | None:
    df = load_symbol(symbol)
    if df is None or df.empty:
        return None
    book = pivot_book(df)
    if not book:
        return None
    ts = pd.to_datetime(book["timestamps"])
    gap_s = np.diff(ts.astype("int64") // 10**9, prepend=(ts.astype("int64") // 10**9)[:1])
    mid = book["mid"]
    with np.errstate(invalid="ignore", divide="ignore"):
        move = np.abs(np.diff(mid, prepend=mid[:1]) / np.maximum(mid, 1e-12))
    ok = np.isfinite(move) & (move > 0)
    contiguous = ok & (gap_s > 0) & (gap_s <= GAP_TOLERANCE_S)

    ask_inc, bid_inc = incremental(book["ask"]), incremental(book["bid"])
    band1 = ask_inc[:, 0] + bid_inc[:, 0]
    med = float(np.median(band1))
    # Screen PER SIDE. A first pass summed the two sides, which let a one-sided freak book
    # hide behind a healthy opposite side -- and that is precisely how ETHUSDT produced a
    # 113bp round trip on a $106M book. A taker crosses one side, so one side is enough.
    med_ask = float(np.median(ask_inc[:, 0]))
    med_bid = float(np.median(bid_inc[:, 0]))
    artifact = ((ask_inc[:, 0] < THIN_ARTIFACT_RATIO * med_ask)
                | (bid_inc[:, 0] < THIN_ARTIFACT_RATIO * med_bid))

    # Largest move keeping only contiguous snapshots, and again after dropping suspect books.
    clean = contiguous & ~artifact
    largest_raw = float(np.max(move[ok])) if ok.any() else np.nan
    largest_contig = float(np.max(move[contiguous])) if contiguous.any() else np.nan
    largest_clean = float(np.max(move[clean])) if clean.any() else np.nan

    # Capacity: the largest notional whose round trip fits under each bar, searched on a
    # log grid and evaluated at the p1 thinnest books -- the pessimistic conditioning.
    half = measured_half_spreads().get(symbol)
    fixed = 2 * FEE_BPS_PER_SIDE + 2 * max(half or HALF_SPREAD_FLOOR_BPS, HALF_SPREAD_FLOOR_BPS)
    thin_cut = float(np.quantile(band1, 0.01))
    thin = (band1 <= thin_cut) & ~artifact
    grid = np.unique(np.round(np.geomspace(50, 5_000_000, 90)).astype(np.int64))
    capacity = {f"{bar:.0f}bp": None for bar in CAPACITY_BARS_BP}
    for q in grid:
        a, b = walk_book(ask_inc, float(q)), walk_book(bid_inc, float(q))
        rt = a["marginal"] + b["marginal"]
        sel = thin & np.isfinite(rt)
        if not sel.any():
            break
        total = fixed + float(np.nanquantile(rt[sel], 0.99))
        for bar in CAPACITY_BARS_BP:
            if total <= bar:
                capacity[f"{bar:.0f}bp"] = int(q)
    # What the worst snapshot costs, before and after the per-side screen. Reported so the
    # outlier is counted rather than argued about.
    worst = {}
    for tag, mask in (("all_snapshots", np.ones_like(artifact)), ("screened", ~artifact)):
        a, b = walk_book(ask_inc, 500.0), walk_book(bid_inc, 500.0)
        rt = a["marginal"] + b["marginal"]
        sel = mask & np.isfinite(rt)
        worst[tag] = float(fixed + np.nanmax(rt[sel])) if sel.any() else None

    return {
        "snapshots": int(band1.size),
        "median_band1_notional_usdt": med,
        "median_band1_ask_usdt": med_ask,
        "median_band1_bid_usdt": med_bid,
        "suspect_thin_book_snapshots": int(artifact.sum()),
        "suspect_thin_book_fraction": float(artifact.mean()),
        "worst_snapshot_round_trip_at_500_bp": worst,
        "snapshots_spanning_a_gap_over_5min": int((ok & (gap_s > GAP_TOLERANCE_S)).sum()),
        "largest_abs_move_raw": largest_raw,
        "largest_abs_move_contiguous_only": largest_contig,
        "largest_abs_move_contiguous_and_clean": largest_clean,
        "fixed_terms_round_trip_bp": fixed,
        "max_notional_under_bar_usdt": capacity,
    }


def main() -> int:
    symbols = sorted(p.name for p in DEPTH_DIR.iterdir() if p.is_dir())
    out = {}
    print("=== artifact screen: is the 7.4% move real, and how thin are the freak books? ===")
    print(f"{'symbol':11s}{'raw max':>10s}{'contiguous':>12s}{'+clean':>10s}"
          f"{'suspect':>9s}{'worst snap $500':>17s}{'screened':>10s}")
    for s in symbols:
        d = screen(s)
        if d is None:
            continue
        out[s] = d
        w = d["worst_snapshot_round_trip_at_500_bp"]
        print(f"{s:11s}{d['largest_abs_move_raw']*100:9.3f}%"
              f"{d['largest_abs_move_contiguous_only']*100:11.3f}%"
              f"{d['largest_abs_move_contiguous_and_clean']*100:9.3f}%"
              f"{d['suspect_thin_book_snapshots']:9d}"
              f"{w['all_snapshots']:16.1f}bp{w['screened']:9.1f}bp")

    reach = max(d["largest_abs_move_contiguous_and_clean"] for d in out.values())
    print(f"\nlargest CONTIGUOUS, CLEAN move observed: {reach*100:.3f}% "
          f"= {reach/0.08:.3f}x the 8% event scale")

    print("\n=== capacity: largest notional whose round trip fits under each bar ===")
    print(f"{'symbol':11s}{'<=16bp':>14s}{'<=26bp':>14s}{'<=42bp':>14s}"
          f"{'band-1 book':>18s}")
    for s, d in out.items():
        c = d["max_notional_under_bar_usdt"]
        cells = "".join(f"{('$' + format(c[k], ',')) if c[k] else 'none':>14s}"
                        for k in ("16bp", "26bp", "42bp"))
        print(f"{s:11s}{cells}{'$' + format(int(d['median_band1_notional_usdt']), ','):>18s}")

    trade = [s for s in out if s not in EXCLUDED_FROM_FORWARD_BOOK]
    binding = {}
    for k in ("16bp", "26bp", "42bp"):
        vals = [out[s]["max_notional_under_bar_usdt"][k] for s in trade
                if out[s]["max_notional_under_bar_usdt"][k]]
        binding[k] = {
            "min_across_forward_tradeable_usdt": min(vals) if vals else None,
            "median_across_forward_tradeable_usdt": int(np.median(vals)) if vals else None,
            "symbols_with_any_capacity": len(vals),
        }
    print("\nacross the forward-tradeable 10, per-symbol capacity:")
    for k, v in binding.items():
        print(f"  under {k:5s}  thinnest name ${v['min_across_forward_tradeable_usdt']:,}   "
              f"median name ${v['median_across_forward_tradeable_usdt']:,}")

    OUT.write_text(json.dumps({
        "id": "M09-IMPACT-ARTIFACTS-AND-CAPACITY",
        "purpose": "verify the two fragile claims in the impact run, then price capacity",
        "gap_tolerance_seconds": GAP_TOLERANCE_S,
        "thin_artifact_ratio": THIN_ARTIFACT_RATIO,
        "largest_contiguous_clean_move": reach,
        "largest_contiguous_clean_move_as_fraction_of_event_scale": reach / 0.08,
        "capacity_bars_bp": list(CAPACITY_BARS_BP),
        "per_symbol": out,
        "forward_tradeable_capacity": binding,
        "note": "capacity is evaluated at the p1 thinnest books with suspect writes removed, "
                "and charged under the marginal interpolation. It is a pessimistic bound.",
    }, indent=2, sort_keys=True), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
