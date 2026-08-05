"""Lineage-044: does the cascade mechanism survive a move to thinner names?

Two questions, and the second is the one that matters more.

  POWER        Lineage-043 measured that clause F3 of the economic floor is blocked by the
               POSITIVE COUNT -- 97 target-first events, 12 in the scored gated subset -- not by
               the estimator. 166 new symbols should raise that roughly in proportion to
               symbol-days. Near-mechanical, and not evidence of anything economic.
  GENERALITY   the Lineage-042 rule is frozen in every respect and applied to symbols this
               project has never seen at 15-minute resolution. If the mechanism does NOT
               replicate, the frozen-40 headline is composition-specific and my own prior result
               is weakened rather than extended. The contract records in advance that this would
               be reported as a decisive negative rather than a reason to hunt for a stratum
               where it works.

Costs are deliberately harsher here. A flat 42bp was calibrated on majors; the per-symbol
half-spread is instead fitted from the measured 2023-06 books against LIQUIDITY -- a correction
recorded in the contract, because the clause originally named the spread-versus-move elasticity
by mistake -- pushed to the expensive side of its own residuals, and floored at 42bp so the thin
stratum can never be charged less than the majors. Flat 42bp and flat 80bp are reported beside it.

Reads only TRAIN. No sealed split, no network, no credentials, no mainnet, no orders.

Contract: artifacts/freezes/m09_lineage_044_thin_stratum_cascade_development_contract.json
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
    BAR_SECONDS, CAPITAL, FEATURES, MAX_CONCURRENT, MAX_GROSS_FRACTION, PARTICIPATION_CAP,
    build_features, calibration, concentration, market_regression, metrics,
)
from claude_l041_cascade_events import (  # noqa: E402
    BARS_PER_DAY, MAX_HORIZON, VOL_FLOOR_BAR, VOL_MIN_COUNT, VOL_WINDOW, WALK_FORWARD_SPLIT,
    Z_THRESHOLDS, _rolling_std_excluding, first_passage,
)
from claude_l042_magnitude_gated_cascade import (  # noqa: E402
    FROZEN, MAX_STOP, MIN_NOTIONAL, PRIMARY_ENTRY_OFFSET, PRIMARY_GATE, causal_gate, resolve,
)
from claude_l043_calibrated_target_probability import (  # noqa: E402
    DECLARED_FEATURES, ECE_LIMIT, calibration_report, decile_lift, walk_forward_probability,
)

PANEL = REPO / "data" / "derived" / "intraday" / "train_15m_thin_stratum.npz"
MAJORS = REPO / "data" / "derived" / "intraday" / "train_15m_panel.npz"
DAILY = REPO / "data" / "derived" / "universe" / "usdm_daily_full_universe.npz"
CONTRACT = (REPO / "artifacts" / "freezes"
            / "m09_lineage_044_thin_stratum_cascade_development_contract.json")
OUT = REPO / "artifacts" / "results" / "m09_lineage_044_thin_stratum_cascade.json"

MIN_BARS_PER_DAY = 48
LIQUIDITY_WINDOW_DAYS = 30
MIN_MEDIAN_DAILY_QUOTE = 5_000_000.0
NOTIONAL_LADDER = (0.02, 0.04, 0.06, 0.08, 0.10, 0.15, 0.20, 0.30)
BREADTH_THRESHOLD = 0.7
MAX_SAME_DIRECTION_WHEN_BROAD = 2
RANDOM_DRAWS = 200

# Spread-versus-liquidity cross-section from the measured 2023-06 books. See the contract's
# corrections_after_declaration block for why this replaces the 0.176 move-size elasticity.
SPREAD_INTERCEPT = 11.4805
SPREAD_SLOPE = -0.6555
SPREAD_RESIDUAL_SD = None          # computed at run time from the same six measured symbols
FEE_BPS_PER_SIDE = 6.0
SLIPPAGE_MULTIPLE_OF_HALF_SPREAD = 2.0
ROUND_TRIP_FLOOR = 0.0042


def load_thin_panel() -> dict:
    """Flatten (day, symbol, bar) into a contiguous (bar, symbol) grid, carrying membership."""
    with np.load(PANEL, allow_pickle=True) as source:
        raw = {key: source[key] for key in source.files}
    day_ms = raw["day_ms"].astype(np.int64)
    if not np.all(np.diff(day_ms) == 86_400_000):
        raise ValueError("day_ms is not contiguous daily")
    symbols = [str(s) for s in raw["symbols"]]
    n_days = day_ms.size
    flat: dict[str, np.ndarray] = {}
    for key in ("open", "high", "low", "close", "quote_volume", "trades", "taker_buy_quote"):
        cube = raw[key].astype(np.float64)
        flat[key] = np.transpose(cube, (0, 2, 1)).reshape(n_days * BARS_PER_DAY, len(symbols))
    bar_ms = (day_ms[:, None]
              + np.arange(BARS_PER_DAY, dtype=np.int64)[None, :] * 900_000).reshape(-1)
    return {"symbols": symbols, "day_ms": day_ms, "bar_ms": bar_ms, "n_days": n_days,
            "stratum_membership": raw["stratum_membership"], **flat}


def thin_eligibility(flat: dict) -> dict:
    """Stored point-in-time stratum membership AND the parent's bar-level conditions."""
    n_days, n_sym = flat["n_days"], len(flat["symbols"])
    close = flat["close"].reshape(n_days, BARS_PER_DAY, n_sym)
    qv = flat["quote_volume"].reshape(n_days, BARS_PER_DAY, n_sym)
    bars_printed = np.isfinite(close).sum(axis=1)
    daily_quote = np.nansum(np.where(np.isfinite(qv), qv, 0.0), axis=1)
    prior_bars = np.vstack([np.zeros((1, n_sym)), bars_printed[:-1]])
    outage_ok = prior_bars >= MIN_BARS_PER_DAY
    liq_ok = np.zeros((n_days, n_sym), dtype=bool)
    trailing_median = np.full((n_days, n_sym), np.nan)
    for day in range(LIQUIDITY_WINDOW_DAYS, n_days):
        window = daily_quote[day - LIQUIDITY_WINDOW_DAYS:day]
        median = np.median(window, axis=0)
        trailing_median[day] = median
        liq_ok[day] = median >= MIN_MEDIAN_DAILY_QUOTE
    eligible = flat["stratum_membership"] & outage_ok & liq_ok
    return {"eligible": eligible, "eligible_per_day": eligible.sum(axis=1),
            "trailing_median_quote": trailing_median, "bars_printed": bars_printed}


