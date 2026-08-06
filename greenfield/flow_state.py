"""Greenfield order-flow state: signed aggression paired with the move it produced.

Contract: artifacts/freezes/g001_absorption_impact_contract.json, frozen before the first
number. MISSION-12 requires isolation from inherited strategy code, so this module carries
its own panel loader and its own causal statistics rather than importing the cascade tools.
Nothing here knows about lineages, gates or candidates.

The one economic idea: in perpetual futures price moves because takers cross the spread, so
the pair (signed aggressive flow, realised move) separates states that a price-only signal
cannot. Heavy aggression with a large move is liquidity demand meeting a thin book. Heavy
aggression with almost no move is absorption -- someone large is being filled passively
without conceding price, which means size exists on the other side and is not finished.

Every statistic here ends strictly before the bar it describes. That is the only way the
result can mean anything, and it is tested rather than asserted.
"""

from __future__ import annotations

import numpy as np

# --- frozen in the contract, not tunable ------------------------------------------------
SIGMA_WINDOW = 672          # 7 days of 15m bars
SIGMA_MIN_COUNT = 480
QUANTILE_WINDOW = 5760      # 60 days, the trailing window ranks are taken against
QUANTILE_MIN_COUNT = 2880
LOWER_TERCILE = 1.0 / 3.0
UPPER_TERCILE = 2.0 / 3.0
BARS_PER_DAY = 96


def load_panels(paths: list) -> dict:
    """Assemble the panels into one contiguous (bar, symbol) view.

    Panels arrive as (day, symbol, bar_of_day). Reshaping day-major to a single time axis
    is what makes a rolling window mean "the previous N bars" instead of "the previous N
    bars of this calendar day". Symbols are concatenated, deduplicated by name.
    """
    fields = ("open", "high", "low", "close", "quote_volume", "taker_buy_quote")
    out, seen, day_ms = {f: [] for f in fields}, [], None
    for p in paths:
        z = np.load(p, allow_pickle=True)
        syms = [str(s) for s in z["symbols"]]
        if day_ms is None:
            day_ms = z["day_ms"]
        elif not np.array_equal(day_ms, z["day_ms"]):
            raise ValueError("panels do not share a day axis; refusing to splice them")
        keep = [i for i, s in enumerate(syms) if s not in seen]
        for i in keep:
            seen.append(syms[i])
        for f in fields:
            a = z[f][:, keep, :]                       # (day, kept_symbol, bar)
            d, n, b = a.shape
            # (day, symbol, bar) -> (day*bar, symbol)
            out[f].append(np.ascontiguousarray(a.transpose(0, 2, 1).reshape(d * b, n)))
    panel = {f: np.concatenate(out[f], axis=1).astype(np.float64) for f in fields}
    panel["symbols"] = seen
    panel["day_ms"] = day_ms
    panel["day_index"] = np.repeat(np.arange(len(day_ms)), BARS_PER_DAY)
    return panel


def flow_imbalance(quote_volume: np.ndarray, taker_buy_quote: np.ndarray) -> np.ndarray:
    """Signed share of aggression in [-1,+1]. Undefined where nothing traded."""
    with np.errstate(invalid="ignore", divide="ignore"):
        ofi = (2.0 * taker_buy_quote - quote_volume) / quote_volume
    return np.where(np.isfinite(ofi) & (quote_volume > 0), ofi, np.nan)


def bar_move(open_: np.ndarray, close: np.ndarray) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.log(close / open_)
    return np.where(np.isfinite(r), r, np.nan)


def _rolling_nan_stats(x: np.ndarray, window: int, min_count: int) -> tuple:
    """Trailing count, sum and sum-of-squares over `window` bars ENDING AT the bar before.

    Cumulative sums with NaN treated as absent. The returned arrays are aligned so that
    index t describes bars [t-window, t-1] inclusive -- strictly before t.
    """
    ok = np.isfinite(x)
    v = np.where(ok, x, 0.0)
    cs = np.cumsum(v, axis=0)
    cs2 = np.cumsum(v * v, axis=0)
    cn = np.cumsum(ok, axis=0)
    z = np.zeros((1, x.shape[1]))
    cs, cs2, cn = (np.vstack([z, cs]), np.vstack([z, cs2]), np.vstack([z, cn]))
    hi = np.arange(x.shape[0])            # exclusive end at t means index t in padded
    lo = np.maximum(hi - window, 0)
    n = cn[hi] - cn[lo]
    s = cs[hi] - cs[lo]
    s2 = cs2[hi] - cs2[lo]
    n = np.where(n >= min_count, n, np.nan)
    return n, s, s2


