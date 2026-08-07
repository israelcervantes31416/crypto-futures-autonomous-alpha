"""Passive-execution simulator: post a limit, fill only on penetration, charge every miss.

Contract: artifacts/freezes/g002_passive_execution_contract.json.

A maker backtest lies in three predictable ways, so all three are closed here by
construction rather than by assertion:

1. it fills on a touch. A resting order at the back of the queue need not trade when price
   merely reaches its level, so a fill requires STRICT penetration.
2. it drops the signals that never filled. Those are exactly the ones where price ran away,
   which is to say the profitable ones, so dropping them manufactures edge. Misses are
   returned and the per-signal expectancy counts them as zero.
3. it assumes the exit limit always fills. It does not, so an unfilled exit is force-closed
   at the holding limit as a TAKER, paying the taker cost.

Same-bar ambiguity is resolved adversely: if the entry bar could also have filled the exit,
it is assumed not to have.

Everything is vectorised over time and looped over symbols, which keeps the forward rolling
extrema to one-dimensional windows instead of a three-dimensional view of the whole panel.
"""

from __future__ import annotations

import numpy as np

MAKER_FEE_BP = 2.0
TAKER_FEE_BP = 5.5
DEFAULT_HALF_SPREAD_BP = 3.0
HALF_SPREAD_FLOOR_BP = 1.0


def _forward_extreme(x: np.ndarray, window: int, kind: str) -> np.ndarray:
    """Extreme of x over bars [t+1, t+window], per bar, for a single symbol.

    Sliding windows on a one-dimensional series, so memory stays at T*window for one symbol
    rather than T*window*symbols for the panel.
    """
    T = x.shape[0]
    out = np.full(T, np.nan)
    if T <= window:
        return out
    view = np.lib.stride_tricks.sliding_window_view(x, window)      # (T-window+1, window)
    red = np.nanmax(view, axis=1) if kind == "max" else np.nanmin(view, axis=1)
    out[: T - window] = red[1:]                                     # window starts at t+1
    return out


def _first_penetration(level: np.ndarray, extreme_series: np.ndarray, bars: int,
                       direction: str) -> np.ndarray:
    """Bars ahead (1..bars) at which price first penetrates `level`, else -1.

    `extreme_series` is unused for bars == 1 and kept for symmetry of the call site.
    """
    T = level.shape[0]
    hit = np.full(T, -1, dtype=np.int64)
    for j in range(bars, 0, -1):                 # descending so the earliest wins
        shifted = np.full(T, np.nan)
        shifted[: T - j] = extreme_series[j:]
        ok = (shifted < level) if direction == "below" else (shifted > level)
        hit = np.where(ok & np.isfinite(shifted), j, hit)
    return hit


