"""Lineage-041: apply the declared selection rule, then attack the entry price.

Two jobs, both mechanical.

FIRST, the configuration carried into stage 2 is chosen by the rule the contract declared
and by nothing else: among cells with at least 300 resolved events IN THE FIRST WALK-FORWARD
HALF ONLY, the highest gross expectancy per day of capital committed measured on that first
half only, requiring at least 3 of 4 immediate neighbours in the (Z, horizon) grid to share
the sign of its expectancy. The second half is never consulted. Both readings of the
neighbour clause are reported -- strict, where a missing neighbour at a grid corner counts
as a failure, and proportional, where only existing neighbours are counted -- and the STRICT
reading is used, because it is the literal text and it is the conservative one.

SECOND, and this is the test most likely to kill the result: the stage-1 entry is the OPEN of
the bar after the decision bar. During a cascade the open is the first trade of the bar, and
being the first trade of the bar after a violent 15-minute move is not something a real
participant can assume. If the edge is the bounce off a wick, or a bad print, or simply the
privilege of transacting at an instant nobody could reach, then delaying the entry destroys
it. So the same policy is re-measured at:

    +0 bars   the open of bar t+1                     (stage 1, optimistic)
    +1 bar    the open of bar t+2, 15 minutes later
    +2 bars   the open of bar t+3, 30 minutes later
    +4 bars   the open of bar t+5, one hour later
    close     the CLOSE of bar t+1, so the whole first bar is forfeited

A mechanism that pays for bearing forced-liquidation flow should decay with delay and still
be there. An artefact of the first print should vanish immediately.

Reads only TRAIN. No network, no credentials.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
from claude_l041_cascade_events import (  # noqa: E402
    BARS_PER_DAY, HORIZONS, K_BARS, MAX_HORIZON, WALK_FORWARD_SPLIT, Z_THRESHOLDS,
    daily_eligibility, detect_events, first_passage, load_flat_panel,
)

SURFACE = REPO / "artifacts" / "results" / "m09_lineage_041_cascade_events.json"
OUT = REPO / "artifacts" / "results" / "m09_lineage_041_selection_and_entry_stress.json"

MIN_FIRST_HALF_EVENTS = 300
DELAYS = [("open_t+1", 0, "open"), ("open_t+2", 1, "open"), ("open_t+3", 2, "open"),
          ("open_t+5", 4, "open"), ("close_t+1", 0, "close")]


def neighbours(z: float, horizon: int) -> list[tuple[float, int]]:
    zs, hs = list(Z_THRESHOLDS), list(HORIZONS)
    zi, hi = zs.index(z), hs.index(horizon)
    out = []
    for dz in (-1, 1):
        if 0 <= zi + dz < len(zs):
            out.append((zs[zi + dz], horizon))
    for dh in (-1, 1):
        if 0 <= hi + dh < len(hs):
            out.append((z, hs[hi + dh]))
    return out


def apply_selection_rule(surface: dict) -> dict:
    """The contract's rule, executed on the first half only. No discretion anywhere."""
    by_key = {}
    for key, row in surface.items():
        first = row.get("halves", {}).get("first_half")
        if not first or first.get("n_resolved", 0) < MIN_FIRST_HALF_EVENTS:
            continue
        by_key[key] = row

    def sign_at(k, z, polarity, direction, target, stop, horizon):
        key = (f"K{k}_Z{z:g}_{polarity}_{direction}_T{target:g}_S{stop:g}_H{horizon}")
        row = surface.get(key)
        if not row:
            return None
        first = row.get("halves", {}).get("first_half")
        if not first or first.get("gross_expectancy_pct") is None:
            return None
        return 1 if first["gross_expectancy_pct"] > 0 else -1

    ranked = []
    for key, row in by_key.items():
        first = row["halves"]["first_half"]
        score = first.get("gross_expectancy_per_day_bps")
        if score is None:
            continue
        own = 1 if first["gross_expectancy_pct"] > 0 else -1
        nb = neighbours(row["z"], row["horizon_bars"])
        agree = sum(
            1 for (nz, nh) in nb
            if sign_at(row["k"], nz, row["polarity"], row["trade_direction"],
                       row["target"], row["stop"], nh) == own
        )
        ranked.append({
            "key": key, "score_first_half_bps_per_day": score,
            "first_half_gross_pct": first["gross_expectancy_pct"],
            "first_half_n": first["n_resolved"],
            "neighbours_existing": len(nb), "neighbours_agreeing": agree,
            "passes_strict_3_of_4": agree >= 3,
            "passes_proportional": agree >= max(1, int(np.ceil(0.75 * len(nb)))),
            "row": row,
        })
    ranked.sort(key=lambda r: -r["score_first_half_bps_per_day"])
    strict = next((r for r in ranked if r["passes_strict_3_of_4"]), None)
    proportional = next((r for r in ranked if r["passes_proportional"]), None)
    return {
        "eligible_cells": len(ranked),
        "top_10_by_first_half_score": [
            {k: v for k, v in r.items() if k != "row"} for r in ranked[:10]
        ],
        "selected_strict": {k: v for k, v in strict.items() if k != "row"} if strict else None,
        "selected_proportional": (
            {k: v for k, v in proportional.items() if k != "row"} if proportional else None),
        "selected_row": strict["row"] if strict else None,
        "selected_key": strict["key"] if strict else None,
        "rule_note": "STRICT is used. A missing neighbour at a grid corner counts as a "
                     "failure, which deliberately penalises the extreme corner of the grid "
                     "in favour of a cell whose neighbourhood confirms it.",
    }


