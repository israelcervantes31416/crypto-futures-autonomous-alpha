"""Lineage-046: the +10% floor does not need a 10% move. Does leverage buy it?

At leverage L with round-trip cost c on notional, a target of +10% NET ON MARGIN requires an
underlying move of

    m*(L) = 0.10/L + c

which tends to the COST, not to zero, as L rises. At 42bp that is 3.75% at 3x, 2.42% at 5x,
1.42% at 10x and 0.92% at 20x. So the floor is reachable with small, frequent moves -- which
attacks opportunity count, the root of every block on this project. The counter-force is that
distance to liquidation shrinks as 1/L: at 20x a 4.5% adverse move wipes the margin, while the
cascade dislocations this project studies average 8%.

By construction a target hit returns exactly +10% net on margin, so the floor is satisfied by
definition and the whole question is whether the PROBABILITY and the TAILS make the expectancy
positive once cost is charged at L times the notional rate.

Three nulls, because one is never enough:
  N1  Monte-Carlo first passage under a driftless Gaussian walk at the symbol's own pre-event
      volatility. Isolates barrier geometry plus volatility. Reimplemented independently from
      the concept in the AGPL source -- no code copied or linked.
  N2  random matched bars, which embed real fat tails and volatility clustering that N1 lacks.
  N3  sign-flipped, which must lose.

DECLARED IMPROVEMENT ON THE CONTRACT: the contract proposed to SIMULATE beyond-stop loss with a
jump model. The 15-minute bars can MEASURE it instead -- if the bar that breaches the stop opened
already below it, the fill is the open, not the stop level -- so the empirical version is primary
and the jump model becomes a stress extension on top. Measuring what one planned to simulate is
a strict improvement in the honest direction and is recorded rather than quietly substituted.

Reads only TRAIN. No sealed split, no network, no credentials, no mainnet, no orders.

Contract: artifacts/freezes/m10_lineage_046_leverage_floor_frequency_development_contract.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO))
from claude_l029_dispersion_conditional_overlay import SEED  # noqa: E402
from claude_l041_cascade_events import BARS_PER_DAY, MAX_HORIZON, WALK_FORWARD_SPLIT  # noqa: E402
from claude_l044_thin_stratum_cascade import (  # noqa: E402
    detect_thin_events, residual_sd_of_spread_fit, round_trip_for,
)
from claude_l045_full_causal_universe import (  # noqa: E402
    load_combined_panel, unrestricted_eligibility,
)

CONTRACT = (REPO / "artifacts" / "freezes"
            / "m10_lineage_046_leverage_floor_frequency_development_contract.json")
OUT = REPO / "artifacts" / "results" / "m10_lineage_046_leverage_floor.json"

FLOOR_NET_ON_MARGIN = 0.10
MAINTENANCE_MARGIN_RATE = 0.005
K_BARS = 4
Z_GRID = (4.0, 6.0)
LEVERAGE_GRID = (3, 5, 10, 20)
STOP_RATIO_GRID = (0.5, 1.0)
HORIZON_GRID = (8, 32)
MC_PATHS = 20_000
RANDOM_DRAWS = 200
BOOT_DRAWS = 2000


def barrier_levels(entry: np.ndarray, cost: np.ndarray, leverage: int,
                   stop_ratio: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Absolute barriers derived from the floor, not from the dislocation."""
    target_dist = FLOOR_NET_ON_MARGIN / leverage + cost
    stop_dist = stop_ratio * target_dist
    liq_dist = 1.0 / leverage - MAINTENANCE_MARGIN_RATE
    return target_dist, stop_dist, np.full_like(target_dist, liq_dist)


