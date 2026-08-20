"""Lineage-041: stop assuming the half-spread, measure how it behaves when price moves.

Every cost model in this project charges a FLAT half-spread. For a daily cross-sectional book
rebalancing at 00:30 that is a defensible simplification. For a strategy whose entire premise
is transacting during a dislocation it is the single most likely way to manufacture a false
positive, because the spread is widest at exactly the moment the strategy trades.

So the charge is measured instead. Binance archives bookTicker -- every best bid/ask update --
and this project already holds 2023-06 for six symbols, checksum verified. The measurement:

  1. bucket every quote update into 15-minute bars, the same grid the events live on;
  2. per bar, the QUOTE-TIME-WEIGHTED relative half-spread, so a wide quote that stood for
     four seconds counts four times a wide quote that stood for one. A simple mean over
     updates would understate the spread, because updates arrive fastest when the book is
     tight;
  3. per bar, the size of the price move in units of that symbol's own typical bar move;
  4. regress log half-spread on log relative move, per symbol and pooled, giving an
     ELASTICITY;
  5. evaluate the fit at the dislocation sizes the events actually have.

The honest limitation, declared in the contract before any of this ran: 2023-06-01 to 06-03
is three quiet days. The largest move in the sample is nowhere near a six-sigma cascade, so
the number applied to events is an EXTRAPOLATION of an elasticity, not an observation of a
cascade spread. It is reported with the observed range beside it so a reader can see exactly
how far out of sample it is being used, and the strategy is additionally evaluated against a
brute cost ladder that needs no model at all.

bookDepth is read too, for a different question: is the position size even feasible? That one
does not need extrapolation, because depth within one percent of mid is measured directly.

Public archived data, read-only, already on disk. No network, no credentials, no mainnet.
"""

from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from alpha_engine.shared_data import binance_um_path  # noqa: E402

OUT = REPO / "artifacts" / "results" / "m09_lineage_041_event_conditional_spread.json"


def book_ticker_root() -> Path:
    return binance_um_path("bookTicker", "daily", "vendor_zip")


def book_depth_root() -> Path:
    return binance_um_path("bookDepth", "daily", "vendor_zip")

BUCKET_MS = 900_000        # 15 minutes


def bar_quotes(path: Path) -> pd.DataFrame:
    """Quote-time-weighted relative half-spread and price move per 15-minute bar."""
    with zipfile.ZipFile(path) as archive:
        name = archive.namelist()[0]
        with archive.open(name) as handle:
            frame = pd.read_csv(
                io.TextIOWrapper(handle, encoding="utf-8"),
                usecols=["best_bid_price", "best_ask_price", "transaction_time"],
                dtype={"best_bid_price": "float64", "best_ask_price": "float64",
                       "transaction_time": "int64"},
            )
    frame = frame[(frame["best_bid_price"] > 0) & (frame["best_ask_price"] > 0)]
    frame = frame[frame["best_ask_price"] >= frame["best_bid_price"]]
    frame = frame.sort_values("transaction_time", kind="stable")
    mid = 0.5 * (frame["best_bid_price"].to_numpy() + frame["best_ask_price"].to_numpy())
    half = 0.5 * (frame["best_ask_price"].to_numpy() - frame["best_bid_price"].to_numpy()) / mid
    stamp = frame["transaction_time"].to_numpy()
    # Dwell time of each quote: until the next update. The last quote of the file is dropped
    # rather than given an invented lifetime.
    dwell = np.diff(stamp).astype(np.float64)
    half, mid, stamp = half[:-1], mid[:-1], stamp[:-1]
    dwell = np.clip(dwell, 0.0, 60_000.0)      # a gap over a minute is a feed gap, not a quote
    bucket = stamp // BUCKET_MS
    order = np.argsort(bucket, kind="stable")
    bucket, half, mid, dwell = bucket[order], half[order], mid[order], dwell[order]
    edges = np.flatnonzero(np.diff(bucket)) + 1
    groups = np.split(np.arange(bucket.size), edges)
    rows = []
    for g in groups:
        w = dwell[g]
        total = w.sum()
        if total <= 0 or g.size < 20:
            continue
        rows.append({
            "bucket": int(bucket[g[0]]),
            "half_spread_weighted": float((half[g] * w).sum() / total),
            "half_spread_simple": float(half[g].mean()),
            "half_spread_p95": float(np.quantile(half[g], 0.95)),
            "mid_open": float(mid[g[0]]),
            "mid_close": float(mid[g[-1]]),
            "mid_high": float(mid[g].max()),
            "mid_low": float(mid[g].min()),
            "updates": int(g.size),
        })
    out = pd.DataFrame(rows)
    out["ret"] = out["mid_close"] / out["mid_open"] - 1.0
    out["range"] = (out["mid_high"] - out["mid_low"]) / out["mid_open"]
    return out


