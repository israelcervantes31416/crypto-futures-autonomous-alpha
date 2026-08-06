"""How far does the impact measurement's stress conditioning actually reach?

The companion tool measures impact at the p99 of the top decile of absolute implied-mid
move. That statistic is only as pessimistic as the moves present in the sample, and the
sample is June 2023 -- a quiet month. The events the cascade family cares about dislocate
several percent. If the largest move in this window is a fraction of that, then the impact
term is measured under *ordinary* conditions and must be labelled that way, exactly as
LINEAGE-041 labelled its spread extrapolation rather than quietly reporting it.

Four diagnostics, each one able only to make the cost estimate worse:

1. the largest absolute move observed, against the stress cut, against event scale;
2. the elasticity of band-1 depth to absolute move, within symbol -- does the book thin?
3. cost at the p1 thinnest books observed, conditioned on depth instead of on move;
4. cost under the elasticity extrapolated to event-sized moves, flagged EXTRAPOLATED.

Nothing here promotes anything. It bounds a cost term and reports what it cannot see.
"""

from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from claude_m09_execution_impact_at_size import (  # noqa: E402
    BAND_WIDTH_BP, BANDS, DEPTH_DIR, EXCLUDED_FROM_FORWARD_BOOK, FEE_BPS_PER_SIDE,
    HALF_SPREAD_FLOOR_BPS, OPERATIVE_SIZE_CURRENT_ACCOUNT, SIZE_LADDER, ROOT,
    incremental, load_symbol, measured_half_spreads, pivot_book, walk_book,
)

OUT = ROOT / "artifacts" / "results" / "m09_impact_stress_reach.json"
EVENT_SCALE_ABS_MOVE = 0.08   # a K=4, Z=6 cascade event dislocates about 8%
THIN_BOOK_QUANTILE = 0.01     # p1 of depth: the thinnest books actually observed


def diagnose(symbol: str) -> dict | None:
    df = load_symbol(symbol)
    if df is None or df.empty:
        return None
    book = pivot_book(df)
    if not book:
        return None
    ask_inc, bid_inc = incremental(book["ask"]), incremental(book["bid"])
    mid = book["mid"]
    with np.errstate(invalid="ignore", divide="ignore"):
        move = np.abs(np.diff(mid, prepend=mid[:1]) / np.maximum(mid, 1e-12))
    ok_move = np.isfinite(move) & (move > 0)

    band1 = ask_inc[:, 0] + bid_inc[:, 0]
    stress_cut = float(np.quantile(move[ok_move], 0.90))
    largest = float(np.max(move[ok_move]))

    # (2) within-symbol elasticity of depth to move. A negative slope means the book thins
    # as price moves. Fitted in logs on strictly positive pairs only.
    fit = ok_move & (band1 > 0)
    if fit.sum() > 100:
        x, y = np.log(move[fit]), np.log(band1[fit])
        design = np.column_stack([np.ones(x.size), x])
        beta, *_ = np.linalg.lstsq(design, y, rcond=None)
        resid = y - design @ beta
        se = float(np.sqrt((resid ** 2).sum() / max(x.size - 2, 1)
                           / max(((x - x.mean()) ** 2).sum(), 1e-12)))
        elasticity, t_stat = float(beta[1]), float(beta[1] / se) if se > 0 else None
        intercept = float(beta[0])
    else:
        elasticity = t_stat = intercept = None

    # (3) cost at the thinnest books observed, conditioned on depth not on move.
    thin_cut = float(np.quantile(band1, THIN_BOOK_QUANTILE))
    thin = band1 <= thin_cut

    per_size = {}
    for q in SIZE_LADDER:
        a, b = walk_book(ask_inc, q), walk_book(bid_inc, q)
        rt = a["marginal"] + b["marginal"]
        okr = np.isfinite(rt)
        sel = okr & thin
        per_size[str(q)] = {
            "impact_p99_of_thinnest_1pct_books_bp":
                float(np.nanquantile(rt[sel], 0.99)) if sel.any() else None,
            "impact_worst_snapshot_bp": float(np.nanmax(rt[okr])) if okr.any() else None,
            "n_thin": int(sel.sum()),
        }

    # (4) extrapolate the elasticity to an event-sized move. Depth at 8% is predicted, the
    # book is rescaled by that ratio, and the cost recomputed. Flagged as extrapolation.
    extrap = {"in_observed_range": bool(EVENT_SCALE_ABS_MOVE <= largest)}
    if elasticity is not None:
        pred_at_event = float(np.exp(intercept + elasticity * np.log(EVENT_SCALE_ABS_MOVE)))
        pred_at_typical = float(np.exp(intercept + elasticity * np.log(np.median(move[ok_move]))))
        ratio = pred_at_event / pred_at_typical if pred_at_typical > 0 else None
        extrap.update({
            "predicted_band1_notional_at_event_move": pred_at_event,
            "predicted_band1_notional_at_typical_move": pred_at_typical,
            "depth_ratio_event_over_typical": ratio,
        })
        if ratio and ratio > 0:
            scaled_ask, scaled_bid = ask_inc * ratio, bid_inc * ratio
            ex = {}
            for q in SIZE_LADDER:
                a, b = walk_book(scaled_ask, q), walk_book(scaled_bid, q)
                rt = a["marginal"] + b["marginal"]
                okr = np.isfinite(rt)
                ex[str(q)] = {
                    "impact_p99_bp": float(np.nanquantile(rt[okr], 0.99)) if okr.any() else None,
                    "infeasible_fraction": float(np.mean(a["infeasible"] | b["infeasible"])),
                }
            extrap["impact_under_extrapolated_depth"] = ex
    return {
        "largest_abs_move_observed": largest,
        "stress_cut_abs_move_p90": stress_cut,
        "event_scale_abs_move": EVENT_SCALE_ABS_MOVE,
        "largest_observed_as_fraction_of_event_scale": largest / EVENT_SCALE_ABS_MOVE,
        "depth_elasticity_to_move": elasticity,
        "depth_elasticity_t": t_stat,
        "thinnest_1pct_band1_notional": thin_cut,
        "median_band1_notional": float(np.median(band1)),
        "per_size": per_size,
        "extrapolation_to_event_scale": extrap,
    }


