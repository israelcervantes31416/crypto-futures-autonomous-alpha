"""Lineage-033: stop asking what BTC returns on average; ask whether it hits a target first.

Lineage-032 regressed the conditional MEAN and the diagnosis showed its out-of-sample IC
was 0.027 against an in-sample 0.436 -- it was fitting noise. A modest mean IC does not
exclude value concentrated in events, and the mean is not the economic object anyway. The
economic object is:

    expectancy = P(hit +u before -d) * u  -  P(hit -d before +u) * d  -  cost

which is a first-passage problem with a known asymmetric payoff, an explicit abstention
region, and duration as an output rather than an assumption.

Three things here have never existed in this project:

  BARRIER LABELS resolved on the INTRADAY path. Daily high/low cannot say which barrier
                 was touched first when both are breached in one day; 15-minute bars can.
                 Same-bar ambiguity resolves ADVERSELY, which is the conservative choice.
  STOPS/TARGETS  every prior engine held a fixed horizon. This one exits on the move.
  INTRINSIC      a feature set that is dimensionless BY CONSTRUCTION -- ratios, fractions,
  NORMALISATION  correlations, rates, vol-scaled returns -- so no 252-day standardising
                 window is needed and warmup falls to the longest lookback. The 315-day
                 warmup was a property of the implementation, not a boundary.

Stage 1 measures the labels unconditionally, before any model exists. If no barrier
configuration has a workable unconditional structure, a conditional model on top of it is
building on sand and that is worth knowing for the price of one measurement.

Reads only TRAIN. No sealed split, no credentials, no network.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import claude_l021_independent_replay as rep  # noqa: E402

INTRADAY = REPO / "data" / "derived" / "intraday" / "train_15m_panel.npz"
BTC_FEATURES = REPO / "data" / "derived" / "btc_sensors" / "btc_features.npz"
OUT = REPO / "artifacts" / "results" / "m03_lineage_033_barrier_events.json"

SYMBOL = "BTCUSDT"
BARS = 96
EXEC_FIRST_BAR = 2          # 00:30 UTC, the grid every lineage executes on
WALK_FORWARD_SPLIT = np.datetime64("2023-01-01")

# --- declared before any number was computed ---------------------------------------
# Barriers in units of the trailing daily volatility, so they adapt to regime by
# construction rather than being fixed percentages that mean different things in 2021
# and 2024. Four configurations: two symmetric, two tail-hunting.
BARRIER_GRID = [
    {"name": "SYM_1x1_H10", "up": 1.0, "down": 1.0, "horizon": 10},
    {"name": "SYM_2x2_H10", "up": 2.0, "down": 2.0, "horizon": 10},
    {"name": "TAIL_2x1_H10", "up": 2.0, "down": 1.0, "horizon": 10},
    {"name": "TAIL_3x1p5_H10", "up": 3.0, "down": 1.5, "horizon": 10},
]
VOL_FLOOR_DAILY = 0.005     # 0.5% daily, below which the vol estimate is not trusted
ROUND_TRIP_COST = 2.0 * (rep.BASELINE_COSTS["fee_bps"] + rep.BASELINE_COSTS["half_spread_bps"]
                         + rep.BASELINE_COSTS["slippage_bps"]) / 1e4


def daily_bars(panel: dict, symbol: str) -> dict:
    """BTC's 15-minute high/low/close plus the daily close, all on one grid."""
    symbols = [str(s) for s in panel["symbols"]]
    j = symbols.index(symbol)
    hi = panel["high"][:, j, :].astype(np.float64)
    lo = panel["low"][:, j, :].astype(np.float64)
    op = panel["open"][:, j, :].astype(np.float64)
    cl = panel["close"][:, j, :].astype(np.float64)
    ok = np.isfinite(cl)
    idx_last = np.where(ok.any(axis=1), (BARS - 1) - np.argmax(ok[:, ::-1], axis=1), 0)
    daily_close = np.where(ok.any(axis=1), np.take_along_axis(cl, idx_last[:, None], axis=1)[:, 0],
                           np.nan)
    return {"high": hi, "low": lo, "open": op, "close": cl, "daily_close": daily_close,
            "live": ok.sum(axis=1) >= BARS // 2}


def trailing_daily_vol(daily_close: np.ndarray, window: int = 21) -> np.ndarray:
    """Causal trailing daily volatility, used to scale the barriers."""
    n = daily_close.shape[0]
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = daily_close / np.roll(daily_close, 1) - 1.0
    ret[0] = np.nan
    out = np.full(n, np.nan)
    for t in range(window + 1, n):
        seg = ret[t - window:t]        # ends at t-1: causal for a decision on day t
        seg = seg[np.isfinite(seg)]
        if seg.size >= window // 2:
            out[t] = float(seg.std(ddof=1))
    return out


def label_barriers(bars: dict, vol: np.ndarray, up_mult: float, down_mult: float,
                   horizon: int) -> dict:
    """First-passage labels resolved bar by bar on the intraday path.

    Entry is the 00:30 open of day t. The path runs from that bar to the end of day
    t+horizon-1. Label is +1 if the upper barrier is touched first, -1 if the lower is,
    and 0 on timeout. When a single 15-minute bar spans both barriers the outcome is
    genuinely unknowable from OHLC, so it resolves ADVERSELY -- the conservative choice,
    declared rather than silently favourable.
    """
    n = bars["high"].shape[0]
    label = np.zeros(n, dtype=np.int8)
    label[:] = 0
    valid = np.zeros(n, dtype=bool)
    bars_to_hit = np.full(n, np.nan)
    realised = np.full(n, np.nan)
    ambiguous = 0

    for t in range(n - horizon):
        v = vol[t]
        entry = bars["open"][t, EXEC_FIRST_BAR]
        if not np.isfinite(v) or v < VOL_FLOOR_DAILY or not np.isfinite(entry) or entry <= 0:
            continue
        up = entry * (1.0 + up_mult * v)
        dn = entry * (1.0 - down_mult * v)
        valid[t] = True
        hit = 0
        elapsed = 0
        done = False
        for day in range(t, t + horizon):
            start_bar = EXEC_FIRST_BAR if day == t else 0
            hi_row, lo_row = bars["high"][day], bars["low"][day]
            for b in range(start_bar, BARS):
                h, l = hi_row[b], lo_row[b]
                if not np.isfinite(h) or not np.isfinite(l):
                    continue
                elapsed += 1
                touch_up, touch_dn = h >= up, l <= dn
                if touch_up and touch_dn:
                    ambiguous += 1
                    hit = -1          # adverse resolution, declared
                    done = True
                elif touch_up:
                    hit = 1
                    done = True
                elif touch_dn:
                    hit = -1
                    done = True
                if done:
                    break
            if done:
                break
        label[t] = hit
        bars_to_hit[t] = elapsed if hit != 0 else np.nan
        if hit == 1:
            realised[t] = up_mult * v
        elif hit == -1:
            realised[t] = -down_mult * v
        else:
            end = bars["daily_close"][t + horizon - 1]
            realised[t] = (end / entry - 1.0) if np.isfinite(end) else np.nan
    return {"label": label, "valid": valid, "bars_to_hit": bars_to_hit,
            "realised_return": realised, "ambiguous_bars": ambiguous,
            "up_mult": up_mult, "down_mult": down_mult, "horizon": horizon}


def unconditional_stats(lab: dict, vol: np.ndarray, dates: np.ndarray) -> dict:
    v = lab["valid"]
    lb, ret = lab["label"][v], lab["realised_return"][v]
    n = int(v.sum())
    if n < 100:
        return {"n": n}
    p_up = float((lb == 1).mean())
    p_dn = float((lb == -1).mean())
    p_to = float((lb == 0).mean())
    mean_ret = float(np.nanmean(ret))
    hold = float(np.nanmean(lab["bars_to_hit"][v]) / BARS) if np.isfinite(lab["bars_to_hit"][v]).any() else np.nan
    # Net expectancy per campaign and per day of capital committed, after one round trip.
    net = mean_ret - ROUND_TRIP_COST
    eff_hold = hold if np.isfinite(hold) else lab["horizon"]
    early = dates[v] < WALK_FORWARD_SPLIT
    out = {
        "n": n, "p_up_first": p_up, "p_down_first": p_dn, "p_timeout": p_to,
        "mean_realised_return": mean_ret,
        "mean_days_to_barrier": hold,
        "net_expectancy_per_campaign": net,
        "net_expectancy_per_day_bp": net / max(eff_hold, 1e-9) * 1e4,
        "implied_annualised_if_always_on": net / max(eff_hold, 1e-9) * 365.25,
        "ambiguous_bars_resolved_adversely": lab["ambiguous_bars"],
        "p_up_first_2020_22": float((lb[early] == 1).mean()) if early.sum() > 50 else None,
        "p_up_first_2023_24": float((lb[~early] == 1).mean()) if (~early).sum() > 50 else None,
        "breakeven_p_up_needed": None,
    }
    u, d = lab["up_mult"], lab["down_mult"]
    mean_vol = float(np.nanmean(vol[v]))
    # p*u*sigma - (1-p)*d*sigma = cost  =>  p = (cost/sigma + d) / (u + d)
    denom = (u + d) * mean_vol
    if denom > 0:
        out["breakeven_p_up_needed"] = float((ROUND_TRIP_COST + d * mean_vol) / denom)
        out["mean_trailing_daily_vol"] = mean_vol
        out["edge_over_breakeven"] = p_up / (p_up + p_dn) - out["breakeven_p_up_needed"] \
            if (p_up + p_dn) > 0 else None
    return out


def main() -> None:
    z = np.load(INTRADAY, allow_pickle=True)
    panel = {k: z[k] for k in z.files}
    bars = daily_bars(panel, SYMBOL)
    vol = trailing_daily_vol(bars["daily_close"])
    dates = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    print(f"BTC intraday path: {bars['high'].shape}, trailing vol defined on "
          f"{int(np.isfinite(vol).sum())} days, mean {np.nanmean(vol)*100:.2f}%/day")
    print(f"round-trip cost {ROUND_TRIP_COST*1e4:.1f} bp\n")

    results = {}
    for cfg in BARRIER_GRID:
        lab = label_barriers(bars, vol, cfg["up"], cfg["down"], cfg["horizon"])
        stats = unconditional_stats(lab, vol, dates)
        results[cfg["name"]] = {"config": cfg, "unconditional": stats}
        be = stats.get("breakeven_p_up_needed")
        actual = (stats["p_up_first"] / (stats["p_up_first"] + stats["p_down_first"])
                  if stats["p_up_first"] + stats["p_down_first"] > 0 else float("nan"))
        print(f"{cfg['name']:16s} n={stats['n']:4d}  P(up first)={stats['p_up_first']:.3f}  "
              f"P(down)={stats['p_down_first']:.3f}  P(timeout)={stats['p_timeout']:.3f}")
        print(f"{'':16s} mean days to barrier {stats['mean_days_to_barrier']:.2f}  "
              f"mean realised {stats['mean_realised_return']*100:+.3f}%  "
              f"net/campaign {stats['net_expectancy_per_campaign']*100:+.3f}%")
        print(f"{'':16s} net {stats['net_expectancy_per_day_bp']:+.2f} bp/day  "
              f"implied ann if always on {stats['implied_annualised_if_always_on']*100:+.2f}%  "
              f"conditional P(up|hit)={actual:.3f} vs breakeven {be:.3f}  "
              f"edge {(actual-be)*100:+.2f} pp")
        print(f"{'':16s} P(up first) early {stats['p_up_first_2020_22']:.3f} -> "
              f"late {stats['p_up_first_2023_24']:.3f}   "
              f"ambiguous bars {stats['ambiguous_bars_resolved_adversely']}\n")

    payload = {
        "lineage": "M03-LINEAGE-033-BARRIER-EVENTS",
        "stage": "1_unconditional_label_measurement",
        "purpose": "measure the first-passage label structure BEFORE fitting anything, so a "
                   "conditional model is not built on sand",
        "execution_universe": [SYMBOL],
        "barrier_definition": "barriers in units of trailing 21-day daily volatility, causal, so "
                              "they adapt to regime instead of being fixed percentages",
        "path_resolution": "bar-by-bar on 15-minute highs and lows from the 00:30 entry; same-bar "
                           "ambiguity resolves ADVERSELY, declared",
        "round_trip_cost_bps": ROUND_TRIP_COST * 1e4,
        "configurations": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