def fit_elasticity(move: np.ndarray, half: np.ndarray) -> dict:
    """log(half_spread) = a + b * log(relative move). Ordinary least squares, two columns."""
    ok = np.isfinite(move) & np.isfinite(half) & (move > 0) & (half > 0)
    if ok.sum() < 30:
        return {"n": int(ok.sum())}
    x = np.log(move[ok])
    y = np.log(half[ok])
    design = np.column_stack([np.ones(x.size), x])
    beta, *_ = np.linalg.lstsq(design, y, rcond=None)
    resid = y - design @ beta
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1.0 - float((resid ** 2).sum()) / ss_tot if ss_tot > 0 else float("nan")
    se = float(np.sqrt((resid ** 2).sum() / max(x.size - 2, 1)
                       / max(((x - x.mean()) ** 2).sum(), 1e-12)))
    return {"n": int(ok.sum()), "intercept": float(beta[0]), "elasticity": float(beta[1]),
            "elasticity_se": se, "elasticity_t": float(beta[1] / se) if se > 0 else None,
            "r2": r2, "observed_move_max": float(move[ok].max()),
            "observed_move_p99": float(np.quantile(move[ok], 0.99))}


def depth_summary(symbol: str) -> dict:
    """Notional resting within one and two percent of mid, from archived depth snapshots."""
    paths = sorted((book_depth_root() / symbol).glob("*.zip"))
    if not paths:
        return {}
    values: dict[int, list[float]] = {1: [], 2: []}
    for path in paths:
        with zipfile.ZipFile(path) as archive:
            with archive.open(archive.namelist()[0]) as handle:
                frame = pd.read_csv(io.TextIOWrapper(handle, encoding="utf-8"),
                                    usecols=["percentage", "notional"])
        for level in (1, 2):
            for signed in (-level, level):
                sub = frame[frame["percentage"] == signed]["notional"]
                if len(sub):
                    values[level].append(float(sub.median()))
    return {
        f"median_notional_within_{level}pct_usdt": float(np.median(values[level]))
        for level in (1, 2) if values[level]
    }