def detect_thin_events(flat: dict, elig: dict, k: int, z: float) -> dict:
    """Frozen detection, identical in rule to the parent, on the thin grid."""
    close = flat["close"]
    n_bars = close.shape[0]
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = np.full_like(close, np.nan)
        ret[1:] = np.log(close[1:] / close[:-1])
    ret[~np.isfinite(ret)] = np.nan
    sigma = _rolling_std_excluding(ret, VOL_WINDOW, lag=k, min_count=VOL_MIN_COUNT)
    sigma = np.where(sigma >= VOL_FLOOR_BAR, sigma, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        dislocation = np.full_like(close, np.nan)
        dislocation[k:] = np.log(close[k:] / close[:-k])
        jump_z = dislocation / (sigma * np.sqrt(k))
    day_index = np.repeat(np.arange(flat["n_days"]), BARS_PER_DAY)
    eligible_bar = elig["eligible"][day_index]
    entry_open = np.full_like(close, np.nan)
    entry_open[:-2] = flat["open"][2:]
    fires = (eligible_bar & np.isfinite(jump_z) & (np.abs(jump_z) >= z)
             & np.isfinite(entry_open) & (entry_open > 0))
    fires[n_bars - MAX_HORIZON - 4:] = False
    rows: list[tuple[int, int]] = []
    for column in range(close.shape[1]):
        candidates = np.flatnonzero(fires[:, column])
        last = -MAX_HORIZON - 1
        for t in candidates:
            if t - last < MAX_HORIZON:
                continue
            rows.append((int(t), column))
            last = t
    if not rows:
        return {"n": 0}
    bar_idx = np.array([r[0] for r in rows], dtype=np.int64)
    sym_idx = np.array([r[1] for r in rows], dtype=np.int64)
    order = np.argsort(bar_idx, kind="stable")
    bar_idx, sym_idx = bar_idx[order], sym_idx[order]
    return {"n": bar_idx.size, "bar": bar_idx, "symbol": sym_idx,
            "jump_z": jump_z[bar_idx, sym_idx],
            "dislocation": dislocation[bar_idx, sym_idx],
            "sigma": sigma[bar_idx, sym_idx],
            "entry_price": entry_open[bar_idx, sym_idx], "k": k, "z": z}


def residual_sd_of_spread_fit() -> float:
    """Recompute the fit's residual spread so the conservative multiplier is not hard-coded."""
    measured = json.loads(
        (REPO / "artifacts" / "results"
         / "m09_lineage_041_event_conditional_spread.json").read_text(encoding="utf-8"))
    half = {s: v["median_half_spread_bps"] for s, v in measured["per_symbol"].items()}
    with np.load(DAILY, allow_pickle=True) as source:
        symbols = [str(s) for s in source["symbols"]]
        qv = source["quote_volume"]
        dates = source["day_ms"].astype(np.int64).astype(
            "datetime64[ms]").astype("datetime64[D]")
    june = np.array([str(d)[:7] == "2023-06" for d in dates])
    residuals = []
    for symbol, spread in half.items():
        if symbol not in symbols:
            continue
        column = qv[june, symbols.index(symbol)]
        column = column[np.isfinite(column) & (column > 0)]
        if not column.size:
            continue
        liquidity = float(np.median(column))
        fitted = SPREAD_INTERCEPT + SPREAD_SLOPE * np.log(liquidity)
        residuals.append(np.log(spread) - fitted)
    return float(np.std(np.asarray(residuals), ddof=1))


def round_trip_for(liquidity: np.ndarray, residual_sd: float) -> np.ndarray:
    """Per-symbol round-trip charge from measured liquidity, erring expensive, floored at 42bp."""
    with np.errstate(invalid="ignore", divide="ignore"):
        half_bps = np.exp(SPREAD_INTERCEPT + SPREAD_SLOPE * np.log(liquidity)
                          + residual_sd)
    half_bps = np.where(np.isfinite(half_bps), half_bps, 50.0)
    per_side = FEE_BPS_PER_SIDE + half_bps * (1.0 + SLIPPAGE_MULTIPLE_OF_HALF_SPREAD)
    return np.maximum(2.0 * per_side / 1e4, ROUND_TRIP_FLOOR)


def gated_replay(flat, elig, events, features, outcomes, gate, cost, *,
                 notional_fraction: float, policy: str) -> dict:
    """The parent's replay, with a per-event cost vector instead of one scalar."""
    daily = np.zeros(flat["n_days"])
    open_positions: list[dict] = []
    taken: list[dict] = []
    declines: dict[str, int] = {}
    breadth_col = FEATURES.index("breadth_extreme")
    order = np.argsort(events["bar"], kind="stable")
    side = 1
    for i in order:
        entry_bar = int(outcomes["entry_bar"][i])
        open_positions = [p for p in open_positions if p["resolution_bar"] > entry_bar]
        gross = outcomes["gross"][i]
        stop_distance = float(outcomes["stop_distance"][i])
        trade_side = -side if policy == "SIGN_FLIPPED" else side
        realised = -gross if policy == "SIGN_FLIPPED" else gross
        symbol = flat["symbols"][int(events["symbol"][i])]
        reason = None
        if not np.isfinite(gross) or not np.isfinite(stop_distance) or stop_distance <= 0:
            reason = "UNRESOLVABLE"
        elif policy != "UNGATED" and not gate[i]:
            reason = "BELOW_MAGNITUDE_GATE"
        elif len(open_positions) >= MAX_CONCURRENT:
            reason = "CONCURRENCY_CAP"
        elif any(p["symbol"] == symbol for p in open_positions):
            reason = "SYMBOL_ALREADY_OPEN"
        else:
            breadth = features[i, breadth_col]
            same = sum(1 for p in open_positions if p["side"] == trade_side)
            if (np.isfinite(breadth) and breadth > BREADTH_THRESHOLD
                    and same >= MAX_SAME_DIRECTION_WHEN_BROAD):
                reason = "CORRELATION_CAP"
        notional = 0.0
        capped_by_participation = False
        if reason is None:
            if policy == "RISK_PARITY_GATED":
                notional = min(0.005 * CAPITAL / stop_distance, 0.25 * CAPITAL)
            else:
                notional = notional_fraction * CAPITAL
            gross_open = sum(p["notional"] for p in open_positions)
            notional = min(notional, max(MAX_GROSS_FRACTION * CAPITAL - gross_open, 0.0))
            bar_qv = flat["quote_volume"][entry_bar, int(events["symbol"][i])]
            if np.isfinite(bar_qv) and bar_qv > 0:
                allowed = PARTICIPATION_CAP * bar_qv
                if allowed < notional:
                    capped_by_participation = True
                notional = min(notional, allowed)
            if notional < MIN_NOTIONAL:
                reason = "TOO_SMALL_AFTER_CAPS"
                notional = 0.0
        if reason is None:
            charge = float(cost[i])
            pnl = realised * notional - charge * notional
            day = min(int(outcomes["resolution_bar"][i]) // BARS_PER_DAY, flat["n_days"] - 1)
            daily[day] += pnl
            open_positions.append({"resolution_bar": int(outcomes["resolution_bar"][i]),
                                   "symbol": symbol, "side": trade_side, "notional": notional})
            taken.append({"i": int(i), "symbol": symbol, "day": day, "pnl": float(pnl),
                          "notional": float(notional), "gross": float(realised),
                          "cost": charge, "participation_capped": capped_by_participation,
                          "dislocation": float(abs(events["dislocation"][i])),
                          "hit_target": bool(outcomes["hit_target"][i]),
                          "hit_stop": bool(outcomes["hit_stop"][i])})
        else:
            declines[reason] = declines.get(reason, 0) + 1
    return {"daily": daily, "taken": taken, "declines": declines}


def main() -> None:
    if not CONTRACT.exists():
        raise SystemExit("the L044 contract must exist and be committed before measuring")
    if not PANEL.exists():
        raise SystemExit(f"{PANEL.name} not built yet; run claude_thin_stratum_acquire.py first")
    rng = np.random.default_rng(SEED + 3)

    flat = load_thin_panel()
    elig = thin_eligibility(flat)
    residual_sd = residual_sd_of_spread_fit()
    print(f"thin panel: {flat['n_days']} days x {len(flat['symbols'])} symbols")
    print(f"  eligible symbols/day: mean {elig['eligible_per_day'].mean():.2f}, "
          f"max {elig['eligible_per_day'].max()}, days with zero "
          f"{int((elig['eligible_per_day'] == 0).sum())}")
    print(f"  spread fit residual sd {residual_sd:.4f} -> conservative multiplier "
          f"x{np.exp(residual_sd):.2f}")

    # ---------------------------------------------------------------- A2: the Z gradient
    print("\n=== A2 replication: the Z gradient on symbols never seen before ===")
    gradient = {}
    for z in Z_THRESHOLDS:
        ev = detect_thin_events(flat, elig, FROZEN["k"], z)
        if ev["n"] == 0:
            continue
        crash = ev["dislocation"] < 0
        sub = {kk: (v[crash] if isinstance(v, np.ndarray) else v)
               for kk, v in ev.items() if kk != "n"}
        d = np.abs(sub["dislocation"])
        res = resolve(flat, sub, side=1, target_dist=FROZEN["target"] * d,
                      stop_dist=np.minimum(FROZEN["stop"] * d, MAX_STOP),
                      horizon=FROZEN["horizon"], entry_offset=PRIMARY_ENTRY_OFFSET)
        g = res["gross"][np.isfinite(res["gross"])]
        days = (sub["bar"] // BARS_PER_DAY)[np.isfinite(res["gross"])]
        per_day = np.array([g[days == u].mean() for u in np.unique(days)])
        gradient[f"Z{z:g}"] = {
            "events": int(crash.sum()), "resolved": int(g.size),
            "mean_gross_pct": float(g.mean() * 100.0),
            "median_gross_pct": float(np.median(g) * 100.0),
            "target_first": int(res["hit_target"][np.isfinite(res["gross"])].sum()),
            "distinct_days": int(per_day.size),
            "t_clustered_by_day": float(g.mean() / (np.std(per_day, ddof=1)
                                                   / np.sqrt(per_day.size))),
            "mean_dislocation_pct": float(np.mean(np.abs(sub["dislocation"])) * 100.0),
        }
        row = gradient[f"Z{z:g}"]
        print(f"  Z={z:g}  n={row['events']:6d}  mean {row['mean_gross_pct']:+7.3f}%  "
              f"median {row['median_gross_pct']:+7.3f}%  target-first {row['target_first']:5d}  "
              f"t(day) {row['t_clustered_by_day']:+6.2f}  |d| {row['mean_dislocation_pct']:5.2f}%")

    # -------------------------------------------------------- the frozen configuration
    events = detect_thin_events(flat, elig, FROZEN["k"], FROZEN["z"])
    crash = events["dislocation"] < 0
    events = {kk: (v[crash] if isinstance(v, np.ndarray) else v)
              for kk, v in events.items() if kk != "n"}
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
    print(f"\nliquidity-scaled cost: median {np.nanmedian(cost) * 1e4:.1f}bp, "
          f"p10 {np.nanquantile(cost, 0.10) * 1e4:.1f}bp, "
          f"p90 {np.nanquantile(cost, 0.90) * 1e4:.1f}bp "
          f"(floor {ROUND_TRIP_FLOOR * 1e4:.0f}bp)")

    # ------------------------------------------------------------------- A1: the power
    majors = json.loads((REPO / "artifacts" / "results"
                         / "m09_lineage_043_calibrated_target_probability.json"
                         ).read_text(encoding="utf-8"))["sample"]
    a1 = {
        "thin_events": int(events["bar"].size),
        "thin_target_first": int(label.sum()),
        "thin_gated_events": int(gate.sum()),
        "thin_gated_target_first": int(label[gate].sum()),
        "majors_target_first": majors["target_first_total"],
        "majors_gated_target_first": majors["gated_target_first"],
        "positives_ratio_vs_majors": float(label.sum() / max(majors["target_first_total"], 1)),
        "gated_positives_ratio_vs_majors": float(
            label[gate].sum() / max(majors["gated_target_first"], 1)),
        "passes_3x": bool(label.sum() >= 3 * majors["target_first_total"]),
    }
    print(f"\n=== A1 power ===")
    print(f"  thin: {a1['thin_events']} events, {a1['thin_target_first']} target-first "
          f"({a1['thin_gated_target_first']} gated)")
    print(f"  majors: {a1['majors_target_first']} target-first "
          f"({a1['majors_gated_target_first']} gated)")
    print(f"  ratio {a1['positives_ratio_vs_majors']:.2f}x total, "
          f"{a1['gated_positives_ratio_vs_majors']:.2f}x gated -- "
          f"A1 {'PASS' if a1['passes_3x'] else 'FAIL'} (needs 3x)")

    # ------------------------------------------------------------------ random-bar control
    day_index = np.repeat(np.arange(flat["n_days"]), BARS_PER_DAY)
    eligible_bar = elig["eligible"][day_index]
    valid = eligible_bar & np.isfinite(flat["open"]) & (flat["open"] > 0)
    valid[:VOL_WINDOW] = False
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
        "beats_p95": bool(gated_gross.mean() > np.nanquantile(means, 0.95)),
    }
    print(f"\n=== random-bar control ===")
    print(f"  observed gated {random_ctl['observed_gated_mean_pct']:+.3f}%  vs random mean "
          f"{random_ctl['random_mean_pct']:+.3f}%  p95 {random_ctl['random_p95_pct']:+.3f}%  "
          f"max {random_ctl['random_max_pct']:+.3f}%  beats p95: {random_ctl['beats_p95']}")

    # ----------------------------------------------------------------- A4: the economics
    print(f"\n=== A4 economics, liquidity-scaled cost ===")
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

    capped = [t for t in run["taken"] if t["participation_capped"]]
    declines = run["declines"]
    print(f"  participation capped {len(capped)}/{max(len(run['taken']), 1)} taken trades "
          f"({100.0 * len(capped) / max(len(run['taken']), 1):.1f}%); "
          f"declined too-small {declines.get('TOO_SMALL_AFTER_CAPS', 0)}")

    controls = {}
    for policy in ("UNGATED", "RISK_PARITY_GATED", "SIGN_FLIPPED"):
        ctl = gated_replay(flat, elig, events, features, outcomes, gate, cost,
                           notional_fraction=fraction, policy=policy)
        cm = metrics(ctl["daily"])
        controls[policy] = {**cm, "trades": len(ctl["taken"])}
        print(f"  control {policy:20s} ann {cm['annualised_return'] * 100:+7.2f}%  "
              f"Sharpe {cm['daily_sharpe']:+6.3f}  trades {len(ctl['taken']):5d}")

    flat_variants = {}
    for bps in (42, 80):
        cl = gated_replay(flat, elig, events, features, outcomes, gate,
                          np.full(events["bar"].size, bps / 1e4),
                          notional_fraction=fraction, policy="GATED")
        flat_variants[f"flat_{bps}bp"] = metrics(cl["daily"])
        print(f"  flat {bps}bp: ann {flat_variants[f'flat_{bps}bp']['annualised_return'] * 100:+.2f}%")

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

    panel_daily = np.zeros(flat["n_days"])
    closes = flat["close"].reshape(flat["n_days"], BARS_PER_DAY, len(flat["symbols"]))
    finite = np.isfinite(closes)
    last = np.full((flat["n_days"], len(flat["symbols"])), np.nan)
    idx_last = (BARS_PER_DAY - 1) - np.argmax(finite[:, ::-1, :], axis=1)
    for j in range(len(flat["symbols"])):
        rows_ok = np.flatnonzero(finite.any(axis=1)[:, j])
        last[rows_ok, j] = closes[rows_ok, idx_last[rows_ok, j], j]
    with np.errstate(invalid="ignore", divide="ignore"):
        rets = last[1:] / last[:-1] - 1.0
    rets = np.vstack([np.full((1, len(flat["symbols"])), np.nan), rets])
    with np.errstate(invalid="ignore"):
        panel_daily = np.nan_to_num(np.nanmean(np.where(elig["eligible"], rets, np.nan), axis=1))
    reg = market_regression(run["daily"], panel_daily, panel_daily)
    print(f"  alpha {reg['alpha_annualised'] * 100:+.2f}%/yr (t {reg['alpha_t_stat']:+.2f})")
    conc = concentration(run["taken"], flat)

    # ------------------------------------------------------------------- A3: F3 retest
    print(f"\n=== A3: F3 retest on the enlarged sample ===")
    columns = [FEATURES.index(name) for name in DECLARED_FEATURES]
    model = walk_forward_probability(features[:, columns], label, events["bar"],
                                    outcomes["resolution_bar"], flat["n_days"])
    p = model["p_hat"]
    full_cal = calibration_report(p, label)
    gated_cal = calibration_report(p[gate], label[gate])
    lift = decile_lift(p[gate], label[gate], rng)
    for name, rep in (("ALL scored", full_cal), ("GATED", gated_cal)):
        if rep.get("insufficient"):
            print(f"  {name}: insufficient (n={rep['n']})")
            continue
        print(f"  {name}: n={rep['n']} pos={rep['positives']} Brier {rep['brier']:.5f} vs base "
              f"{rep['brier_at_base_rate']:.5f} beats={rep['beats_base_rate']}  "
              f"ECE {rep['expected_calibration_error']:.4f} within={rep['ece_within_limit']}  "
              f"monotone={rep['reliability_monotone']}  AUC {rep['auc']:.4f}")
    p1 = bool(gated_cal.get("beats_base_rate")) and not gated_cal.get("insufficient")
    p2 = bool(gated_cal.get("ece_within_limit")) and bool(gated_cal.get("reliability_monotone"))
    p3 = (not lift.get("insufficient") and lift.get("difference", -1) > 0
          and lift.get("p_value", 1.0) < 0.05)
    f3 = p1 and p2 and p3
    print(f"  P1 {'PASS' if p1 else 'FAIL'}  P2 {'PASS' if p2 else 'FAIL'}  "
          f"P3 {'PASS' if p3 else 'FAIL'}  ->  F3 {'SATISFIED' if f3 else 'NOT met'}")

    a2 = {
        "gated_gross_positive": bool(gated_gross.mean() > 0),
        "z_gradient_monotone": all(
            gradient[f"Z{Z_THRESHOLDS[i]:g}"]["mean_gross_pct"]
            <= gradient[f"Z{Z_THRESHOLDS[i + 1]:g}"]["mean_gross_pct"] + 1e-9
            for i in range(len(Z_THRESHOLDS) - 1) if f"Z{Z_THRESHOLDS[i]:g}" in gradient
            and f"Z{Z_THRESHOLDS[i + 1]:g}" in gradient),
        "beats_random_p95": random_ctl["beats_p95"],
        "sign_flipped_loses": controls["SIGN_FLIPPED"]["annualised_return"] < 0,
    }
    a2["replicates"] = all(a2.values())
    a4 = {"both_halves_positive": (halves["first_2020_2022"]["total_pnl"] > 0
                                   and halves["second_2023_2024"]["total_pnl"] > 0),
          "annualised_positive": row["annualised_return"] > 0,
          "within_drawdown_budget": row["within_budget"]}
    a4["economically_live"] = all(a4.values())

    verdict = ("REPLICATES" if a2["replicates"] else "GENERALITY_REFUTED")
    print(f"\n=== VERDICT ===")
    for name, ok in a2.items():
        print(f"  A2 {name:28s} {'PASS' if ok else 'FAIL'}")
    print(f"  A1 power             {'PASS' if a1['passes_3x'] else 'FAIL'}")
    print(f"  A3 F3                {'PASS' if f3 else 'FAIL'}")
    print(f"  A4 economically live {'PASS' if a4['economically_live'] else 'FAIL'}")
    print(f"  -> {verdict}")
    if not a2["replicates"]:
        print("  CLOSURE as predeclared: the frozen-40 result is composition-specific and "
              "Lineage-042 is WEAKENED, not extended. Recorded as a decisive negative against "
              "my own prior work.")

    payload = {
        "lineage": "M09-LINEAGE-044-THIN-STRATUM-CASCADE",
        "contract": str(CONTRACT.relative_to(REPO)).replace("\\", "/"),
        "panel": str(PANEL.relative_to(REPO)).replace("\\", "/"),
        "frozen_rule": {**FROZEN, "max_stop": MAX_STOP, "gate_percentile": PRIMARY_GATE,
                        "entry_offset": PRIMARY_ENTRY_OFFSET},
        "universe": {"symbols": len(flat["symbols"]),
                     "eligible_per_day_mean": float(elig["eligible_per_day"].mean()),
                     "days_with_zero_eligible": int((elig["eligible_per_day"] == 0).sum())},
        "cost_model": {
            "intercept": SPREAD_INTERCEPT, "slope": SPREAD_SLOPE,
            "residual_sd": residual_sd, "conservative_multiplier": float(np.exp(residual_sd)),
            "fee_bps_per_side": FEE_BPS_PER_SIDE,
            "slippage_multiple_of_half_spread": SLIPPAGE_MULTIPLE_OF_HALF_SPREAD,
            "floor_round_trip_bps": ROUND_TRIP_FLOOR * 1e4,
            "median_charge_bps": float(np.nanmedian(cost) * 1e4),
            "p90_charge_bps": float(np.nanquantile(cost, 0.90) * 1e4),
            "note": "replaces the contract's original 0.176 move-size elasticity; see the "
                    "contract's corrections_after_declaration block",
        },
        "A1_power": a1, "A2_replication": a2, "A3_F3": {
            "P1": p1, "P2": p2, "P3": p3, "satisfied": f3,
            "calibration_all": full_cal, "calibration_gated": gated_cal, "decile_lift": lift,
            "refits": model["refits"]},
        "A4_economics": {**a4, "operating_point": row, "ladder": ladder,
                         "halves": halves, "years": years, "controls": controls,
                         "flat_cost_variants": flat_variants,
                         "market_regression": reg, "concentration": conc,
                         "participation_capped_share": float(
                             len(capped) / max(len(run["taken"]), 1)),
                         "declines": declines},
        "z_gradient": gradient,
        "random_bar_control": random_ctl,
        "verdict": verdict,
        "no_promotion_sought": "L042 remains blocked on multiple testing and the D-042 decay "
                               "regardless of anything measured here.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float),
                   encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