def simulate_symbol(o: np.ndarray, h: np.ndarray, l: np.ndarray, c: np.ndarray,
                    sigma: np.ndarray, side: np.ndarray, k: float, m: float,
                    fill_window: int, hold_bars: int, half_spread_bp: float,
                    force_taker_exit: bool = False) -> dict:
    """One symbol, one parameter set. `side` is +1 long, -1 short, 0 no signal.

    Returns per-signal arrays: whether it filled, and the net basis points earned. A signal
    that never filled has net 0.0 and filled False -- it is a real outcome, not a gap.
    """
    T = c.shape[0]
    active = (side != 0) & np.isfinite(sigma) & np.isfinite(c) & (sigma > 0)
    net_bp = np.zeros(T)
    filled = np.zeros(T, dtype=bool)
    forced = np.zeros(T, dtype=bool)
    blank = {"active": active, "filled": filled, "net_bp": net_bp, "forced": forced,
             "unevaluable": np.zeros(T, dtype=bool)}
    if not active.any():
        return blank

    long_ = side > 0
    # Entry posted on the passive side: below for a long, above for a short.
    entry = np.where(long_, c * np.exp(-k * sigma), c * np.exp(+k * sigma))

    # Fill requires strict penetration within the fill window.
    hit_lo = _first_penetration(entry, l, fill_window, "below")
    hit_hi = _first_penetration(entry, h, fill_window, "above")
    fill_bar = np.where(long_, hit_lo, hit_hi)
    got = active & (fill_bar > 0)
    if not got.any():
        return blank

    # Target posted from the entry price, on the favourable side.
    target = np.where(long_, entry * np.exp(+m * sigma), entry * np.exp(-m * sigma))

    idx = np.flatnonzero(got)
    fb = idx + fill_bar[idx]                       # absolute bar of the entry fill
    keep = fb + hold_bars < T
    idx, fb = idx[keep], fb[keep]
    if idx.size == 0:
        return blank

    # Exit search starts at fb+1: a favourable same-bar exit is refused, which is adverse.
    fwd_max = _forward_extreme(h, hold_bars, "max")
    fwd_min = _forward_extreme(l, hold_bars, "min")
    reach = np.where(long_[idx], fwd_max[fb] > target[idx], fwd_min[fb] < target[idx])
    reach &= np.isfinite(np.where(long_[idx], fwd_max[fb], fwd_min[fb]))
    if force_taker_exit:
        reach = np.zeros_like(reach)

    exit_px = np.where(reach, target[idx], c[fb + hold_bars])

    # A trade whose exit price does not exist -- the symbol stopped trading mid-position --
    # cannot be evaluated. It is excluded and COUNTED, never silently zeroed: zeroing it
    # would treat a delisting as a flat outcome, and letting the NaN through poisons every
    # mean downstream. The count is reported so the size of the exclusion is visible.
    ok = np.isfinite(exit_px) & np.isfinite(entry[idx]) & (exit_px > 0)
    unevaluable = np.zeros(T, dtype=bool)
    unevaluable[idx[~ok]] = True
    idx, exit_px, reach = idx[ok], exit_px[ok], reach[ok]
    if idx.size == 0:
        return {"active": active, "filled": filled, "net_bp": net_bp, "forced": forced,
                "unevaluable": unevaluable}

    gross = np.where(long_[idx],
                     np.log(exit_px / entry[idx]),
                     np.log(entry[idx] / exit_px)) * 1e4

    hs = max(half_spread_bp, HALF_SPREAD_FLOOR_BP)
    cost = MAKER_FEE_BP + np.where(reach, MAKER_FEE_BP, TAKER_FEE_BP + hs)

    net_bp[idx] = gross - cost
    filled[idx] = True
    forced[idx] = ~reach
    return {"active": active, "filled": filled, "net_bp": net_bp, "forced": forced,
            "unevaluable": unevaluable}


def aggregate(per_symbol: list, day_index: np.ndarray) -> dict:
    """Collapse per-symbol outcomes into the metrics the contract asks for."""
    act = np.concatenate([np.flatnonzero(p["active"]) * 0 + i
                          for i, p in enumerate(per_symbol)]) if per_symbol else np.array([])
    # Unevaluable signals are removed from the denominator too: they are not misses, they
    # are observations we cannot score, and counting them as zero would be a claim.
    n_uneval = int(sum(p["unevaluable"].sum() for p in per_symbol))
    n_signals = int(sum((p["active"] & ~p["unevaluable"]).sum() for p in per_symbol))
    if n_signals == 0:
        return {"signals": 0, "unevaluable": n_uneval}
    n_filled = int(sum(p["filled"].sum() for p in per_symbol))
    net_all = np.concatenate([p["net_bp"][p["active"] & ~p["unevaluable"]]
                              for p in per_symbol])
    net_fill = np.concatenate([p["net_bp"][p["filled"]] for p in per_symbol])
    forced = int(sum(p["forced"].sum() for p in per_symbol))
    per_sym_pnl = np.array([p["net_bp"][p["filled"]].sum() for p in per_symbol])
    total = per_sym_pnl.sum()
    if not np.isfinite(net_all).all():
        raise ValueError("non-finite net basis points reached the aggregate; a trade was "
                         "scored without a usable exit price")
    return {
        "signals": n_signals,
        "unevaluable": n_uneval,
        "filled": n_filled,
        "fill_rate": n_filled / n_signals,
        "net_bp_per_signal": float(net_all.mean()),
        "net_bp_per_filled": float(net_fill.mean()) if n_filled else None,
        "forced_taker_exit_share": forced / n_filled if n_filled else None,
        "symbol_concentration_max_share": (float(np.max(np.abs(per_sym_pnl)) / abs(total))
                                          if total != 0 else None),
        "symbols_contributing": int((per_sym_pnl != 0).sum()),
        "_net_per_signal_values": net_all,
        "_symbol_pnl": per_sym_pnl,
        "_owner": act,
    }