def main() -> None:
    symbols = sorted(p.name for p in book_ticker_root().iterdir() if p.is_dir())
    per_symbol: dict[str, dict] = {}
    pooled_move: list[np.ndarray] = []
    pooled_half: list[np.ndarray] = []
    print("=== quoted half-spread against price move, real books, 2023-06 ===")
    for symbol in symbols:
        frames = [bar_quotes(path) for path in
                  sorted((book_ticker_root() / symbol).glob("*.zip"))]
        frame = pd.concat(frames, ignore_index=True)
        typical = float(np.median(np.abs(frame["ret"].to_numpy())))
        if typical <= 0:
            continue
        move = np.abs(frame["ret"].to_numpy()) / typical
        half = frame["half_spread_weighted"].to_numpy()
        fit = fit_elasticity(move, half)
        quiet = half[move <= 1.0]
        busy = half[move >= np.quantile(move, 0.99)]
        per_symbol[symbol] = {
            "bars": int(len(frame)),
            "typical_abs_bar_return_pct": typical * 100.0,
            "median_half_spread_bps": float(np.median(half) * 1e4),
            "median_half_spread_simple_mean_bps": float(
                np.median(frame["half_spread_simple"].to_numpy()) * 1e4),
            "half_spread_bps_at_or_below_typical_move": float(np.median(quiet) * 1e4)
            if quiet.size else None,
            "half_spread_bps_in_top_1pct_moves": float(np.median(busy) * 1e4)
            if busy.size else None,
            "widening_ratio_top1pct_over_typical": (
                float(np.median(busy) / np.median(quiet))
                if busy.size and quiet.size and np.median(quiet) > 0 else None),
            "elasticity_fit": fit,
            "depth": depth_summary(symbol),
        }
        pooled_move.append(move)
        pooled_half.append(half)
        s = per_symbol[symbol]
        print(f"  {symbol:10s} bars={s['bars']:4d}  median half-spread "
              f"{s['median_half_spread_bps']:6.2f}bp  quiet "
              f"{s['half_spread_bps_at_or_below_typical_move']:6.2f}bp  top1% moves "
              f"{s['half_spread_bps_in_top_1pct_moves']:6.2f}bp  "
              f"widening x{s['widening_ratio_top1pct_over_typical']:.2f}  "
              f"elasticity {fit.get('elasticity', float('nan')):+.3f} "
              f"(t {fit.get('elasticity_t', float('nan')):+.1f}, R2 {fit.get('r2', float('nan')):.3f})"
              f"  observed move max x{fit.get('observed_move_max', float('nan')):.1f}")

    move = np.concatenate(pooled_move)
    half = np.concatenate(pooled_half)
    pooled = fit_elasticity(move, half)
    print(f"\npooled elasticity {pooled['elasticity']:+.4f} (t {pooled['elasticity_t']:+.1f}, "
          f"R2 {pooled['r2']:.3f}, n={pooled['n']}), observed move up to "
          f"x{pooled['observed_move_max']:.1f} of typical")

    # A pooled slope across symbols whose spreads differ by 200x is not a widening
    # elasticity, it is a cross-section. The within-symbol fit removes each symbol's own
    # level and is the only version that answers the question actually asked: when THIS
    # book's price moves, does THIS book's spread widen?
    within_move, within_half = [], []
    for m, h in zip(pooled_move, pooled_half):
        ok = np.isfinite(m) & np.isfinite(h) & (m > 0) & (h > 0)
        lm, lh = np.log(m[ok]), np.log(h[ok])
        within_move.append(lm - lm.mean())
        within_half.append(lh - lh.mean())
    wm = np.concatenate(within_move)
    wh = np.concatenate(within_half)
    design = np.column_stack([np.ones(wm.size), wm])
    beta, *_ = np.linalg.lstsq(design, wh, rcond=None)
    resid = wh - design @ beta
    se_w = float(np.sqrt((resid ** 2).sum() / max(wm.size - 2, 1)
                         / max(((wm - wm.mean()) ** 2).sum(), 1e-12)))
    within = {"elasticity": float(beta[1]), "elasticity_se": se_w,
              "elasticity_t": float(beta[1] / se_w) if se_w > 0 else None,
              "n": int(wm.size),
              "interpretation": "symbol fixed effects. This is the widening elasticity; the "
                                "pooled slope above is mostly the cross-section between a "
                                "0.02bp book and a 4.3bp book and must not be read as widening."}
    print(f"WITHIN-symbol elasticity {within['elasticity']:+.4f} "
          f"(t {within['elasticity_t']:+.1f}) -- the pooled slope was mostly cross-sectional")

    # Evaluate the fit at the dislocation multiples the events actually have. A K=4, Z=6 event
    # on this panel dislocates about 8 percent; typical 15-minute bar moves are around 0.1 to
    # 0.2 percent, so the event is roughly 40 to 80 times a typical bar move. That is far
    # outside the observed range and is labelled as such rather than quietly reported.
    base_half = float(np.median(half))
    ladder = {}
    for multiple in (1, 5, 10, 20, 40, 80, 160):
        predicted = float(np.exp(pooled["intercept"] + pooled["elasticity"]
                                 * np.log(multiple)))
        ladder[f"move_x{multiple}"] = {
            "predicted_half_spread_bps": predicted * 1e4,
            "multiple_of_median_half_spread": predicted / base_half if base_half > 0 else None,
            "inside_observed_range": bool(multiple <= pooled["observed_move_max"]),
        }
    print("\n=== predicted half-spread at event-sized moves (EXTRAPOLATION beyond x"
          f"{pooled['observed_move_max']:.0f}) ===")
    for tag, row in ladder.items():
        flag = "observed" if row["inside_observed_range"] else "EXTRAPOLATED"
        print(f"  {tag:10s} half-spread {row['predicted_half_spread_bps']:7.2f}bp  "
              f"x{row['multiple_of_median_half_spread']:5.2f} median   {flag}")

    # Is the fit usable as the DECISION charge? The contract named the fallback in advance
    # precisely so this could not be decided after seeing which answer flattered the
    # strategy. Three things disqualify it, and all three are visible above:
    #   (1) it is an extrapolation 2.5x to 10x beyond the largest move observed;
    #   (2) the within-symbol elasticity is ~0.02, so the pooled slope that drives the
    #       extrapolation is a cross-section between symbols, not a widening law;
    #   (3) the fit predicts a half-spread BELOW the 1.0bp this project already assumes,
    #       which would make the scenario built to be conservative cheaper than baseline.
    # A cost scenario for a strategy that trades into dislocations may not come out cheaper
    # than the flat charge it was built to challenge. So the declared fallback is invoked.
    fitted_event_half_bps = ladder["move_x40"]["predicted_half_spread_bps"]
    fit_usable = bool(
        ladder["move_x40"]["inside_observed_range"]
        and abs(within["elasticity"]) > 0.10
        and fitted_event_half_bps > 1.0
    )
    charge = {
        "BASELINE": 2.0 * (5.5 + 1.0 + 1.5),
        "ADVERSE": 2.0 * (6.0 + 2.0 + 3.0),
        "FITTED_FROM_QUOTES_NOT_USED": 2.0 * (5.5 + fitted_event_half_bps
                                              + 2.0 * fitted_event_half_bps),
        "EVENT_CONDITIONAL": (
            2.0 * (5.5 + fitted_event_half_bps + 2.0 * fitted_event_half_bps) if fit_usable
            else 2.0 * (6.0 + 3.0 * 2.0 + 3.0 * 3.0)),
        "EVENT_CONDITIONAL_source": "FITTED" if fit_usable else "DECLARED_FALLBACK",
        "fit_usable": fit_usable,
        "why": (
            "the fit is used" if fit_usable else
            "the fit is NOT used as the decision charge. It extrapolates 2.5x to 10x past the "
            "largest observed move; the within-symbol widening elasticity is about 0.02, so "
            "the pooled slope is a cross-section between a 0.02bp book and a 4.3bp book "
            "rather than a widening law; and it lands BELOW the 1.0bp half-spread this "
            "project already assumes, which cannot be the conservative scenario for a "
            "strategy that trades into dislocations. The contract's declared fallback -- "
            "ADVERSE with half-spread and slippage tripled -- is invoked instead."),
        "measured_finding_that_stands": (
            "quoted half-spreads on Binance USD-M perpetuals are far tighter than this "
            "project has been assuming (0.02bp on BTCUSDT, 0.24bp on SOLUSDT, 4.3bp on the "
            "thinnest name measured) and they widen by only 1 to 34 percent in the top one "
            "percent of bar moves. The flat 1.0bp charge is therefore conservative for the "
            "TOUCH. What remains unmeasured, and what the fallback stands in for, is the "
            "IMPACT of a taker order walking a book that is being consumed by a cascade."),
    }
    print(f"\nround-trip charges: BASELINE {charge['BASELINE']:.1f}bp  "
          f"ADVERSE {charge['ADVERSE']:.1f}bp  "
          f"fitted-from-quotes {charge['FITTED_FROM_QUOTES_NOT_USED']:.1f}bp  "
          f"EVENT_CONDITIONAL {charge['EVENT_CONDITIONAL']:.1f}bp "
          f"({charge['EVENT_CONDITIONAL_source']})")
    print(f"  {charge['why']}")

    payload = {
        "lineage": "M09-LINEAGE-041-CASCADE-REVERSION",
        "stage": "1d_event_conditional_execution_cost_measured_not_assumed",
        "source": {
            "dataset": "${TRADING_DATA_ROOT}/Downloaded/Binance/futures_um bookTicker and bookDepth",
            "venue": "Binance USD-M futures, public archive, checksum verified",
            "window": "2023-06-01..2023-06-03",
            "symbols": symbols,
            "access": "public, read-only, unauthenticated, already on disk; no network in "
                      "this run, no credentials, no mainnet",
        },
        "method": "quote-time-weighted relative half-spread per 15-minute bar, regressed in "
                  "logs on the bar's price move expressed as a multiple of that symbol's own "
                  "median absolute bar move",
        "why_time_weighted": "quote updates arrive fastest when the book is tight, so an "
                             "unweighted mean over updates understates the spread a taker "
                             "actually meets. The simple mean is reported beside it.",
        "per_symbol": per_symbol,
        "pooled_elasticity_fit": pooled,
        "within_symbol_elasticity_fit": within,
        "predicted_half_spread_ladder": ladder,
        "round_trip_charges_bps": charge,
        "declared_limitations": [
            "three days in one quiet month. The largest bar move observed is "
            f"{pooled['observed_move_max']:.1f}x a typical move, and events of interest are "
            "40x to 160x, so the charge applied to events is an extrapolated elasticity and "
            "not a measured cascade spread.",
            "six symbols, of which BTCUSDT is far more liquid than the panel median. The "
            "pooled fit is therefore weighted toward names whose spread barely moves.",
            "a quoted spread is not realised slippage. Depth is a snapshot with no "
            "consumption or replenishment, so it bounds feasibility and does not model a fill.",
            "the engine is additionally run against a brute cost ladder that requires none of "
            "this, so the promotion decision never rests on this extrapolation alone.",
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float),
                   encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