def trailing_sigma(move: np.ndarray) -> np.ndarray:
    """Standard deviation of bar moves over the previous SIGMA_WINDOW bars."""
    n, s, s2 = _rolling_nan_stats(move, SIGMA_WINDOW, SIGMA_MIN_COUNT)
    with np.errstate(invalid="ignore", divide="ignore"):
        var = (s2 - s * s / n) / (n - 1.0)
    return np.sqrt(np.where(var > 0, var, np.nan))


def tercile_thresholds(x: np.ndarray, window: int = QUANTILE_WINDOW,
                       min_count: int = QUANTILE_MIN_COUNT,
                       block: int = BARS_PER_DAY) -> tuple:
    """The trailing 1/3 and 2/3 cut points of x, per symbol, ending before each block.

    Comparing a value against the empirical terciles of its own trailing window is exactly
    what the contract's tercile cut means, and it needs two order statistics rather than a
    full rank -- so this is one vectorised quantile per day instead of one sort per symbol
    per day.

    Bars are processed one day at a time and the reference window is held at the day's
    start, so every threshold uses only data at least one full day old. That is strictly
    MORE causal than a per-bar window, never less, and so cannot manufacture an edge.
    """
    T, N = x.shape
    lo_thr = np.full((T, N), np.nan)
    hi_thr = np.full((T, N), np.nan)
    for start in range(0, T, block):
        stop = min(start + block, T)
        ref = x[max(start - window, 0):start]
        if ref.shape[0] < min_count:
            continue
        enough = np.isfinite(ref).sum(axis=0) >= min_count
        if not enough.any():
            continue
        with np.errstate(invalid="ignore"):
            q = np.nanquantile(ref, [LOWER_TERCILE, UPPER_TERCILE], axis=0)
        lo_thr[start:stop] = np.where(enough, q[0], np.nan)
        hi_thr[start:stop] = np.where(enough, q[1], np.nan)
    return lo_thr, hi_thr


def magnitude_bands(x: np.ndarray, cache: tuple | None = None) -> tuple:
    """Boolean masks for "top tercile" and "bottom tercile" of |x| against its own past."""
    a = np.abs(x)
    lo_thr, hi_thr = cache if cache is not None else tercile_thresholds(a)
    with np.errstate(invalid="ignore"):
        return (a >= hi_thr) & np.isfinite(hi_thr), (a <= lo_thr) & np.isfinite(lo_thr)


def classify(ofi: np.ndarray, z_move: np.ndarray,
             ofi_cache: tuple | None = None, move_cache: tuple | None = None) -> dict:
    """Assign each bar to a cell of the frozen tercile grid, on ABSOLUTE magnitudes.

    Returns boolean masks plus the declared trade side. Side is +1 for long, -1 for short,
    0 for a cell declared FLAT. The sides come from the contract and are not chosen here.
    Caches are accepted so a control that perturbs only one axis need not recompute both.
    """
    hi_f, lo_f = magnitude_bands(ofi, ofi_cache)
    hi_m, lo_m = magnitude_bands(z_move, move_cache)
    sign_ofi = np.sign(ofi)
    sign_mov = np.sign(z_move)
    return {
        "ABSORPTION": {"mask": hi_f & lo_m, "side": -sign_ofi},
        "VACUUM": {"mask": hi_f & hi_m, "side": sign_ofi},
        "MOVE_WITHOUT_FLOW": {"mask": lo_f & hi_m, "side": -sign_mov},
        "QUIET": {"mask": lo_f & lo_m, "side": np.zeros_like(sign_ofi)},
    }


def forward_return(open_: np.ndarray, horizon: int) -> np.ndarray:
    """Return from the open of t+1 to the open of t+1+horizon.

    Entry is the next bar's open, which is the first price reachable after a decision made
    at the close of t. Exit is an open too, so both legs are the same kind of price.
    """
    T = open_.shape[0]
    entry = np.full_like(open_, np.nan)
    exit_ = np.full_like(open_, np.nan)
    entry[:T - 1] = open_[1:]
    if T - 1 - horizon > 0:
        exit_[:T - 1 - horizon] = open_[1 + horizon:]
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.log(exit_ / entry)
    return np.where(np.isfinite(r), r, np.nan)