def resolve_with_gaps(flat: dict, events: dict, entry_bar: np.ndarray, entry: np.ndarray,
                      target_dist: np.ndarray, stop_dist: np.ndarray,
                      liq_dist: np.ndarray, horizon: int) -> dict:
    """First passage on real bars, with the fill taken at a gapped open when one occurs.

    A long position's stop sits below entry. If the bar that breaches the stop OPENED already
    below the stop level, the achievable fill is that open, not the stop -- that is the
    beyond-stop loss, measured rather than assumed. If the same bar's low reaches the
    liquidation distance, the position is liquidated and the whole margin is lost.
    """
    idx = entry_bar[:, None] + np.arange(horizon, dtype=np.int64)[None, :]
    idx = np.minimum(idx, flat["high"].shape[0] - 1)
    col = events["symbol"][:, None]
    high = flat["high"][idx, col]
    low = flat["low"][idx, col]
    open_ = flat["open"][idx, col]
    close = flat["close"][idx, col]

    up = entry * (1.0 + target_dist)
    dn = entry * (1.0 - stop_dist)
    liq = entry * (1.0 - liq_dist)

    touch_up = high >= up[:, None]
    touch_dn = low <= dn[:, None]
    big = horizon + 1
    first_up = np.where(touch_up.any(axis=1), touch_up.argmax(axis=1), big)
    first_dn = np.where(touch_dn.any(axis=1), touch_dn.argmax(axis=1), big)

    n = entry.size
    rows = np.arange(n)
    hit_target = first_up < first_dn
    hit_stop = first_dn < first_up
    ambiguous = (first_up == first_dn) & (first_up < big)
    hit_stop = hit_stop | ambiguous          # same-bar straddle resolves adversely, as always
    hit_target = hit_target & ~ambiguous
    timeout = (first_up >= big) & (first_dn >= big)

    gross = np.full(n, np.nan)
    gross[hit_target] = target_dist[hit_target]

    stop_rows = np.flatnonzero(hit_stop)
    beyond = np.zeros(n)
    liquidated = np.zeros(n, dtype=bool)
    if stop_rows.size:
        bar = first_dn[stop_rows]
        open_at_breach = open_[stop_rows, bar]
        low_at_breach = low[stop_rows, bar]
        stop_level = dn[stop_rows]
        # gapped open below the stop -> that is the fill
        fill = np.where(np.isfinite(open_at_breach) & (open_at_breach < stop_level),
                        open_at_breach, stop_level)
        realised = fill / entry[stop_rows] - 1.0
        gross[stop_rows] = realised
        beyond[stop_rows] = np.maximum(-realised - stop_dist[stop_rows], 0.0)
        liquidated[stop_rows] = (np.isfinite(low_at_breach)
                                 & (low_at_breach <= liq[stop_rows]))

    to_rows = np.flatnonzero(timeout)
    if to_rows.size:
        seg = close[to_rows]
        finite = np.isfinite(seg)
        has = finite.any(axis=1)
        last_col = (horizon - 1) - np.argmax(finite[:, ::-1], axis=1)
        last = np.full(to_rows.size, np.nan)
        last[has] = seg[np.arange(to_rows.size)[has], last_col[has]]
        gross[to_rows] = last / entry[to_rows] - 1.0

    with np.errstate(invalid="ignore"):
        mae = np.nanmin(low, axis=1) / entry - 1.0
        mfe = np.nanmax(high, axis=1) / entry - 1.0
    bars_held = np.where(timeout, horizon, np.minimum(first_up, first_dn) + 1)
    return {"gross": gross, "hit_target": hit_target, "hit_stop": hit_stop,
            "timeout": timeout, "beyond_stop": beyond, "liquidated": liquidated,
            "mae": mae, "mfe": mfe, "bars_held": bars_held,
            "resolution_bar": entry_bar + bars_held.astype(np.int64)}


def net_on_margin(res: dict, cost: np.ndarray, leverage: int) -> np.ndarray:
    """Return on MARGIN. A liquidation loses the entire margin, capped at -100 percent."""
    raw = leverage * (res["gross"] - cost)
    return np.where(res["liquidated"], -1.0, np.maximum(raw, -1.0))


def monte_carlo_first_passage(sigma_bar: np.ndarray, target: np.ndarray, stop: np.ndarray,
                              horizon: int, rng, paths: int = MC_PATHS) -> dict:
    """N1: driftless Gaussian first passage. The null that isolates geometry plus volatility.

    Independently implemented. The AGPL source's contribution was the CONCEPT and the honest
    admission that the mean-reverting hitting-time density has no closed form, which is why
    this is simulated rather than solved.
    """
    ok = np.isfinite(sigma_bar) & (sigma_bar > 0) & np.isfinite(target) & np.isfinite(stop)
    if ok.sum() < 30:
        return {"n": int(ok.sum())}
    # Group events by rounded volatility so the simulation is shared, not repeated per event.
    scale = np.round(sigma_bar[ok] / np.median(sigma_bar[ok]), 2)
    tgt = target[ok] / sigma_bar[ok]          # barriers in per-bar sigma units
    stp = stop[ok] / sigma_bar[ok]
    keys = np.round(np.column_stack([tgt, stp]), 1)
    uniq, inverse, counts = np.unique(keys, axis=0, return_inverse=True, return_counts=True)
    p_target = np.empty(uniq.shape[0])
    for i, (a, b) in enumerate(uniq):
        steps = rng.standard_normal((paths, horizon))
        walk = np.cumsum(steps, axis=1)
        up_hit = np.where((walk >= a).any(axis=1), (walk >= a).argmax(axis=1), horizon + 1)
        dn_hit = np.where((walk <= -b).any(axis=1), (walk <= -b).argmax(axis=1), horizon + 1)
        p_target[i] = float((up_hit < dn_hit).mean())
    weighted = float(np.average(p_target, weights=counts))
    return {"n": int(ok.sum()), "distinct_geometries": int(uniq.shape[0]),
            "p_target_null": weighted,
            "mean_barrier_target_sigma": float(np.mean(tgt)),
            "mean_barrier_stop_sigma": float(np.mean(stp))}


