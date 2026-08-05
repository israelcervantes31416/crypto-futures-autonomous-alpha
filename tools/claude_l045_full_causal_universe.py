"""Lineage-045: remove my own rank cap, and let clause F3 fail without the sample-size excuse.

Lineage-044 diagnosed the bottleneck precisely. The event rate per eligible symbol-day is
essentially constant across liquidity strata -- 0.0387 for the frozen forty, 0.0383 for ranks
21-60 -- so target-first positives scale with ELIGIBLE SYMBOL-DAYS and nothing else. The rank
cap was the restriction, not the universe.

This lineage acquires nothing. The 206 symbols already on disk cover 87 percent of the symbol-days
the unrestricted rule admits, so removing the cap buys 3.06x the frozen forty's symbol-days from
data already checksum-verified. Eligibility becomes the causal conditions alone: 90 days of listing
history, the prior day printed at least 48 of 96 bars, trailing 30-day median daily quote volume at
least 5M USDT. No ranking, no stratum, nothing left to tune.

The L042 rule and the L043 estimator are frozen in every declared respect, because changing the
estimator and the sample together would make the two effects inseparable when isolating the sample
effect is the entire purpose.

A POWER_CHECK runs alongside F3: at least 40 gated positives. L043 had 12, L044 had 1. Below 40
this is another powerless measurement and says so rather than reporting a Brier score on a dozen
events as though it meant something. And if the power check PASSES while F3 still fails, the
sample-size excuse is gone and F3 is measured unsatisfiable for this mechanism and this estimator
class -- which closes the promotion route for the whole cascade family.

Reads only TRAIN. No sealed split, no network, no credentials, no mainnet, no orders.

Contract: artifacts/freezes/m09_lineage_045_full_causal_universe_development_contract.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO))
from claude_l029_dispersion_conditional_overlay import (  # noqa: E402
    DRAWDOWN_BUDGET, SEED, bootstrap_p95_drawdown,
)
from claude_l041_cascade_engine import (  # noqa: E402
    CAPITAL, FEATURES, build_features, concentration, market_regression, metrics,
)
from claude_l041_cascade_events import (  # noqa: E402
    BARS_PER_DAY, MAX_HORIZON, WALK_FORWARD_SPLIT, Z_THRESHOLDS,
)
from claude_l042_magnitude_gated_cascade import (  # noqa: E402
    FROZEN, MAX_STOP, PRIMARY_ENTRY_OFFSET, PRIMARY_GATE, causal_gate, resolve,
)
from claude_l043_calibrated_target_probability import (  # noqa: E402
    DECLARED_FEATURES, calibration_report, decile_lift, walk_forward_probability,
)
from claude_l044_thin_stratum_cascade import (  # noqa: E402
    LIQUIDITY_WINDOW_DAYS, MIN_BARS_PER_DAY, MIN_MEDIAN_DAILY_QUOTE, NOTIONAL_LADDER,
    ROUND_TRIP_FLOOR, detect_thin_events, gated_replay, residual_sd_of_spread_fit,
    round_trip_for,
)

MAJORS = REPO / "data" / "derived" / "intraday" / "train_15m_panel.npz"
THIN = REPO / "data" / "derived" / "intraday" / "train_15m_thin_stratum.npz"
CONTRACT = (REPO / "artifacts" / "freezes"
            / "m09_lineage_045_full_causal_universe_development_contract.json")
OUT = REPO / "artifacts" / "results" / "m09_lineage_045_full_causal_universe.json"

POWER_CHECK_MIN_GATED_POSITIVES = 40
RANDOM_DRAWS = 200
FIELDS = ("open", "high", "low", "close", "quote_volume", "trades", "taker_buy_quote")


def load_combined_panel() -> dict:
    """One 15-minute grid over both panels. Float32 for the three volume fields.

    Prices stay float64 because log returns and barrier comparisons are computed from them;
    quote volume, trade count and taker volume appear only inside ratios, where float32 is
    ample and the memory matters at 206 symbols.
    """
    with np.load(MAJORS, allow_pickle=True) as source:
        majors = {key: source[key] for key in source.files}
    with np.load(THIN, allow_pickle=True) as source:
        thin = {key: source[key] for key in source.files}
    if not np.array_equal(majors["day_ms"], thin["day_ms"]):
        raise ValueError("the two panels are not on the same day grid")
    day_ms = majors["day_ms"].astype(np.int64)
    symbols = [str(s) for s in majors["symbols"]] + [str(s) for s in thin["symbols"]]
    if len(set(symbols)) != len(symbols):
        raise ValueError("a symbol appears in both panels; the union would double-count it")
    n_days = day_ms.size
    flat: dict[str, np.ndarray] = {}
    for key in FIELDS:
        dtype = np.float64 if key in ("open", "high", "low", "close") else np.float32
        cube = np.concatenate([majors[key], thin[key]], axis=1).astype(dtype)
        flat[key] = np.transpose(cube, (0, 2, 1)).reshape(n_days * BARS_PER_DAY, len(symbols))
        del cube
    bar_ms = (day_ms[:, None]
              + np.arange(BARS_PER_DAY, dtype=np.int64)[None, :] * 900_000).reshape(-1)
    return {"symbols": symbols, "day_ms": day_ms, "bar_ms": bar_ms, "n_days": n_days,
            "n_majors": len(majors["symbols"]), **flat}


def unrestricted_eligibility(flat: dict) -> dict:
    """The causal conditions alone. No ranking, no stratum, nothing left to tune."""
    n_days, n_sym = flat["n_days"], len(flat["symbols"])
    close = flat["close"].reshape(n_days, BARS_PER_DAY, n_sym)
    qv = flat["quote_volume"].reshape(n_days, BARS_PER_DAY, n_sym)
    bars_printed = np.isfinite(close).sum(axis=1)
    daily_quote = np.nansum(np.where(np.isfinite(qv), qv, 0.0), axis=1).astype(np.float64)
    printed_day = bars_printed > 0
    listed_before = np.cumsum(printed_day, axis=0) - printed_day
    age_ok = listed_before >= 90
    prior = np.vstack([np.zeros((1, n_sym)), bars_printed[:-1]])
    outage_ok = prior >= MIN_BARS_PER_DAY
    liq_ok = np.zeros((n_days, n_sym), dtype=bool)
    trailing = np.full((n_days, n_sym), np.nan)
    for day in range(LIQUIDITY_WINDOW_DAYS, n_days):
        median = np.median(daily_quote[day - LIQUIDITY_WINDOW_DAYS:day], axis=0)
        trailing[day] = median
        liq_ok[day] = median >= MIN_MEDIAN_DAILY_QUOTE
    eligible = age_ok & outage_ok & liq_ok
    return {"eligible": eligible, "eligible_per_day": eligible.sum(axis=1),
            "trailing_median_quote": trailing, "bars_printed": bars_printed}


def main() -> None:
    if not CONTRACT.exists():
        raise SystemExit("the L045 contract must exist and be committed before measuring")
    rng = np.random.default_rng(SEED + 4)
    flat = load_combined_panel()
    elig = unrestricted_eligibility(flat)
    residual_sd = residual_sd_of_spread_fit()
    symbol_days = int(elig["eligible"].sum())
    print(f"combined panel: {flat['n_days']} days x {len(flat['symbols'])} symbols "
          f"({flat['n_majors']} majors + {len(flat['symbols']) - flat['n_majors']} acquired)")
    print(f"  eligible symbol-days {symbol_days:,}  "
          f"({symbol_days / 65272:.2f}x the frozen forty's 65,272)")
    print(f"  eligible names/day: mean {elig['eligible_per_day'].mean():.1f}, "
          f"max {elig['eligible_per_day'].max()}")

    print("\n=== replication: the Z gradient on the unrestricted universe ===")
    gradient = {}
    for z in Z_THRESHOLDS:
        ev = detect_thin_events(flat, elig, FROZEN["k"], z)
        if ev.get("n", 0) == 0:
            continue
        crash = ev["dislocation"] < 0
        sub = {k: (v[crash] if isinstance(v, np.ndarray) else v)
               for k, v in ev.items() if k != "n"}
        d = np.abs(sub["dislocation"])
        res = resolve(flat, sub, side=1, target_dist=FROZEN["target"] * d,
                      stop_dist=np.minimum(FROZEN["stop"] * d, MAX_STOP),
                      horizon=FROZEN["horizon"], entry_offset=PRIMARY_ENTRY_OFFSET)
        ok = np.isfinite(res["gross"])
        g = res["gross"][ok]
        days = (sub["bar"] // BARS_PER_DAY)[ok]
        per_day = np.array([g[days == u].mean() for u in np.unique(days)])
        gradient[f"Z{z:g}"] = {
            "events": int(crash.sum()), "resolved": int(g.size),
            "mean_gross_pct": float(g.mean() * 100.0),
            "median_gross_pct": float(np.median(g) * 100.0),
            "target_first": int(res["hit_target"][ok].sum()),
            "t_clustered_by_day": float(g.mean() / (np.std(per_day, ddof=1)
                                                   / np.sqrt(per_day.size))),
        }
        r = gradient[f"Z{z:g}"]
        print(f"  Z={z:g}  n={r['events']:6d}  mean {r['mean_gross_pct']:+7.3f}%  "
              f"median {r['median_gross_pct']:+7.3f}%  target-first {r['target_first']:5d}  "
              f"t(day) {r['t_clustered_by_day']:+6.2f}")

    events = detect_thin_events(flat, elig, FROZEN["k"], FROZEN["z"])
    crash = events["dislocation"] < 0
    events = {k: (v[crash] if isinstance(v, np.ndarray) else v)
              for k, v in events.items() if k != "n"}
    print(f"\nfrozen configuration: {events['bar'].size} CRASH events at K=4 Z=6")
    features = build_features(flat, elig, events, FROZEN["k"])
    d = np.abs(events["dislocation"])
    outcomes = resolve(flat, events, side=1, target_dist=FROZEN["target"] * d,
                       stop_dist=np.minimum(FROZEN["stop"] * d, MAX_STOP),
                       horizon=FROZEN["horizon"], entry_offset=PRIMARY_ENTRY_OFFSET)
    gate, _ = causal_gate(events, PRIMARY_GATE)
    label = outcomes["hit_target"].astype(np.float64)

    day_of_event = events["bar"] // BARS_PER_DAY
    liquidity = elig["trailing_median_quote"][day_of_event, events["symbol"]]
    cost = round_trip_for(liquidity, residual_sd)
    above_floor = float((cost > ROUND_TRIP_FLOOR + 1e-12).mean())
    print(f"  liquidity-scaled cost: median {np.nanmedian(cost) * 1e4:.1f}bp, "
          f"p90 {np.nanquantile(cost, 0.90) * 1e4:.1f}bp, "
          f"max {np.nanmax(cost) * 1e4:.1f}bp; "
          f"{above_floor * 100:.1f}% of events charged ABOVE the 42bp floor")

    print("\n=== F3 retest at the new sample size ===")
    columns = [FEATURES.index(name) for name in DECLARED_FEATURES]
    model = walk_forward_probability(features[:, columns], label, events["bar"],
                                    outcomes["resolution_bar"], flat["n_days"])
    p = model["p_hat"]
    full_cal = calibration_report(p, label)
    gated_cal = calibration_report(p[gate], label[gate])
    lift = decile_lift(p[gate], label[gate], rng)
    print(f"  {model['refits']} refits, {int(np.isfinite(p).sum())} of {p.size} events scored")
    for name, rep in (("ALL scored", full_cal), ("GATED", gated_cal)):
        if rep.get("insufficient"):
            print(f"  {name}: insufficient (n={rep['n']})")
            continue
        print(f"  {name}: n={rep['n']} pos={rep['positives']} base {rep['base_rate']:.4f}  "
              f"Brier {rep['brier']:.5f} vs base {rep['brier_at_base_rate']:.5f} "
              f"beats={rep['beats_base_rate']}  ECE {rep['expected_calibration_error']:.4f} "
              f"within={rep['ece_within_limit']}  monotone={rep['reliability_monotone']}  "
              f"AUC {rep['auc']:.4f}")
        for row in rep["reliability"]:
            print(f"    bin {row['bin']}  predicted {row['mean_predicted']:.4f}  "
                  f"observed {row['observed']:.4f}  n={row['n']:5d}  pos={row['positives']}")
    if not lift.get("insufficient"):
        print(f"  decile lift: top {lift['top_decile_rate']:.4f} vs bottom "
              f"{lift['bottom_decile_rate']:.4f}  diff {lift['difference']:+.4f}  "
              f"p={lift['p_value']:.4f}")

    gated_positives = int(gated_cal.get("positives", 0))
    power_ok = gated_positives >= POWER_CHECK_MIN_GATED_POSITIVES
    p1 = bool(gated_cal.get("beats_base_rate")) and not gated_cal.get("insufficient")
    p2 = bool(gated_cal.get("ece_within_limit")) and bool(gated_cal.get("reliability_monotone"))
    p3 = (not lift.get("insufficient") and lift.get("difference", -1) > 0
          and lift.get("p_value", 1.0) < 0.05)
    f3 = p1 and p2 and p3

    print(f"\n  POWER_CHECK: {gated_positives} gated positives "
          f"(needs {POWER_CHECK_MIN_GATED_POSITIVES}) -> {'PASS' if power_ok else 'FAIL'}")
    print(f"  P1 {'PASS' if p1 else 'FAIL'}   P2 {'PASS' if p2 else 'FAIL'}   "
          f"P3 {'PASS' if p3 else 'FAIL'}   ->  F3 {'SATISFIED' if f3 else 'NOT met'}")

    print("\n=== economics, liquidity-scaled cost, unrestricted universe ===")
    ladder, chosen = [], None
    for fraction in NOTIONAL_LADDER:
        run = gated_replay(flat, elig, events, features, outcomes, gate, cost,
                           notional_fraction=fraction, policy="GATED")
        m = metrics(run["daily"])
        boot = bootstrap_p95_drawdown(run["daily"], CAPITAL, rng)
        row = {"notional_fraction": fraction, **m, **boot,
               "within_budget": bool(boot["boot_p95"] <= DRAWDOWN_BUDGET),
               "trades": len(run["taken"])}
        ladder.append(row)
        if row["within_budget"]:
            chosen = (fraction, run, row)
    if chosen is None:
        fraction = NOTIONAL_LADDER[0]
        run = gated_replay(flat, elig, events, features, outcomes, gate, cost,
                           notional_fraction=fraction, policy="GATED")
        row = {"notional_fraction": fraction, **metrics(run["daily"]),
               **bootstrap_p95_drawdown(run["daily"], CAPITAL, rng),
               "within_budget": False, "trades": len(run["taken"])}
        print("  NO rung inside the drawdown budget; reporting the smallest")
    else:
        fraction, run, row = chosen
    print(f"  f={fraction:.2f}  trades {row['trades']}  ann {row['annualised_return'] * 100:+.2f}%"
          f"  Sharpe {row['daily_sharpe']:.3f}  p95DD {row['boot_p95'] * 100:.2f}%")
    capped = sum(1 for t in run["taken"] if t["participation_capped"])
    print(f"  participation capped {capped}/{max(len(run['taken']), 1)}; "
          f"declines {run['declines']}")

    controls = {}
    for policy in ("UNGATED", "RISK_PARITY_GATED", "SIGN_FLIPPED"):
        ctl = gated_replay(flat, elig, events, features, outcomes, gate, cost,
                           notional_fraction=fraction, policy=policy)
        cm = metrics(ctl["daily"])
        controls[policy] = {**cm, "trades": len(ctl["taken"])}
        print(f"  control {policy:20s} ann {cm['annualised_return'] * 100:+7.2f}%  "
              f"Sharpe {cm['daily_sharpe']:+6.3f}  trades {len(ctl['taken']):5d}")

    dates = flat["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    split = int(np.searchsorted(dates, WALK_FORWARD_SPLIT))
    halves = {"first_2020_2022": metrics(run["daily"][:split]),
              "second_2023_2024": metrics(run["daily"][split:])}
    years = {}
    for year in range(2020, 2025):
        sel = ((dates >= np.datetime64(f"{year}-01-01"))
               & (dates < np.datetime64(f"{year + 1}-01-01")))
        if sel.sum() > 100:
            years[str(year)] = metrics(run["daily"][sel])
    print(f"  halves {halves['first_2020_2022']['annualised_return'] * 100:+.2f}% / "
          f"{halves['second_2023_2024']['annualised_return'] * 100:+.2f}%   years " +
          " ".join(f"{y}:{v['annualised_return'] * 100:+.1f}%" for y, v in years.items()))
    conc = concentration(run["taken"], flat)
    print(f"  max symbol {conc.get('max_symbol_share_of_gross_positive', 0) * 100:.1f}% "
          f"({conc.get('max_symbol')})  max month "
          f"{conc.get('max_month_share_of_gross_positive', 0) * 100:.1f}%")

    # Random-bar control, matched in count and dislocation distribution to the gated set.
    day_index = np.repeat(np.arange(flat["n_days"]), BARS_PER_DAY)
    eligible_bar = elig["eligible"][day_index]
    valid = eligible_bar & np.isfinite(flat["open"]) & (flat["open"] > 0)
    valid[:672] = False
    valid[-(MAX_HORIZON + 4):] = False
    pool_bar, pool_sym = np.nonzero(valid)
    d_gated = d[gate][np.isfinite(d[gate])]
    means = np.empty(RANDOM_DRAWS)
    for b in range(RANDOM_DRAWS):
        pick = rng.integers(0, pool_bar.size, size=d_gated.size)
        dd = d_gated[rng.permutation(d_gated.size)]
        fake = {"bar": pool_bar[pick], "symbol": pool_sym[pick], "dislocation": -dd}
        res = resolve(flat, fake, side=1, target_dist=dd,
                      stop_dist=np.minimum(dd, MAX_STOP), horizon=FROZEN["horizon"],
                      entry_offset=PRIMARY_ENTRY_OFFSET)
        gg = res["gross"][np.isfinite(res["gross"])]
        means[b] = float(gg.mean()) if gg.size else np.nan
    gated_gross = outcomes["gross"][gate]
    gated_gross = gated_gross[np.isfinite(gated_gross)]
    random_ctl = {
        "draws": RANDOM_DRAWS, "matched_n": int(d_gated.size),
        "observed_gated_mean_pct": float(gated_gross.mean() * 100.0),
        "random_mean_pct": float(np.nanmean(means) * 100.0),
        "random_p95_pct": float(np.nanquantile(means, 0.95) * 100.0),
        "random_max_pct": float(np.nanmax(means) * 100.0),
        "beats_p95": bool(gated_gross.mean() > np.nanquantile(means, 0.95))}
    print(f"\n  random-bar: observed gated {random_ctl['observed_gated_mean_pct']:+.3f}% vs "
          f"random p95 {random_ctl['random_p95_pct']:+.3f}% max "
          f"{random_ctl['random_max_pct']:+.3f}%  beats p95: {random_ctl['beats_p95']}")

    monotone = all(
        gradient[f"Z{Z_THRESHOLDS[i]:g}"]["mean_gross_pct"]
        <= gradient[f"Z{Z_THRESHOLDS[i + 1]:g}"]["mean_gross_pct"] + 1e-9
        for i in range(len(Z_THRESHOLDS) - 1)
        if f"Z{Z_THRESHOLDS[i]:g}" in gradient and f"Z{Z_THRESHOLDS[i + 1]:g}" in gradient)
    replicates = monotone and random_ctl["beats_p95"] and gated_gross.mean() > 0

    if power_ok and not f3:
        verdict = "F3_UNSATISFIABLE_AT_ADEQUATE_POWER"
        consequence = (
            "the sample-size excuse is gone. Clause F3 is measured to be out of reach for this "
            "mechanism with this estimator class, and because F3 is a hard promotion gate this "
            "CLOSES the promotion route for the entire cascade family. Predeclared as the "
            "consequence before running; it is not softened here.")
    elif f3:
        verdict = "F3_SATISFIED"
        consequence = (
            "F3 is met for the first time in this project. L042 loses one of its three "
            "independent blocks; multiple testing and the D-042 decay remain untouched, so "
            "nothing promotes.")
    else:
        verdict = "STILL_UNDERPOWERED"
        consequence = (f"only {gated_positives} gated positives against a declared "
                       f"{POWER_CHECK_MIN_GATED_POSITIVES}. This is another powerless "
                       "measurement and says so rather than reporting a Brier score as evidence.")
    print(f"\n=== VERDICT: {verdict} ===")
    print(f"  replication {'PASS' if replicates else 'FAIL'}   {consequence}")

    payload = {
        "lineage": "M09-LINEAGE-045-FULL-CAUSAL-UNIVERSE",
        "contract": str(CONTRACT.relative_to(REPO)).replace("\\", "/"),
        "universe": {
            "symbols": len(flat["symbols"]), "majors": flat["n_majors"],
            "acquired": len(flat["symbols"]) - flat["n_majors"],
            "eligible_symbol_days": symbol_days,
            "ratio_vs_frozen_forty": symbol_days / 65272,
            "eligible_per_day_mean": float(elig["eligible_per_day"].mean()),
            "rule": "causal conditions only: 90 days listing history, prior day >=48 bars, "
                    "trailing 30-day median daily quote volume >=5M USDT. No rank, no stratum.",
            "declared_data_bound": "206 of the 314 symbols the rule admits, biasing toward names "
                                   "once in the top 60 by liquidity. The missing 108 would add "
                                   "13 percent of symbol-days for 6,480 probes.",
        },
        "cost_model": {"median_bps": float(np.nanmedian(cost) * 1e4),
                       "p90_bps": float(np.nanquantile(cost, 0.90) * 1e4),
                       "max_bps": float(np.nanmax(cost) * 1e4),
                       "share_above_42bp_floor": above_floor,
                       "residual_sd": residual_sd},
        "z_gradient": gradient,
        "events": {"total": int(events["bar"].size), "target_first": int(label.sum()),
                   "gated": int(gate.sum()), "gated_target_first": int(label[gate].sum()),
                   "scored": int(np.isfinite(p).sum())},
        "F3": {"power_check_min": POWER_CHECK_MIN_GATED_POSITIVES,
               "gated_scored_positives": gated_positives, "power_ok": power_ok,
               "P1": p1, "P2": p2, "P3": p3, "satisfied": f3,
               "calibration_all": full_cal, "calibration_gated": gated_cal,
               "decile_lift": lift, "refits": model["refits"]},
        "economics": {"operating_point": row, "ladder": ladder, "controls": controls,
                      "halves": halves, "years": years, "concentration": conc,
                      "participation_capped": capped, "declines": run["declines"]},
        "random_bar_control": random_ctl,
        "replicates": replicates,
        "verdict": verdict, "consequence": consequence,
        "no_promotion_sought": "L042 stays blocked by multiple testing and by the D-042 decay "
                               "whatever this measures.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float),
                   encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