def entry_stress(flat, elig, cell: dict) -> dict:
    """The same cell measured at five entry points, from optimistic to plainly reachable."""
    events = detect_events(flat, elig, cell["k"], cell["z"])
    mask = events["dislocation"] < 0 if cell["polarity"] == "CRASH" else events["dislocation"] > 0
    sub = {key: (v[mask] if isinstance(v, np.ndarray) else v)
           for key, v in events.items() if key != "n"}
    d = np.abs(sub["dislocation"])
    side = cell["trade_side"]
    target, stop, horizon = cell["target"], cell["stop"], cell["horizon"]
    stamps = flat["bar_ms"][sub["bar"]].astype("datetime64[ms]").astype("datetime64[D]")
    early = stamps < WALK_FORWARD_SPLIT
    out = {}
    for name, offset, price_field in DELAYS:
        entry_bar = sub["bar"] + 1 + offset
        entry = (flat["open"][entry_bar, sub["symbol"]] if price_field == "open"
                 else flat["close"][entry_bar, sub["symbol"]])
        path_start = entry_bar + (0 if price_field == "open" else 1)
        idx = path_start[:, None] + np.arange(MAX_HORIZON, dtype=np.int64)[None, :]
        idx = np.minimum(idx, flat["high"].shape[0] - 1)
        symcol = sub["symbol"][:, None]
        paths = {"high": flat["high"][idx, symcol], "low": flat["low"][idx, symcol],
                 "close": flat["close"][idx, symcol]}
        if side > 0:
            up, dn = entry * (1.0 + target * d), entry * (1.0 - stop * d)
        else:
            up, dn = entry * (1.0 + stop * d), entry * (1.0 - target * d)
        fp = first_passage(paths, entry, up, dn, horizon)
        label = fp["label"]
        hit_t = label == (1 if side > 0 else -1)
        hit_s = label == (-1 if side > 0 else 1)
        timeout = label == 0
        gross = np.where(hit_t, target * d, np.where(hit_s, -stop * d, 0.0))
        gross = np.where(timeout, side * fp["timeout_return"], gross)
        ok = np.isfinite(gross) & np.isfinite(entry) & (entry > 0)
        g = gross[ok]
        if g.size < 30:
            out[name] = {"n": int(g.size)}
            continue
        days = np.array([str(x) for x in stamps[ok]])
        per_day = np.array([g[days == day].mean() for day in np.unique(days)])
        out[name] = {
            "n": int(g.size),
            "mean_pct": float(np.mean(g)) * 100.0,
            "median_pct": float(np.median(g)) * 100.0,
            "share_positive": float((g > 0).mean()),
            "breakeven_round_trip_bps": float(np.mean(g)) * 1e4,
            "t_clustered_by_day": float(np.mean(g) / (np.std(per_day, ddof=1)
                                                     / np.sqrt(per_day.size))),
            "distinct_days": int(per_day.size),
            "first_half_mean_pct": float(np.mean(gross[ok & early])) * 100.0
            if (ok & early).sum() > 30 else None,
            "second_half_mean_pct": float(np.mean(gross[ok & ~early])) * 100.0
            if (ok & ~early).sum() > 30 else None,
        }
    return out