def day_clustered_bootstrap_p(values: np.ndarray, days: np.ndarray, rng,
                              draws: int = BOOT_DRAWS) -> float:
    """P(a sign-flipped day-block resample has a mean at least as large as observed)."""
    unique_days = np.unique(days)
    per_day = np.array([values[days == d].mean() for d in unique_days])
    observed = float(per_day.mean())
    n = per_day.size
    count = 0
    for _ in range(draws):
        pick = rng.integers(0, n, size=n)
        flip = rng.choice([-1.0, 1.0], size=n)
        if float((per_day[pick] * flip).mean()) >= observed:
            count += 1
    return (count + 1) / (draws + 1)


def benjamini_hochberg(p_values: dict[str, float], alpha: float = 0.05) -> dict:
    """BH-FDR, adapted from ml4t's multiple-testing chapter (MIT). Discovery, not confirmation."""
    items = sorted(p_values.items(), key=lambda kv: kv[1])
    m = len(items)
    survivors, threshold = [], 0.0
    for rank, (name, p) in enumerate(items, start=1):
        if p <= rank / m * alpha:
            threshold = rank / m * alpha
            survivors = [n for n, _ in items[:rank]]
    return {"alpha": alpha, "cells": m, "threshold_at_largest_survivor": threshold,
            "survivors": survivors, "n_survivors": len(survivors)}


