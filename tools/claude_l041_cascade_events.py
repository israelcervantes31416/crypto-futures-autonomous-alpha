"""Lineage-041 stage 1: does a forced-liquidation cascade leave an exploitable overshoot?

Every lineage from 001 to 040 decided once per calendar day on the 00:30 UTC grid and
asked a cross-sectional question. This one decides on an EVENT, at 15-minute resolution,
per symbol, and asks a first-passage question. That is the MISSION-09 paradigm change
expressed as code rather than as prose.

The mechanism, stated so it can be killed: perpetual futures are liquidated by an exchange
risk engine that submits price-insensitive market orders. When a crowded leveraged side is
forced out, the marginal counterparty is not expressing a view, so price should overshoot
past the information content of the initiating move and partially retrace once liquidatable
inventory near the touch is exhausted. The competing explanation is INFORMATION: the move is
news, the quote reprices efficiently, and drift afterwards is zero or continues. Crypto
contains both kinds of jump. This stage measures the label structure of both trade directions
unconditionally, before any model exists, because a conditional model on top of an absent
structure is building on sand.

Two implementation choices are load-bearing and both are declared in the contract:

  PRE-EVENT VOL   sigma is estimated over the 672 bars ending STRICTLY BEFORE the event
                  window. Including the event would let the dislocation normalise itself
                  away and would understate every event by construction.
  BARRIERS IN d   target and stop are fractions of the dislocation itself, not of trailing
                  volatility. The economic claim is that a FRACTION of the overshoot
                  retraces; a barrier in vol units would confound event size with barrier
                  size across the Z grid.

Same-bar barrier ambiguity resolves ADVERSELY. Entry is the open of the bar AFTER the
decision bar -- one bar of latency, the project's convention, never same-bar.

Reads only TRAIN. No sealed split, no credentials, no network, no mainnet.

Contract: artifacts/freezes/m09_lineage_041_cascade_reversion_development_contract.json
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
INTRADAY = REPO / "data" / "derived" / "intraday" / "train_15m_panel.npz"
CONTRACT = REPO / "artifacts" / "freezes" / "m09_lineage_041_cascade_reversion_development_contract.json"
OUT = REPO / "artifacts" / "results" / "m09_lineage_041_cascade_events.json"

BARS_PER_DAY = 96
VOL_WINDOW = 672            # 7 days of 15-minute bars
VOL_MIN_COUNT = 336         # half the window must be present
VOL_FLOOR_BAR = 0.0002      # 2 bp per 15-minute bar, below which sigma is not trusted
MIN_LISTED_DAYS = 90
MIN_BARS_PER_DAY = 48
MIN_MEDIAN_DAILY_QUOTE = 5_000_000.0
LIQUIDITY_WINDOW_DAYS = 30

K_BARS = (1, 4)
Z_THRESHOLDS = (4.0, 6.0, 8.0)
BARRIER_PAIRS = ((0.5, 0.5), (1.0, 1.0), (0.5, 1.0), (1.0, 0.5))
HORIZONS = (8, 24, 96)
MAX_HORIZON = max(HORIZONS)

WALK_FORWARD_SPLIT = np.datetime64("2023-01-01")

# Baseline round trip, for the first-look net column only. The decision scenario is
# EVENT_CONDITIONAL and lives in the stage-2 engine; see the contract.
BASELINE_ROUND_TRIP = 2.0 * (5.5 + 1.0 + 1.5) / 1e4


def load_flat_panel() -> dict:
    """Reshape (day, symbol, bar) into a single contiguous (bar, symbol) 15-minute grid.

    day_ms is verified contiguous at exactly one day, so bar b of day d sits at
    day_ms[d] + b * 15 minutes and the flattened grid is regular with no implicit gaps.
    """
    with np.load(INTRADAY, allow_pickle=True) as source:
        panel = {key: source[key] for key in source.files}
    day_ms = panel["day_ms"].astype(np.int64)
    if not np.all(np.diff(day_ms) == 86_400_000):
        raise ValueError("day_ms is not contiguous daily; the flat grid assumption fails")
    symbols = [str(s) for s in panel["symbols"]]
    n_days = day_ms.size
    flat: dict[str, np.ndarray] = {}
    for key in ("open", "high", "low", "close", "quote_volume", "trades", "taker_buy_quote"):
        cube = panel[key].astype(np.float64)                      # (day, symbol, bar)
        flat[key] = np.transpose(cube, (0, 2, 1)).reshape(n_days * BARS_PER_DAY, len(symbols))
    bar_ms = (day_ms[:, None] + np.arange(BARS_PER_DAY, dtype=np.int64)[None, :] * 900_000).reshape(-1)
    return {
        "symbols": symbols,
        "day_ms": day_ms,
        "bar_ms": bar_ms,
        "n_days": n_days,
        **flat,
    }


def _rolling_std_excluding(returns: np.ndarray, window: int, lag: int,
                           min_count: int) -> np.ndarray:
    """Standard deviation over the `window` bars ending at index t - lag - 1.

    NaNs are excluded from both the count and the sums rather than imputed, so a symbol
    with an outage gets a sigma over the bars it actually printed or no sigma at all.
    """
    valid = np.isfinite(returns)
    filled = np.where(valid, returns, 0.0)
    zeros = np.zeros((1, returns.shape[1]))
    s1 = np.concatenate([zeros, np.cumsum(filled, axis=0)])
    s2 = np.concatenate([zeros, np.cumsum(filled * filled, axis=0)])
    cnt = np.concatenate([zeros, np.cumsum(valid, axis=0)])
    n = returns.shape[0]
    out = np.full(returns.shape, np.nan)
    hi = np.arange(n) - lag                      # exclusive upper bound of the window
    lo = hi - window
    usable = np.flatnonzero(lo >= 0)
    if usable.size == 0:
        return out
    h, l = hi[usable], lo[usable]
    count = cnt[h] - cnt[l]
    sum1 = s1[h] - s1[l]
    sum2 = s2[h] - s2[l]
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = sum1 / count
        var = sum2 / count - mean * mean
    ok = count >= min_count
    var = np.where(ok & (var > 0), var, np.nan)
    out[usable] = np.sqrt(var)
    return out


def daily_eligibility(flat: dict) -> dict:
    """Point-in-time eligibility per (day, symbol), exactly as the contract declares it.

    Nothing here may look forward. Listing age counts days strictly before the decision
    day; the liquidity median ends on the prior day; the outage test looks at today and
    yesterday, both of which are knowable intraday only for yesterday -- so today's bar
    count is taken over the bars already printed, which is why the test is applied to the
    PRIOR day and the current day is required only to have printed the decision bar itself.
    """
    n_days, n_sym = flat["n_days"], len(flat["symbols"])
    close_cube = flat["close"].reshape(n_days, BARS_PER_DAY, n_sym)
    qv_cube = flat["quote_volume"].reshape(n_days, BARS_PER_DAY, n_sym)
    bars_printed = np.isfinite(close_cube).sum(axis=1)                    # (day, symbol)
    daily_quote = np.nansum(np.where(np.isfinite(qv_cube), qv_cube, 0.0), axis=1)

    printed_day = bars_printed > 0
    listed_days_before = np.cumsum(printed_day, axis=0) - printed_day     # strictly before
    age_ok = listed_days_before >= MIN_LISTED_DAYS

    prior_bars = np.vstack([np.zeros((1, n_sym)), bars_printed[:-1]])
    outage_ok = prior_bars >= MIN_BARS_PER_DAY

    liq_ok = np.zeros((n_days, n_sym), dtype=bool)
    for day in range(LIQUIDITY_WINDOW_DAYS, n_days):
        window = daily_quote[day - LIQUIDITY_WINDOW_DAYS:day]            # ends yesterday
        liq_ok[day] = np.median(window, axis=0) >= MIN_MEDIAN_DAILY_QUOTE

    eligible = age_ok & outage_ok & liq_ok
    return {
        "eligible": eligible,
        "eligible_per_day": eligible.sum(axis=1),
        "bars_printed": bars_printed,
        "daily_quote": daily_quote,
    }


def detect_events(flat: dict, elig: dict, k: int, z: float) -> dict:
    """Vol-normalised dislocations over k bars, gated by point-in-time eligibility.

    The returned event set is deliberately independent of the barrier geometry and of the
    horizon: events are spaced by MAX_HORIZON bars per symbol so that the SAME events feed
    every cell of the grid and cells stay comparable.
    """
    close = flat["close"]
    n_bars, n_sym = close.shape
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
    entry_open[:-1] = flat["open"][1:]
    fires = (
        eligible_bar
        & np.isfinite(jump_z)
        & (np.abs(jump_z) >= z)
        & np.isfinite(entry_open)
        & (entry_open > 0)
    )
    fires[n_bars - MAX_HORIZON - 2:] = False        # the path must fit inside the sample

    rows: list[tuple[int, int]] = []
    for column in range(n_sym):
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
    return {
        "n": bar_idx.size,
        "bar": bar_idx,
        "symbol": sym_idx,
        "jump_z": jump_z[bar_idx, sym_idx],
        "dislocation": dislocation[bar_idx, sym_idx],
        "sigma": sigma[bar_idx, sym_idx],
        "entry_price": entry_open[bar_idx, sym_idx],
        "k": k,
        "z": z,
    }


def event_paths(flat: dict, events: dict) -> dict:
    """The forward 15-minute path of every event, as (n_events, MAX_HORIZON) matrices."""
    entry_bar = events["bar"] + 1
    idx = entry_bar[:, None] + np.arange(MAX_HORIZON, dtype=np.int64)[None, :]
    sym = events["symbol"][:, None]
    return {
        "high": flat["high"][idx, sym],
        "low": flat["low"][idx, sym],
        "close": flat["close"][idx, sym],
        "entry_bar": entry_bar,
    }


def first_passage(paths: dict, entry: np.ndarray, up: np.ndarray, dn: np.ndarray,
                  horizon: int) -> dict:
    """Which of two levels is touched first, resolved bar by bar, ambiguity adverse.

    NaN bars never trigger a comparison, which reproduces the bar-by-bar loop's behaviour
    of skipping bars a symbol did not print.
    """
    high = paths["high"][:, :horizon]
    low = paths["low"][:, :horizon]
    n, h = high.shape
    touch_up = high >= up[:, None]
    touch_dn = low <= dn[:, None]
    big = h + 1
    first_up = np.where(touch_up.any(axis=1), touch_up.argmax(axis=1), big)
    first_dn = np.where(touch_dn.any(axis=1), touch_dn.argmax(axis=1), big)
    hit_up = first_up < first_dn
    hit_dn = first_dn < first_up
    ambiguous = (first_up == first_dn) & (first_up < big)
    resolved = np.minimum(first_up, first_dn)
    timeout = resolved >= big

    label = np.zeros(n, dtype=np.int8)
    label[hit_up] = 1
    label[hit_dn] = -1
    label[ambiguous] = -1                       # adverse, declared
    bars_to_resolution = np.where(timeout, np.nan, resolved + 1.0)

    last = np.full(n, np.nan)
    closes = paths["close"][:, :horizon]
    finite = np.isfinite(closes)
    has_any = finite.any(axis=1)
    last_col = (horizon - 1) - np.argmax(finite[:, ::-1], axis=1)
    last[has_any] = closes[np.arange(n)[has_any], last_col[has_any]]
    with np.errstate(invalid="ignore", divide="ignore"):
        timeout_return = last / entry - 1.0
    return {
        "label": label,
        "bars_to_resolution": bars_to_resolution,
        "timeout_return": timeout_return,
        "ambiguous": int(ambiguous.sum()),
        "n_timeout": int(timeout.sum()),
    }


def excursions(paths: dict, entry: np.ndarray, horizon: int) -> dict:
    """Maximum up and down excursion over the horizon, in return units.

    Recorded direction-free: a long's MFE is max_up and its MAE is max_dn; a short's are
    the mirror. One pair of numbers therefore serves both trade directions.
    """
    high = paths["high"][:, :horizon]
    low = paths["low"][:, :horizon]
    with np.errstate(invalid="ignore", divide="ignore"):
        max_up = np.nanmax(high, axis=1) / entry - 1.0
        max_dn = np.nanmin(low, axis=1) / entry - 1.0
    return {"max_up": max_up, "max_dn": max_dn}


def measure_cell(paths: dict, events: dict, target: float, stop: float, horizon: int,
                 trade_side: int) -> dict:
    """Unconditional economics of one grid cell for one trade direction.

    trade_side is +1 for a LONG and -1 for a SHORT. Barriers are fractions of the
    dislocation magnitude, so a 0.5 target on a 2 percent dislocation is 100 bp.
    """
    entry = events["entry_price"]
    d = np.abs(events["dislocation"])
    if trade_side > 0:
        up, dn = entry * (1.0 + target * d), entry * (1.0 - stop * d)
    else:
        up, dn = entry * (1.0 + stop * d), entry * (1.0 - target * d)
    fp = first_passage(paths, entry, up, dn, horizon)
    label = fp["label"]
    hit_target = label == (1 if trade_side > 0 else -1)
    hit_stop = label == (-1 if trade_side > 0 else 1)
    timeout = label == 0

    gross = np.where(hit_target, target * d, np.where(hit_stop, -stop * d, 0.0))
    gross = np.where(timeout, trade_side * fp["timeout_return"], gross)
    finite = np.isfinite(gross)
    if finite.sum() < 30:
        return {"n_resolved": int(finite.sum())}
    gross = gross[finite]
    bars = fp["bars_to_resolution"][finite]
    held = np.where(np.isfinite(bars), bars, horizon)
    days_held = held / BARS_PER_DAY
    exc = excursions(paths, entry, horizon)
    mfe = (exc["max_up"] if trade_side > 0 else -exc["max_dn"])[finite]
    mae = (exc["max_dn"] if trade_side > 0 else -exc["max_up"])[finite]

    net = gross - BASELINE_ROUND_TRIP
    mean_days = float(np.mean(days_held))
    breakeven = float(np.mean(gross))
    return {
        "n_resolved": int(finite.sum()),
        "p_target_first": float(hit_target[finite].mean()),
        "p_stop_first": float(hit_stop[finite].mean()),
        "p_timeout": float(timeout[finite].mean()),
        "mean_dislocation_pct": float(np.mean(d[finite]) * 100.0),
        "gross_expectancy_pct": breakeven * 100.0,
        "net_expectancy_at_baseline_pct": float(np.mean(net)) * 100.0,
        "breakeven_round_trip_bps": breakeven * 1e4,
        "gross_expectancy_per_day_bps": breakeven / max(mean_days, 1e-9) * 1e4,
        "mean_days_held": mean_days,
        "mean_mfe_pct": float(np.nanmean(mfe)) * 100.0,
        "mean_mae_pct": float(np.nanmean(mae)) * 100.0,
        "mfe_capture_fraction": float(breakeven / np.nanmean(mfe)) if np.nanmean(mfe) > 0 else None,
        "worst_pct": float(np.min(gross)) * 100.0,
        "best_pct": float(np.max(gross)) * 100.0,
        "payoff_ratio": (
            float(np.mean(gross[gross > 0]) / -np.mean(gross[gross < 0]))
            if (gross > 0).any() and (gross < 0).any() else None
        ),
        "ambiguous_resolved_adversely": fp["ambiguous"],
    }


def split_halves(flat: dict, events: dict) -> np.ndarray:
    """Boolean mask: is the event in the first walk-forward half (before 2023-01-01)?"""
    stamps = flat["bar_ms"][events["bar"]].astype("datetime64[ms]").astype("datetime64[D]")
    return stamps < WALK_FORWARD_SPLIT


def main() -> None:
    if not CONTRACT.exists():
        raise SystemExit("the contract must exist and be committed before measuring anything")
    flat = load_flat_panel()
    elig = daily_eligibility(flat)
    per_day = elig["eligible_per_day"]
    print(f"panel: {flat['n_days']} days x {len(flat['symbols'])} symbols x {BARS_PER_DAY} bars")
    print(f"eligible symbols/day: mean {per_day.mean():.2f}  min {per_day.min()}  "
          f"max {per_day.max()}  days below 10: {int((per_day < 10).sum())}")

    surface: dict[str, dict] = {}
    event_counts: dict[str, dict] = {}
    for k in K_BARS:
        for z in Z_THRESHOLDS:
            events = detect_events(flat, elig, k, z)
            if events["n"] == 0:
                continue
            polarity_mask = {
                "CRASH": events["dislocation"] < 0,
                "SQUEEZE": events["dislocation"] > 0,
            }
            for polarity, mask in polarity_mask.items():
                sub = {
                    key: (value[mask] if isinstance(value, np.ndarray) else value)
                    for key, value in events.items() if key != "n"
                }
                sub["n"] = int(mask.sum())
                if sub["n"] < 30:
                    continue
                paths = event_paths(flat, sub)
                early = split_halves(flat, sub)
                tag = f"K{k}_Z{z:g}_{polarity}"
                event_counts[tag] = {
                    "events": sub["n"],
                    "first_half": int(early.sum()),
                    "second_half": int((~early).sum()),
                    "mean_abs_jump_z": float(np.mean(np.abs(sub["jump_z"]))),
                    "mean_dislocation_pct": float(np.mean(np.abs(sub["dislocation"])) * 100.0),
                }
                # REVERSION trades against the dislocation, CONTINUATION with it.
                side_for = {"REVERSION": (1 if polarity == "CRASH" else -1),
                            "CONTINUATION": (-1 if polarity == "CRASH" else 1)}
                for direction, side in side_for.items():
                    for target, stop in BARRIER_PAIRS:
                        for horizon in HORIZONS:
                            cell = measure_cell(paths, sub, target, stop, horizon, side)
                            if cell.get("n_resolved", 0) < 30:
                                continue
                            half = {}
                            for name, m in (("first_half", early), ("second_half", ~early)):
                                if m.sum() < 30:
                                    continue
                                sub_m = {key: (v[m] if isinstance(v, np.ndarray) else v)
                                         for key, v in sub.items()}
                                paths_m = {key: (v[m] if isinstance(v, np.ndarray) else v)
                                           for key, v in paths.items()}
                                half[name] = measure_cell(paths_m, sub_m, target, stop,
                                                          horizon, side)
                            key = f"{tag}_{direction}_T{target:g}_S{stop:g}_H{horizon}"
                            surface[key] = {
                                "k": k, "z": z, "polarity": polarity,
                                "trade_direction": direction, "trade_side": side,
                                "target": target, "stop": stop, "horizon_bars": horizon,
                                "all": cell, "halves": half,
                            }

    print(f"\nevent counts by (K, Z, polarity):")
    for tag, info in event_counts.items():
        print(f"  {tag:20s} n={info['events']:5d}  first/second {info['first_half']:5d}/"
              f"{info['second_half']:5d}  mean|z| {info['mean_abs_jump_z']:5.2f}  "
              f"mean |d| {info['mean_dislocation_pct']:5.2f}%")

    print(f"\n=== unconditional surface, sorted by gross expectancy per committed day ===")
    ranked = sorted(
        (row for row in surface.values() if row["all"].get("gross_expectancy_per_day_bps")
         is not None),
        key=lambda row: row["all"]["gross_expectancy_per_day_bps"], reverse=True)
    for row in ranked[:20]:
        a = row["all"]
        print(f"  K{row['k']} Z{row['z']:g} {row['polarity']:7s} {row['trade_direction']:12s} "
              f"T{row['target']:g}/S{row['stop']:g} H{row['horizon_bars']:3d}  "
              f"n={a['n_resolved']:5d}  P(tgt)={a['p_target_first']:.3f}  "
              f"gross {a['gross_expectancy_pct']:+.3f}%  net@16bp {a['net_expectancy_at_baseline_pct']:+.3f}%  "
              f"breakeven {a['breakeven_round_trip_bps']:+6.1f}bp  "
              f"{a['gross_expectancy_per_day_bps']:+8.1f}bp/day  held {a['mean_days_held']:.2f}d")

    positive = [row for row in surface.values() if row["all"]["gross_expectancy_pct"] > 0]
    rev = [row for row in surface.values() if row["trade_direction"] == "REVERSION"]
    rev_pos = [row for row in rev if row["all"]["gross_expectancy_pct"] > 0]
    print(f"\ncells: {len(surface)} total, {len(positive)} with positive gross expectancy")
    print(f"reversion cells: {len(rev)}, of which {len(rev_pos)} positive gross "
          f"({100.0 * len(rev_pos) / max(len(rev), 1):.1f}%)")

    payload = {
        "lineage": "M09-LINEAGE-041-CASCADE-REVERSION",
        "stage": "1_unconditional_label_measurement",
        "contract": str(CONTRACT.relative_to(REPO)).replace("\\", "/"),
        "substrate": {
            "panel": str(INTRADAY.relative_to(REPO)).replace("\\", "/"),
            "days": int(flat["n_days"]), "symbols": flat["symbols"],
            "bars_per_day": BARS_PER_DAY,
            "window": "2020-01-01..2025-01-01 TRAIN only",
            "sealed_windows_touched": "none",
        },
        "universe_health": {
            "eligible_symbols_per_day_mean": float(per_day.mean()),
            "eligible_symbols_per_day_min": int(per_day.min()),
            "eligible_symbols_per_day_max": int(per_day.max()),
            "days_below_10_eligible": int((per_day < 10).sum()),
            "eligible_per_year": {
                str(2020 + i): float(per_day[i * 365:(i + 1) * 365].mean())
                for i in range(5)
            },
        },
        "event_counts": event_counts,
        "baseline_round_trip_bps": BASELINE_ROUND_TRIP * 1e4,
        "cells_total": len(surface),
        "cells_positive_gross": len(positive),
        "reversion_cells_positive_fraction": len(rev_pos) / max(len(rev), 1),
        "surface": surface,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