def main() -> None:
    payload_in = json.loads(SURFACE.read_text(encoding="utf-8"))
    selection = apply_selection_rule(payload_in["surface"])
    print("=== declared selection rule, first walk-forward half only ===")
    print(f"cells with >= {MIN_FIRST_HALF_EVENTS} first-half events: "
          f"{selection['eligible_cells']}")
    for r in selection["top_10_by_first_half_score"]:
        flag = "STRICT-OK" if r["passes_strict_3_of_4"] else (
            "prop-ok" if r["passes_proportional"] else "-")
        print(f"  {r['key']:52s} {r['score_first_half_bps_per_day']:+9.1f}bp/day  "
              f"gross {r['first_half_gross_pct']:+.3f}%  n={r['first_half_n']:5d}  "
              f"nb {r['neighbours_agreeing']}/{r['neighbours_existing']}  {flag}")
    if not selection["selected_row"]:
        raise SystemExit("NO_STABLE_CELL: the contract says stage 2 is not run")
    row = selection["selected_row"]
    print(f"\nSELECTED (strict): {selection['selected_key']}")
    print(f"  second-half gross, disclosed only now that the choice is locked: "
          f"{row['halves'].get('second_half', {}).get('gross_expectancy_pct')}")

    flat = load_flat_panel()
    elig = daily_eligibility(flat)
    cell = {"k": row["k"], "z": row["z"], "polarity": row["polarity"],
            "trade_side": row["trade_side"], "target": row["target"],
            "stop": row["stop"], "horizon": row["horizon_bars"]}

    print("\n=== entry realism stress on the SELECTED cell ===")
    stress = entry_stress(flat, elig, cell)
    for name, s in stress.items():
        if "mean_pct" not in s:
            continue
        print(f"  {name:11s} n={s['n']:5d}  mean {s['mean_pct']:+.3f}%  "
              f"median {s['median_pct']:+.3f}%  share>0 {s['share_positive']:.3f}  "
              f"breakeven {s['breakeven_round_trip_bps']:+7.1f}bp  "
              f"t(day-clustered) {s['t_clustered_by_day']:+5.2f}  "
              f"halves {s['first_half_mean_pct']:+.3f}/{s['second_half_mean_pct']:+.3f}%")

    # The same stress on the corner cell the strict rule rejected, so the reader can see
    # what the conservative reading of the neighbour clause actually cost.
    corner = {"k": 4, "z": 8.0, "polarity": "CRASH", "trade_side": 1,
              "target": 1.0, "stop": 1.0, "horizon": 8}
    print("\n=== the same stress on the rejected extreme corner K4/Z8/T1/S1/H8 ===")
    corner_stress = entry_stress(flat, elig, corner)
    for name, s in corner_stress.items():
        if "mean_pct" not in s:
            continue
        print(f"  {name:11s} n={s['n']:5d}  mean {s['mean_pct']:+.3f}%  "
              f"median {s['median_pct']:+.3f}%  share>0 {s['share_positive']:.3f}  "
              f"breakeven {s['breakeven_round_trip_bps']:+7.1f}bp  "
              f"t(day-clustered) {s['t_clustered_by_day']:+5.2f}  "
              f"halves {s['first_half_mean_pct']:+.3f}/{s['second_half_mean_pct']:+.3f}%")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "lineage": "M09-LINEAGE-041-CASCADE-REVERSION",
        "stage": "1c_declared_selection_and_entry_realism",
        "selection": {k: v for k, v in selection.items() if k != "selected_row"},
        "selected_cell": cell,
        "entry_stress_selected": stress,
        "entry_stress_rejected_corner": corner_stress,
        "why_entry_stress_matters": "the stage-1 entry is the OPEN of the bar after the "
            "decision bar, which is the first trade of that bar. Being the first trade "
            "immediately after a violent move is not an assumption a real participant may "
            "make. If the edge survives a 15, 30 and 60 minute delay it is not the privilege "
            "of an unreachable instant; if it vanishes at +1 bar it was never tradable.",
    }, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