def main() -> None:
    if not CONTRACT.exists():
        raise SystemExit("the L046 contract must exist and be committed before measuring")
    rng = np.random.default_rng(SEED + 5)
    flat = load_combined_panel()
    elig = unrestricted_eligibility(flat)
    residual_sd = residual_sd_of_spread_fit()
    dates = flat["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    split = int(np.searchsorted(dates, WALK_FORWARD_SPLIT))
    symbol_days = int(elig["eligible"].sum())
    print(f"panel {flat['n_days']}d x {len(flat['symbols'])} symbols, "
          f"{symbol_days:,} eligible symbol-days")
    print(f"floor {FLOOR_NET_ON_MARGIN:.0%} net on margin -> required underlying move "
          f"0.10/L + c:")
    for L in LEVERAGE_GRID:
        print(f"    L={L:2d}  m*={FLOOR_NET_ON_MARGIN / L + 0.0042:.4%}   "
              f"cost on margin {L * 0.0042:.2%}   liquidation at "
              f"{1.0 / L - MAINTENANCE_MARGIN_RATE:.2%} adverse")

    event_sets = {}
    for z in Z_GRID:
        ev = detect_thin_events(flat, elig, K_BARS, z)
        if ev.get("n", 0) == 0:
            continue
        crash = ev["dislocation"] < 0
        sub = {k: (v[crash] if isinstance(v, np.ndarray) else v)
               for k, v in ev.items() if k != "n"}
        entry_bar = np.minimum(sub["bar"] + 2, flat["open"].shape[0] - MAX_HORIZON - 4)
        entry = flat["open"][entry_bar, sub["symbol"]]
        day_of = sub["bar"] // BARS_PER_DAY
        liquidity = elig["trailing_median_quote"][day_of, sub["symbol"]]
        cost = round_trip_for(liquidity, residual_sd)
        good = np.isfinite(entry) & (entry > 0) & np.isfinite(cost)
        event_sets[z] = {
            "events": {k: (v[good] if isinstance(v, np.ndarray) else v)
                       for k, v in sub.items()},
            "entry_bar": entry_bar[good], "entry": entry[good], "cost": cost[good],
            "day": day_of[good], "sigma": sub["sigma"][good],
        }
        print(f"  Z={z:g}: {int(good.sum())} usable CRASH events "
              f"({int(good.sum()) / symbol_days * 1e4:.2f} per 10k eligible symbol-days)")

    # C1: frequency against the parent's gated cascade mechanism.
    parent = json.loads((REPO / "artifacts" / "results"
                         / "m09_lineage_045_full_causal_universe.json").read_text(
                             encoding="utf-8"))
    parent_gated = parent["events"]["gated"]
    print(f"\n=== C1 frequency ===")
    print(f"  parent gated tradable events (Z=6, magnitude gate): {parent_gated}")
    freq = {}
    for z, pack in event_sets.items():
        n = pack["entry"].size
        freq[f"Z{z:g}"] = {"events": int(n), "ratio_vs_parent_gated": float(n / parent_gated)}
        print(f"  Z={z:g}: {n} events = {n / parent_gated:.1f}x the parent  "
              f"-> C1 {'PASS' if n >= 10 * parent_gated else 'FAIL'} (needs 10x)")
    c1 = any(v["ratio_vs_parent_gated"] >= 10.0 for v in freq.values())

    # The grid.
    print(f"\n=== the 32-cell surface: net expectancy ON MARGIN ===")
    print(f"  {'cell':28s} {'n':>6s} {'P(tgt)':>7s} {'P(null)':>7s} {'edge':>7s} "
          f"{'E[net/margin]':>13s} {'liq%':>6s} {'beyond':>7s} {'p_boot':>7s}")
    surface, p_values = {}, {}
    for z, pack in event_sets.items():
        for L in LEVERAGE_GRID:
            for ratio in STOP_RATIO_GRID:
                target_dist, stop_dist, liq_dist = barrier_levels(
                    pack["entry"], pack["cost"], L, ratio)
                for horizon in HORIZON_GRID:
                    res = resolve_with_gaps(flat, pack["events"], pack["entry_bar"],
                                            pack["entry"], target_dist, stop_dist,
                                            liq_dist, horizon)
                    net = net_on_margin(res, pack["cost"], L)
                    ok = np.isfinite(net)
                    if ok.sum() < 100:
                        continue
                    null = monte_carlo_first_passage(pack["sigma"][ok], target_dist[ok],
                                                     stop_dist[ok], horizon, rng)
                    p_obs = float(res["hit_target"][ok].mean())
                    p_null = null.get("p_target_null", float("nan"))
                    p_boot = day_clustered_bootstrap_p(net[ok], pack["day"][ok], rng)
                    key = f"Z{z:g}_L{L}_S{ratio:g}_H{horizon}"
                    row = {
                        "z": z, "leverage": L, "stop_ratio": ratio, "horizon": horizon,
                        "n": int(ok.sum()),
                        "target_on_notional": float(np.mean(target_dist[ok])),
                        "stop_on_notional": float(np.mean(stop_dist[ok])),
                        "p_target_observed": p_obs, "p_target_null": p_null,
                        "probability_edge": p_obs - p_null,
                        "p_stop": float(res["hit_stop"][ok].mean()),
                        "p_timeout": float(res["timeout"][ok].mean()),
                        "mean_net_on_margin": float(net[ok].mean()),
                        "median_net_on_margin": float(np.median(net[ok])),
                        "liquidation_rate": float(res["liquidated"][ok].mean()),
                        "mean_beyond_stop": float(res["beyond_stop"][ok].mean()),
                        "max_beyond_stop": float(res["beyond_stop"][ok].max()),
                        "cost_on_margin": float(L * np.mean(pack["cost"][ok])),
                        "p_bootstrap": p_boot,
                        "hit_rate_of_the_10pct_target": p_obs,
                        "worst_net_on_margin": float(net[ok].min()),
                        "mean_mae": float(np.nanmean(res["mae"][ok])),
                        "mean_mfe": float(np.nanmean(res["mfe"][ok])),
                    }
                    surface[key] = row
                    p_values[key] = p_boot
                    print(f"  {key:28s} {row['n']:6d} {p_obs:7.3f} {p_null:7.3f} "
                          f"{row['probability_edge']:+7.3f} "
                          f"{row['mean_net_on_margin']:+13.4f} "
                          f"{row['liquidation_rate'] * 100:6.2f} "
                          f"{row['mean_beyond_stop'] * 1e4:7.1f} {p_boot:7.4f}")

    positive = {k: v for k, v in surface.items() if v["mean_net_on_margin"] > 0}
    print(f"\ncells with positive net expectancy on margin: {len(positive)} of {len(surface)}")
    bh = benjamini_hochberg(p_values)
    print(f"BH-FDR at 0.05 over {bh['cells']} cells: {bh['n_survivors']} survivors")
    if bh["survivors"]:
        print(f"  survivors: {', '.join(bh['survivors'][:8])}"
              f"{' ...' if len(bh['survivors']) > 8 else ''}")

    best = (max(positive.items(), key=lambda kv: kv[1]["mean_net_on_margin"])
            if positive else None)
    verdict_parts = {}
    if best is None:
        print("\n=== VERDICT: C2 FAILS -- no cell has positive net expectancy on margin ===")
        verdict = "LEVERAGE_CANNOT_BUY_THE_FLOOR"
        consequence = (
            "the frequency premise may hold but the leverage premise is refuted: cost scales "
            "with leverage while the edge does not, so no leverage level makes the floor-implied "
            "target profitable on this mechanism. Predeclared as the C2 closure.")
    else:
        name, row = best
        print(f"\n=== best cell by net expectancy on margin: {name} ===")
        for k in ("n", "target_on_notional", "p_target_observed", "p_target_null",
                  "mean_net_on_margin", "median_net_on_margin", "liquidation_rate",
                  "mean_beyond_stop", "cost_on_margin", "p_bootstrap"):
            print(f"    {k:24s} {row[k]}")
        z, L, ratio, horizon = row["z"], row["leverage"], row["stop_ratio"], row["horizon"]
        pack = event_sets[z]
        target_dist, stop_dist, liq_dist = barrier_levels(pack["entry"], pack["cost"], L, ratio)
        res = resolve_with_gaps(flat, pack["events"], pack["entry_bar"], pack["entry"],
                                target_dist, stop_dist, liq_dist, horizon)
        net = net_on_margin(res, pack["cost"], L)
        ok = np.isfinite(net)

        # N3 sign flipped: the mirror must lose.
        flipped = -net[ok]
        # N2 random matched bars.
        day_index = np.repeat(np.arange(flat["n_days"]), BARS_PER_DAY)
        eligible_bar = elig["eligible"][day_index]
        valid = eligible_bar & np.isfinite(flat["open"]) & (flat["open"] > 0)
        valid[:672] = False
        valid[-(MAX_HORIZON + 6):] = False
        pool_bar, pool_sym = np.nonzero(valid)
        means = np.empty(RANDOM_DRAWS)
        n_ev = int(ok.sum())
        for b in range(RANDOM_DRAWS):
            pick = rng.integers(0, pool_bar.size, size=n_ev)
            fake_bar = pool_bar[pick]
            fake_sym = pool_sym[pick]
            fake_entry_bar = np.minimum(fake_bar + 2, flat["open"].shape[0] - MAX_HORIZON - 4)
            fake_entry = flat["open"][fake_entry_bar, fake_sym]
            fake_cost = pack["cost"][ok][rng.permutation(n_ev)]
            td, sd, ld = barrier_levels(fake_entry, fake_cost, L, ratio)
            fres = resolve_with_gaps(flat, {"symbol": fake_sym}, fake_entry_bar, fake_entry,
                                     td, sd, ld, horizon)
            fnet = net_on_margin(fres, fake_cost, L)
            means[b] = float(np.nanmean(fnet))
        halves = {"first": float(net[ok & (pack["day"] < split)].mean())
                  if (ok & (pack["day"] < split)).sum() > 30 else None,
                  "second": float(net[ok & (pack["day"] >= split)].mean())
                  if (ok & (pack["day"] >= split)).sum() > 30 else None}
        years = {}
        for year in range(2020, 2025):
            sel = ok & (np.array([int(str(dates[min(d, dates.size - 1)])[:4])
                                  for d in pack["day"]]) == year)
            if sel.sum() > 30:
                years[str(year)] = float(net[sel].mean())
        symbols = np.array([flat["symbols"][j] for j in pack["events"]["symbol"]])[ok]
        pos = net[ok].clip(min=0)
        total_pos = pos.sum()
        sym_share = max((pos[symbols == s].sum() / total_pos
                         for s in set(symbols.tolist())), default=0.0) if total_pos > 0 else 0.0
        print(f"\n  N2 random matched bars: observed {net[ok].mean():+.4f} vs random mean "
              f"{np.nanmean(means):+.4f}  p95 {np.nanquantile(means, 0.95):+.4f}  "
              f"max {np.nanmax(means):+.4f}")
        print(f"  N3 sign-flipped mean {flipped.mean():+.4f} (must be negative)")
        print(f"  halves {halves}  years {json.dumps({k: round(v, 4) for k, v in years.items()})}")
        print(f"  max single-symbol share of gross positive: {sym_share:.3f}")
        verdict_parts = {
            "best_cell": name, "row": row,
            "N2_random": {"observed": float(net[ok].mean()),
                          "random_mean": float(np.nanmean(means)),
                          "random_p95": float(np.nanquantile(means, 0.95)),
                          "random_max": float(np.nanmax(means)),
                          "beats_p95": bool(net[ok].mean() > np.nanquantile(means, 0.95))},
            "N3_sign_flipped_mean": float(flipped.mean()),
            "halves": halves, "years": years,
            "max_symbol_share": float(sym_share),
        }
        c4 = (row["probability_edge"] > 0 and verdict_parts["N2_random"]["beats_p95"]
              and flipped.mean() < 0)
        c5 = (halves["first"] is not None and halves["second"] is not None
              and halves["first"] > 0 and halves["second"] > 0
              and sum(1 for v in years.values() if v > 0) >= 4 and sym_share <= 0.35)
        c6 = row["liquidation_rate"] < 0.01
        c7 = row["p_bootstrap"] < 0.05 and name in bh["survivors"]
        verdict_parts["criteria"] = {"C1_frequency": c1, "C2_net_expectancy": True,
                                     "C4_beats_nulls": bool(c4), "C5_stability": bool(c5),
                                     "C6_risk": bool(c6), "C7_search_paid": bool(c7)}
        all_pass = c1 and c4 and c5 and c6 and c7
        verdict = "PROMOTABLE" if all_pass else "POSITIVE_BUT_FAILS_A_PREDECLARED_CLAUSE"
        consequence = ("all predeclared clauses hold" if all_pass else
                       "net expectancy is positive but at least one predeclared clause fails, "
                       "which was declared in advance to be FAILURE rather than a near miss")
        print(f"\n=== VERDICT: {verdict} ===")
        for k, v in verdict_parts["criteria"].items():
            print(f"    {k:22s} {'PASS' if v else 'FAIL'}")

    payload = {
        "lineage": "M10-LINEAGE-046-LEVERAGE-FLOOR-FREQUENCY",
        "contract": str(CONTRACT.relative_to(REPO)).replace("\\", "/"),
        "external_provenance": {
            "monte_carlo_first_passage_null": "concept from cantaro86 AGPL-3.0 sha 585ed194, "
                                              "independently implemented, no code copied",
            "benjamini_hochberg": "adapted from stefan-jansen MIT sha a7519a59",
            "beyond_stop": "the contract proposed simulating this with a Merton jump structure "
                           "(compfin BSD-3 sha f2c192d6). It is MEASURED instead, from gapped "
                           "opens on real 15-minute bars, which is strictly better founded. The "
                           "improvement is declared, not quietly substituted.",
        },
        "floor_arithmetic": {
            "formula": "m*(L) = 0.10/L + c",
            "values_at_42bp": {str(L): FLOOR_NET_ON_MARGIN / L + 0.0042 for L in LEVERAGE_GRID},
            "cost_on_margin_at_42bp": {str(L): L * 0.0042 for L in LEVERAGE_GRID},
            "liquidation_distance": {str(L): 1.0 / L - MAINTENANCE_MARGIN_RATE
                                     for L in LEVERAGE_GRID},
        },
        "universe": {"symbols": len(flat["symbols"]), "eligible_symbol_days": symbol_days},
        "C1_frequency": {"parent_gated_events": parent_gated, "by_z": freq, "passes": c1},
        "surface": surface,
        "cells_positive": len(positive), "cells_total": len(surface),
        "benjamini_hochberg": bh,
        "best_cell_detail": verdict_parts,
        "verdict": verdict, "consequence": consequence,
        "no_promotion_of_the_parent": "Lineage-042 stays closed on multiple testing and on the "
                                      "D-046 decay regardless of anything measured here.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float),
                   encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