def main() -> int:
    symbols = sorted(p.name for p in DEPTH_DIR.iterdir() if p.is_dir())
    half = measured_half_spreads()
    out, reach = {}, []
    print("=== reach of the stress conditioning ===")
    print(f"{'symbol':11s}{'largest move':>14s}{'p90 cut':>10s}{'x of 8% event':>15s}"
          f"{'depth elast':>13s}{'t':>8s}")
    for s in symbols:
        d = diagnose(s)
        if d is None:
            continue
        out[s] = d
        reach.append(d["largest_observed_as_fraction_of_event_scale"])
        print(f"{s:11s}{d['largest_abs_move_observed']*100:13.3f}%"
              f"{d['stress_cut_abs_move_p90']*100:9.4f}%"
              f"{d['largest_observed_as_fraction_of_event_scale']:15.3f}"
              f"{d['depth_elasticity_to_move']:13.4f}{d['depth_elasticity_t']:8.1f}")

    fixed = {s: 2 * FEE_BPS_PER_SIDE + 2 * max(half.get(s, HALF_SPREAD_FLOOR_BPS),
                                               HALF_SPREAD_FLOOR_BPS) for s in out}
    q = str(OPERATIVE_SIZE_CURRENT_ACCOUNT)
    print(f"\n=== round trip at ${OPERATIVE_SIZE_CURRENT_ACCOUNT:,}, three increasingly "
          f"pessimistic conditionings (bp) ===")
    print(f"{'symbol':11s}{'p1 thinnest':>13s}{'worst snapshot':>16s}"
          f"{'extrapolated to 8%':>20s}")
    rows = {}
    for s, d in out.items():
        thin = d["per_size"][q]["impact_p99_of_thinnest_1pct_books_bp"]
        worst = d["per_size"][q]["impact_worst_snapshot_bp"]
        ex = d["extrapolation_to_event_scale"].get("impact_under_extrapolated_depth", {})
        exv = ex.get(q, {}).get("impact_p99_bp")
        rows[s] = {
            "thin_bp": None if thin is None else fixed[s] + thin,
            "worst_bp": None if worst is None else fixed[s] + worst,
            "extrapolated_bp": None if exv is None else fixed[s] + exv,
        }
        f = rows[s]
        print(f"{s:11s}{f['thin_bp']:13.1f}{f['worst_bp']:16.1f}"
              f"{f['extrapolated_bp'] if f['extrapolated_bp'] else float('nan'):20.1f}")

    trade = [s for s in rows if s not in EXCLUDED_FROM_FORWARD_BOOK]
    summary = {
        k: max(v for s in trade if (v := rows[s][k]) is not None)
        for k in ("thin_bp", "worst_bp", "extrapolated_bp")
    }
    print(f"\nworst of the forward-tradeable {len(trade)} at ${OPERATIVE_SIZE_CURRENT_ACCOUNT:,}:")
    print(f"  p1 thinnest books observed     {summary['thin_bp']:.1f} bp")
    print(f"  worst single snapshot observed {summary['worst_bp']:.1f} bp")
    print(f"  depth extrapolated to an 8% move {summary['extrapolated_bp']:.1f} bp  EXTRAPOLATED")
    print(f"  legacy constant                42.0 bp")
    print(f"\nlargest move actually observed is {max(reach):.3f}x event scale -- "
          f"{'reaches' if max(reach) >= 1 else 'DOES NOT REACH'} the events of interest")

    OUT.write_text(json.dumps({
        "id": "M09-IMPACT-STRESS-REACH",
        "purpose": "bound how far the impact measurement's stress conditioning reaches, and "
                   "report what it cannot see rather than implying coverage",
        "event_scale_abs_move": EVENT_SCALE_ABS_MOVE,
        "largest_observed_as_fraction_of_event_scale_max": max(reach),
        "conditioning_reaches_event_scale": bool(max(reach) >= 1),
        "per_symbol": out,
        "round_trip_at_operative_size": rows,
        "worst_of_forward_tradeable": summary,
        "operative_size_usdt": OPERATIVE_SIZE_CURRENT_ACCOUNT,
        "note": "the extrapolated column applies an elasticity fitted on moves far smaller "
                "than event scale and is labelled EXTRAPOLATED for the same reason "
                "LINEAGE-041 refused to use its extrapolated spread fit as a decision charge",
    }, indent=2, sort_keys=True), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
