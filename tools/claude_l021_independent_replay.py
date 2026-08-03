"""Independent Claude Code reproduction of Lineage-021 DEVELOPMENT.

Written only from the frozen artefacts, never from the Codex economic engine:

  - artifacts/freezes/m03_lineage_021_volatility_overlay_development_contract.json
  - artifacts/freezes/m03_lineage_021_selection_2026h1_freeze.json
  - docs/research/M03_LINEAGE_021_CAUSAL_VOLATILITY_OVERLAY_SPEC.md
  - docs/research/M03_LINEAGE_020_BINANCE_NETTED_SLICED_EXECUTION_SPEC.md
  - docs/research/M03_LINEAGE_019_BINANCE_BROAD_MOMENTUM_CAPACITY_SPEC.md
  - data/derived/b24/train_execution_4h.npz (sha256 22f8733840ec...)

Purpose is falsification, not confirmation: if the independently written engine
disagrees materially with result 311d1f51..., the one-shot 2026H1 SELECTION must
not be spent until the disagreement is explained.

Declared interpretations of contract clauses that the prose under-determines are
collected in INTERPRETATIONS below and are fixed before any number is read.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
CACHE = REPO / "data" / "derived" / "b24" / "train_execution_4h.npz"
CACHE_SHA256 = "22f8733840ec9e510451ee7654b9810366243a432f433198d9e9abc24e1e5350"

INTERPRETATIONS = {
    "close_alignment": "close[i] is the UTC close ending day i; the last close known "
                       "at the 00:30 open of day i is close[i-1].",
    "momentum": "7-day cross-sectional simple return close[i-1]/close[i-8]-1.",
    "vintage_life": "a vintage entered on day e is intended on days e..e+13 and is "
                    "flattened on day e+14, so 14 vintages are active after each rebalance.",
    "leg_notional": "capital*gross/(hold_days*legs_per_side*2) = one common notional per "
                    "vintage, capped by the minimum liquidity bound across its 8 legs.",
    "liquidity_bound": "0.25% of the 10th percentile of the trailing 20 daily execution-window "
                       "quote volumes over days t-20..t-1.",
    "impact": "impact_bps = impact_coefficient * 10000 * (fill_notional / slice_quote_volume), "
              "linear in realised participation.",
    "overlay_scope": "the risk multiplier scales the whole active-vintage account target on "
                     "day t, not only the new vintage.",
    "funding": "cash-per-unit fields are multiplied by the signed position live at the event.",
    "annualisation": "365.25 calendar days; no compounding on fixed reference capital.",
}

BASELINE_COSTS = {"fee_bps": 5.5, "half_spread_bps": 1.0, "slippage_bps": 1.5, "impact_coefficient": 1.0}
ADVERSE_COSTS = {"fee_bps": 6.0, "half_spread_bps": 2.0, "slippage_bps": 3.0, "impact_coefficient": 2.0}

LOOKBACK_DAYS = 7
HOLD_DAYS = 14
LEGS_PER_SIDE = 4
GROSS_FRACTION_RISK_ON = 0.5
LIQUIDITY_SIZING_FRACTION = 0.0025
SIZING_WINDOWS = 20
SIZING_QUANTILE = 0.10
N_SLICES = 16
HARD_PARTICIPATION_PER_SLICE = 0.02
RISK_WINDOW_DAYS = 28
RISK_THRESHOLD_ANNUAL_VOL = 0.60
RISK_OFF_MULTIPLIER = 0.25
RISK_ON_MULTIPLIER = 1.0
ANNUALIZATION_DAYS = 365.25
GAP_EXIT_ADVERSE_FRACTION = 0.10

# Lineage-021 holds LEGS_PER_SIDE winners and losers at one common notional.
# Lineage-022 deletes that parameter: every eligible symbol gets a demeaned
# linear-rank weight, bounded per symbol. Everything else runs the same code.
WEIGHTING_TOP_K = "TOP_K"
WEIGHTING_LINEAR_RANK = "LINEAR_RANK_DEMEANED"
MINIMUM_ELIGIBLE_SYMBOLS = 2 * LEGS_PER_SIDE

# Lineage-023 mechanisms. Every horizon is inherited from an existing freeze or
# is the canonical minimum; none was selected by comparison.
MECHANISMS = ("XS_MOM", "XS_REV", "XS_CARRY", "TS_MOM")
MECHANISM_LOOKBACK = {"XS_MOM": 7, "XS_REV": 1, "XS_CARRY": 7, "TS_MOM": RISK_WINDOW_DAYS}
CARRY_SIGN_INTERPRETATION = (
    "funding_cash_per_unit is already signed as cash received per long unit, so the "
    "carry trade is long where the perp pays you and short where you pay it. No further "
    "negation is applied; the contract string was ambiguous and this is resolved by "
    "economics, declared before the replay, not by result."
)


@dataclass
class Scenario:
    name: str
    capital: float = 100_000.0
    costs: dict = field(default_factory=lambda: dict(BASELINE_COSTS))
    zero_funding: bool = False
    invert_signal: bool = False
    zero_cost: bool = False
    signal_delay_days: int = 0
    volume_multiplier: float = 1.0


def load_panel() -> dict:
    digest = hashlib.sha256(CACHE.read_bytes()).hexdigest()
    if digest != CACHE_SHA256:
        raise SystemExit(f"cache sha256 mismatch: {digest}")
    z = np.load(CACHE, allow_pickle=True)
    return {
        "day_ms": z["day_ms"],
        "symbols": np.asarray(z["symbols"]),
        "membership": z["membership"],
        "close": z["close"],
        "high": z["high"],
        "low": z["low"],
        "quote_volume": z["quote_volume"],
        "execution_open": z["execution_open"],
        "execution_quote_volume": z["execution_quote_volume"],
        "funding_before": z["funding_cash_before_execution_per_unit"],
        "funding_during": z["funding_cash_during_execution_per_unit"],
        "funding_after": z["funding_cash_after_execution_per_unit"],
        "cache_sha256": digest,
    }


def market_volatility_series(panel: dict) -> np.ndarray:
    """Annualised sample stdev of the 28 cross-sectional median log returns ending at t-1."""
    close = panel["close"]
    member = panel["membership"]
    n_days = close.shape[0]

    prev = np.roll(close, 1, axis=0)
    prev[0] = np.nan
    with np.errstate(invalid="ignore", divide="ignore"):
        log_ret = np.log(close / prev)
    eligible = member & np.isfinite(log_ret)
    masked = np.where(eligible, log_ret, np.nan)
    with np.errstate(invalid="ignore"):
        market_ret = np.nanmedian(masked, axis=1)

    vol = np.full(n_days, np.nan)
    for t in range(n_days):
        lo = t - RISK_WINDOW_DAYS
        if lo < 0:
            continue
        window = market_ret[lo:t]  # 28 returns ending at t-1
        if not np.isfinite(window).all():
            continue
        vol[t] = np.std(window, ddof=1) * np.sqrt(ANNUALIZATION_DAYS)
    return vol


def causal_slice_volume(panel: dict, window: int = SIZING_WINDOWS) -> np.ndarray:
    """Volume an order router could actually know before a 15m bar opens.

    The frozen engine sizes each slice against that slice's OWN quote volume, but
    a bar's volume is not known until it closes. That is look-ahead, and it has a
    worse consequence than a small bias: realised participation is then measured
    against the same perfectly known volume, so it is bounded by the cap by
    construction and `capacity_breaches` can never be non-zero. The zero-breach
    floor is vacuous as implemented.

    The causal replacement is the trailing median of the same slice index over the
    prior `window` days, which respects intraday volume seasonality and is
    knowable in advance.
    """
    eqv = panel["execution_quote_volume"]
    n_days, n_sym, n_slice = eqv.shape
    out = np.full_like(eqv, np.nan)
    for t in range(window, n_days):
        hist = eqv[t - window:t]
        with np.errstate(invalid="ignore"):
            out[t] = np.nanmedian(hist, axis=0)
    return out


# Lineage-029 overlay modes. UNCONDITIONAL is the frozen Lineage-021..028 rule and
# stays the default so every prior result reproduces byte for byte.
OVERLAY_UNCONDITIONAL = "UNCONDITIONAL"
OVERLAY_SKIP_TOP_DISPERSION = "SKIP_TOP_DISPERSION"
OVERLAY_ONLY_TOP_DISPERSION = "ONLY_TOP_DISPERSION"
OVERLAY_DISPERSION_BOUNDARY = 2.0 / 3.0

CONVICTION_PERCENTILE_WINDOW = 252
# Bottom quintile of idiosyncratic share carries a measured mean/stdev of 0.002 --
# no risk-adjusted edge at all. The gate stands the book down there rather than
# levering up elsewhere.
IDIO_GATE_PERCENTILE = 0.20


def idio_dispersion_raw(panel: dict) -> np.ndarray:
    """One minus the average pairwise return correlation over the prior 28 days.

    The level, before any percentile transform. It needs 29 days of history and
    nothing else, which is what makes an absolute-threshold state rule live-eligible
    where a trailing-252-day percentile is not.
    """
    close = panel["close"]
    member = panel["membership"]
    n_days = close.shape[0]
    with np.errstate(invalid="ignore", divide="ignore"):
        ret1 = close / np.roll(close, 1, axis=0) - 1.0
    ret1[0] = np.nan

    raw = np.full(n_days, np.nan)
    for t in range(RISK_WINDOW_DAYS + 2, n_days):
        s = t - 1
        elig = np.nonzero(member[t])[0]
        if elig.size < 6:
            continue
        block = ret1[s - RISK_WINDOW_DAYS + 1:s + 1][:, elig]
        good = np.isfinite(block).all(axis=0)
        if good.sum() < 6:
            continue
        cm = np.corrcoef(block[:, good].T)
        raw[t] = 1.0 - np.nanmean(cm[np.triu_indices_from(cm, k=1)])
    return raw


def idio_share_rank(panel: dict, window: int = CONVICTION_PERCENTILE_WINDOW) -> np.ndarray:
    """Trailing percentile rank of one minus the average pairwise return correlation.

    Causal by construction: the correlation window ends at the prior close and the
    percentile is taken against the prior `window` days only.
    """
    raw = idio_dispersion_raw(panel)
    n_days = raw.shape[0]
    rank = np.full(n_days, np.nan)
    for t in range(window, n_days):
        hist = raw[t - window:t]
        hist = hist[np.isfinite(hist)]
        if hist.size >= window // 4 and np.isfinite(raw[t]):
            rank[t] = float((hist <= raw[t]).mean())
    return rank


def conviction_score(panel: dict, window: int = CONVICTION_PERCENTILE_WINDOW) -> np.ndarray:
    """Continuous causal conviction in [0,1] from the three surviving conditioners.

    Replaces the binary 28d/60%/0.25 overlay. IDIO_SHARE is one minus the average
    pairwise return correlation, LIQUIDITY_STATE is short-over-long median dollar
    volume, and MKT_VOL enters inverted. Each is converted to a trailing percentile
    rank over the prior `window` days -- causal, so no full-sample quantile leaks --
    and the score is their unweighted mean.
    """
    close = panel["close"]
    member = panel["membership"]
    qv = panel["quote_volume"]
    n_days = close.shape[0]

    with np.errstate(invalid="ignore", divide="ignore"):
        ret1 = close / np.roll(close, 1, axis=0) - 1.0
        logret = np.log(close / np.roll(close, 1, axis=0))
    ret1[0] = np.nan
    logret[0] = np.nan
    market = np.nanmedian(np.where(member & np.isfinite(logret), logret, np.nan), axis=1)

    raw = np.full((n_days, 3), np.nan)
    for t in range(RISK_WINDOW_DAYS + 32, n_days):
        s = t - 1  # everything ends at the prior close
        elig = np.nonzero(member[t])[0]
        if elig.size < 6:
            continue

        block = ret1[s - RISK_WINDOW_DAYS + 1:s + 1][:, elig]
        good = np.isfinite(block).all(axis=0)
        if good.sum() >= 6:
            cm = np.corrcoef(block[:, good].T)
            raw[t, 0] = 1.0 - np.nanmean(cm[np.triu_indices_from(cm, k=1)])

        short = np.nanmedian(qv[s - 6:s + 1][:, elig])
        long = np.nanmedian(qv[s - 59:s + 1][:, elig]) if s >= 59 else np.nan
        if np.isfinite(short) and np.isfinite(long) and long > 0:
            raw[t, 1] = short / long

        win = market[s - RISK_WINDOW_DAYS + 1:s + 1]
        if np.isfinite(win).all():
            raw[t, 2] = -float(np.std(win, ddof=1) * np.sqrt(ANNUALIZATION_DAYS))

    score = np.full(n_days, np.nan)
    for t in range(window, n_days):
        ranks = []
        for k in range(3):
            hist = raw[t - window:t, k]
            hist = hist[np.isfinite(hist)]
            if hist.size < window // 4 or not np.isfinite(raw[t, k]):
                continue
            ranks.append(float((hist <= raw[t, k]).mean()))
        if len(ranks) == 3:
            score[t] = float(np.mean(ranks))
    return score


def liquidity_bound(panel: dict) -> np.ndarray:
    """0.25% of the causal trailing 20-window 10th-percentile execution liquidity."""
    eqv = panel["execution_quote_volume"]
    with np.errstate(invalid="ignore"):
        window_liquidity = np.nansum(np.where(np.isfinite(eqv), eqv, np.nan), axis=2)
    all_nan = ~np.isfinite(eqv).any(axis=2)
    window_liquidity[all_nan] = np.nan

    n_days, n_sym = window_liquidity.shape
    bound = np.full((n_days, n_sym), np.nan)
    for t in range(SIZING_WINDOWS, n_days):
        hist = window_liquidity[t - SIZING_WINDOWS:t]
        ok = np.isfinite(hist).all(axis=0)
        if not ok.any():
            continue
        q = np.quantile(hist[:, ok], SIZING_QUANTILE, axis=0)
        bound[t, ok] = LIQUIDITY_SIZING_FRACTION * q
    return bound


def _top_bottom_weights(signal: np.ndarray, idx: np.ndarray, legs: int, invert: bool) -> np.ndarray:
    """Equal-weight long the top `legs` and short the bottom `legs`; unit absolute sum."""
    order = idx[np.argsort(signal[idx], kind="stable")]
    losers, winners = order[:legs], order[-legs:]
    if invert:
        winners, losers = losers, winners
    w = np.zeros(signal.shape[0])
    w[winners] = 0.5 / legs
    w[losers] = -0.5 / legs
    return w


def mechanism_weights(mech: str, sig_day: int, panel: dict, base_eligible: np.ndarray,
                      invert: bool) -> np.ndarray:
    """One mechanism's target book as a weight vector with unit absolute sum."""
    close = panel["close"]
    n_sym = close.shape[1]
    zero = np.zeros(n_sym)
    look = MECHANISM_LOOKBACK[mech]
    if sig_day - look < 0:
        return zero

    with np.errstate(invalid="ignore", divide="ignore"):
        if mech == "XS_MOM":
            signal = close[sig_day] / close[sig_day - look] - 1.0
        elif mech == "XS_REV":
            signal = -(close[sig_day] / close[sig_day - look] - 1.0)
        elif mech == "TS_MOM":
            signal = close[sig_day] / close[sig_day - look] - 1.0
        elif mech == "XS_CARRY":
            window = slice(sig_day - look + 1, sig_day + 1)
            cash = (
                panel["funding_before"][window].sum(axis=0)
                + panel["funding_during"][window].sum(axis=(0, 2))
                + panel["funding_after"][window].sum(axis=0)
            )
            signal = cash / close[sig_day]
        else:
            raise ValueError(mech)

    ok = base_eligible & np.isfinite(signal)
    idx = np.nonzero(ok)[0]

    if mech == "TS_MOM":
        # Directional rather than cross-sectional: each symbol against itself.
        if idx.size == 0:
            return zero
        w = np.zeros(n_sym)
        side = np.sign(signal[idx])
        side[side == 0] = 1.0
        if invert:
            side = -side
        w[idx] = side / idx.size
        return w

    if idx.size < MINIMUM_ELIGIBLE_SYMBOLS:
        return zero
    return _top_bottom_weights(signal, idx, LEGS_PER_SIDE, invert)


def run(panel: dict, sc: Scenario, weighting: str = WEIGHTING_TOP_K,
        mechanisms: tuple[str, ...] | None = None,
        mechanism_alphas: dict[str, float] | None = None,
        lookback_days: int = LOOKBACK_DAYS,
        hold_days: int = HOLD_DAYS,
        overlay: bool = True,
        causal_volume: bool = False,
        signal_matrix: np.ndarray | None = None,
        conviction: bool = False,
        conviction_cache: np.ndarray | None = None,
        idio_gate: float | None = None,
        idio_rank_cache: np.ndarray | None = None,
        state_hold: dict | None = None,
        hold_schedule: np.ndarray | None = None,
        overlay_mode: str = OVERLAY_UNCONDITIONAL,
        overlay_dispersion_boundary: float = OVERLAY_DISPERSION_BOUNDARY,
        trace: bool = False,
        overlay_fail_closed: bool = False,
        weight_matrix: np.ndarray | None = None,
        gross_schedule: np.ndarray | None = None) -> dict:
    close = panel["close"]
    member = panel["membership"]
    exec_open = panel["execution_open"]
    exec_qv = panel["execution_quote_volume"] * sc.volume_multiplier
    f_before = panel["funding_before"]
    f_during = panel["funding_during"]
    f_after = panel["funding_after"]
    symbols = panel["symbols"]
    n_days, n_sym = close.shape

    vol = market_volatility_series(panel)
    liq = liquidity_bound(panel)
    causal_qv = causal_slice_volume(panel) if causal_volume else None
    conv = None
    if conviction:
        conv = conviction_cache if conviction_cache is not None else conviction_score(panel)
    conviction_days = 0
    conviction_sum = 0.0
    idio_rank = None
    if idio_gate is not None:
        idio_rank = idio_rank_cache if idio_rank_cache is not None else idio_share_rank(panel)
    idio_gated_days = 0
    if hold_schedule is not None:
        # An online-fitted policy supplies the hold per day directly; the engine
        # must not re-derive it, or the fitting discipline would be bypassed.
        state_hold = state_hold or {"terciles": [0.0, 1.0], "low": 0, "mid": 0, "high": 0}
    if state_hold is not None and idio_rank is None and hold_schedule is None:
        idio_rank = idio_rank_cache if idio_rank_cache is not None else idio_share_rank(panel)
    state_hold_counts: dict[int, int] = {}
    # The prospective runtime replays this same function on forward data and needs the
    # per-day intent and per-slice fills, not just the aggregates. Sharing one engine
    # means a divergence between modelled and shadow execution is evidence about the
    # venue and the data, never about two implementations drifting apart.
    trace_rows: list[dict] = [] if trace else []

    vintage_gross_budget = sc.capital * GROSS_FRACTION_RISK_ON / hold_days
    target_leg_notional = vintage_gross_budget / (LEGS_PER_SIDE * 2)
    liquidity_capped_symbols = 0
    gross_shortfall = 0.0

    position = np.zeros(n_sym)
    vintages: list[tuple[int, np.ndarray]] = []  # (entry_day, intended signed quantity)

    daily_pnl = np.zeros(n_days)
    symbol_daily_pnl = np.zeros((n_days, n_sym))
    daily_price_pnl = np.zeros(n_days)
    daily_cost = np.zeros(n_days)
    daily_funding = np.zeros(n_days)
    daily_gross = np.zeros(n_days)
    symbol_pnl = np.zeros(n_sym)
    campaigns = 0
    risk_off_days = 0
    scored_days = 0
    capacity_breaches = 0
    max_realized_participation = 0.0
    partial_slices = 0
    cancelled_remainders = 0
    gap_exits = 0
    emergency_exit_pnl = 0.0
    margin_buffers: list[float] = []
    first_active_day = None

    fee_rate = 0.0 if sc.zero_cost else sc.costs["fee_bps"] / 1e4
    spread_rate = 0.0 if sc.zero_cost else sc.costs["half_spread_bps"] / 1e4
    slip_rate = 0.0 if sc.zero_cost else sc.costs["slippage_bps"] / 1e4
    impact_coeff = 0.0 if sc.zero_cost else sc.costs["impact_coefficient"]

    for t in range(1, n_days):
        px_now = close[t]
        px_prev = close[t - 1]
        pnl_price = 0.0
        pnl_cost = 0.0
        pnl_funding = 0.0
        sym_pnl_today = np.zeros(n_sym)

        # ---- funding on the position carried into the day, before execution -------
        if not sc.zero_funding:
            contrib = position * f_before[t]
            pnl_funding += contrib.sum()
            sym_pnl_today += contrib

        # ---- fail-closed gap policy ------------------------------------------------
        stale = ~np.isfinite(px_now) | ~np.isfinite(px_prev)
        gap_symbols = np.nonzero(stale & (position != 0.0))[0]
        for s in gap_symbols:
            last_px = px_prev[s]
            if not np.isfinite(last_px):
                back = t - 1
                while back >= 0 and not np.isfinite(close[back, s]):
                    back -= 1
                if back < 0:
                    position[s] = 0.0
                    continue
                last_px = close[back, s]
            qty = position[s]
            penalty = -GAP_EXIT_ADVERSE_FRACTION if qty > 0 else GAP_EXIT_ADVERSE_FRACTION
            exit_px = last_px * (1.0 + penalty)
            realised = qty * (exit_px - px_prev[s]) if np.isfinite(px_prev[s]) else qty * (exit_px - last_px)
            cost = abs(qty) * exit_px * (fee_rate + spread_rate + slip_rate)
            pnl_price += realised
            pnl_cost += cost
            sym_pnl_today[s] += realised - cost
            emergency_exit_pnl += realised - cost
            position[s] = 0.0
            gap_exits += 1
        # Vintages are (entry, weights) with a fixed hold and (entry, weights, hold)
        # with a state-dependent one, so index rather than unpack.
        for entry in vintages:
            entry[1][stale] = 0.0

        # ---- causal signal ---------------------------------------------------------
        sig_day = t - 1 - sc.signal_delay_days
        new_intended = np.zeros(n_sym)
        if sig_day - lookback_days >= 0:
            if signal_matrix is not None:
                # Precomputed ranking statistic, already causal and indexed by trade
                # day. The delay scenario shifts it exactly as it shifts momentum.
                src = t - sc.signal_delay_days
                momentum = signal_matrix[src] if src >= 0 else np.full(n_sym, np.nan)
            else:
                ref_now = close[sig_day]
                ref_then = close[sig_day - lookback_days]
                with np.errstate(invalid="ignore", divide="ignore"):
                    momentum = ref_now / ref_then - 1.0
            eligible = (
                member[t]
                & np.isfinite(momentum)
                & np.isfinite(exec_open[t, :, 0])
                & (exec_open[t, :, 0] > 0)
                & np.isfinite(liq[t])
                & np.isfinite(px_now)
                & np.isfinite(px_prev)
            )
            idx = np.nonzero(eligible)[0]
            if weight_matrix is not None:
                # Lineage-030. The book is an explicit target weight vector from a fitted
                # conditional-expectancy model rather than a rank of a single statistic,
                # so magnitude and confidence survive into position size instead of being
                # discarded by top-k. The weights are already causal and indexed by trade
                # day; the delay scenario shifts them exactly as it shifts momentum. Cost,
                # funding, liquidity bound, slicing and participation cap are untouched.
                src = t - sc.signal_delay_days
                raw = weight_matrix[src] if src >= 0 else np.zeros(n_sym)
                blend = np.where(eligible & np.isfinite(raw), raw, 0.0)
                if sc.invert_signal:
                    blend = -blend
                total = float(np.abs(blend).sum())
                if total > 0:
                    blend = blend / total
                    wanted = vintage_gross_budget * np.abs(blend)
                    bound = np.where(np.isfinite(liq[t]), liq[t], 0.0)
                    capped = np.minimum(wanted, bound)
                    live = np.abs(blend) > 0
                    liquidity_capped_symbols += int(np.count_nonzero(live & (capped < wanted - 1e-12)))
                    gross_shortfall += float((wanted - capped)[live].sum())
                    px0 = exec_open[t, :, 0]
                    usable = live & np.isfinite(px0) & (px0 > 0)
                    new_intended[usable] = np.sign(blend[usable]) * capped[usable] / px0[usable]
                    campaigns += 1
                    if first_active_day is None:
                        first_active_day = t
            elif mechanisms is not None:
                alphas = mechanism_alphas or {m: 1.0 / len(mechanisms) for m in mechanisms}
                blend = np.zeros(n_sym)
                for m in mechanisms:
                    blend += alphas[m] * mechanism_weights(m, sig_day, panel, eligible, sc.invert_signal)
                total = float(np.abs(blend).sum())
                if total > 0:
                    # Rescale to the Lineage-021 risk budget so the comparison is fair;
                    # netting between mechanisms would otherwise leave the book smaller.
                    blend /= total
                    wanted = vintage_gross_budget * np.abs(blend)
                    bound = np.where(np.isfinite(liq[t]), liq[t], 0.0)
                    capped = np.minimum(wanted, bound)
                    live = np.abs(blend) > 0
                    liquidity_capped_symbols += int(np.count_nonzero(live & (capped < wanted - 1e-12)))
                    gross_shortfall += float((wanted - capped)[live].sum())
                    px0 = exec_open[t, :, 0]
                    usable = live & np.isfinite(px0) & (px0 > 0)
                    new_intended[usable] = np.sign(blend[usable]) * capped[usable] / px0[usable]
                    campaigns += 1
                    if first_active_day is None:
                        first_active_day = t
            elif idx.size >= MINIMUM_ELIGIBLE_SYMBOLS:
                order = idx[np.argsort(momentum[idx], kind="stable")]
                if weighting == WEIGHTING_TOP_K:
                    losers = order[:LEGS_PER_SIDE]
                    winners = order[-LEGS_PER_SIDE:]
                    if sc.invert_signal:
                        winners, losers = losers, winners
                    legs = np.concatenate([winners, losers])
                    notional = min(target_leg_notional, float(np.min(liq[t][legs])))
                    if notional > 0:
                        new_intended[winners] = notional / exec_open[t, winners, 0]
                        new_intended[losers] = -notional / exec_open[t, losers, 0]
                        campaigns += 1
                        if first_active_day is None:
                            first_active_day = t
                else:
                    n = order.size
                    w = np.arange(n, dtype=float) - (n - 1) / 2.0
                    denom = float(np.abs(w).sum())
                    if denom > 0:
                        w /= denom
                        if sc.invert_signal:
                            w = -w
                        wanted = vintage_gross_budget * np.abs(w)
                        bound = liq[t][order]
                        capped = np.minimum(wanted, bound)
                        liquidity_capped_symbols += int(np.count_nonzero(capped < wanted - 1e-12))
                        gross_shortfall += float((wanted - capped).sum())
                        new_intended[order] = np.sign(w) * capped / exec_open[t, order, 0]
                        campaigns += 1
                        if first_active_day is None:
                            first_active_day = t

        # ---- expiry and account-level netting --------------------------------------
        if state_hold is None:
            vintages = [(e, q) for (e, q) in vintages if t - e < hold_days]
            vintages.append((t, new_intended))
        else:
            # Each vintage carries the hold chosen by the state on its own entry day.
            vintages = [(e, q, h) for (e, q, h) in vintages if t - e < h]
            if hold_schedule is not None:
                chosen = int(hold_schedule[t])
            else:
                r_t = idio_rank[t]
                chosen = 0
                if np.isfinite(r_t):
                    lo, hi = state_hold["terciles"]
                    chosen = (state_hold["low"] if r_t < lo
                              else state_hold["mid"] if r_t < hi else state_hold["high"])
            state_hold_counts[chosen] = state_hold_counts.get(chosen, 0) + 1
            if chosen > 0:
                vintages.append((t, new_intended, chosen))

        multiplier = RISK_ON_MULTIPLIER
        if conviction:
            # Continuous conviction replaces the binary switch. 2 * score makes the
            # expected multiplier one, so average gross is preserved by construction
            # and any gain is redistribution of risk rather than added leverage.
            multiplier = 2.0 * conv[t] if np.isfinite(conv[t]) else 0.0
            if np.isfinite(conv[t]):
                conviction_days += 1
                conviction_sum += multiplier
        elif overlay and np.isfinite(vol[t]) and vol[t] > RISK_THRESHOLD_ANNUAL_VOL:
            # Lineage-029. High market volatility is only treated as a reason to
            # stand down when cross-sectional dispersion is absent. The state-space
            # map found exactly one consistently negative joint cell -- low
            # dispersion with high volatility -- while the top dispersion tercile
            # carries the largest per-day tail spread measured in the sample. The
            # 2/3 boundary is the one Lineage-028 already uses; nothing is re-tuned.
            apply_risk_off = True
            if overlay_mode != OVERLAY_UNCONDITIONAL:
                if idio_rank is None:
                    raise ValueError("conditional overlay needs the dispersion state")
                r_t = idio_rank[t]
                top = bool(np.isfinite(r_t) and r_t >= overlay_dispersion_boundary)
                if overlay_mode == OVERLAY_SKIP_TOP_DISPERSION:
                    apply_risk_off = not top
                elif overlay_mode == OVERLAY_ONLY_TOP_DISPERSION:
                    apply_risk_off = top
                else:
                    raise ValueError(overlay_mode)
            if apply_risk_off:
                multiplier = RISK_OFF_MULTIPLIER
                risk_off_days += 1

        if idio_gate is not None and np.isfinite(idio_rank[t]) and idio_rank[t] < idio_gate:
            # No measurable risk-adjusted edge here; stand the book down entirely.
            multiplier = 0.0
            idio_gated_days += 1

        if gross_schedule is not None:
            # Lineage-030. The model states its own confidence, so exposure comes from a
            # causal per-day multiplier it produced rather than from a hand-set binary
            # switch. Lineage-025 failed at exactly this by preserving mean gross against
            # the NOMINAL rather than the EFFECTIVE budget and so smuggling in leverage;
            # the schedule is therefore normalised by its producer against the effective
            # multiplier of the candidate it is compared with, and that is asserted there.
            m = gross_schedule[t]
            multiplier = float(m) if np.isfinite(m) else 0.0
            if multiplier < RISK_ON_MULTIPLIER:
                risk_off_days += 1

        if overlay and overlay_fail_closed and not np.isfinite(vol[t]):
            # Found by running this engine forward. During the overlay's own 28-day
            # warmup `vol[t]` is NaN, and the risk-off branch is guarded by
            # np.isfinite, so the book traded at FULL gross with the risk control
            # silently inert. Harmless in a five-year backtest whose warmup is at the
            # start; a live system must fail closed instead. Default False so every
            # frozen Lineage-021..028 result reproduces unchanged.
            multiplier = 0.0
            risk_off_days += 1

        desired = np.zeros(n_sym)
        if state_hold is None:
            for _, q in vintages:
                desired += q
        else:
            for entry in vintages:
                desired += entry[1]
            # A variable hold makes the active-vintage count fluctuate, so rescale
            # the aggregate to the gross budget. Without this, gross would drift
            # with the state instead of staying controlled.
            px0 = exec_open[t, :, 0]
            with np.errstate(invalid="ignore"):
                notional = np.abs(desired) * np.where(np.isfinite(px0), px0, 0.0)
            total = float(np.nansum(notional))
            if total > 0:
                desired *= (sc.capital * GROSS_FRACTION_RISK_ON) / total
        desired *= multiplier
        desired[stale] = 0.0

        carried = position.copy()
        delta = desired - position
        fills_today: list[dict] = [] if trace else []

        # ---- 16 causal 15m slices ---------------------------------------------------
        remaining = delta.copy()
        tradeable = np.nonzero((np.abs(remaining) > 0) & ~stale)[0]
        for s in range(N_SLICES):
            if tradeable.size == 0:
                break
            slice_px = exec_open[t, :, s]
            slice_qv = exec_qv[t, :, s]                       # realised, known only at bar close
            sizing_qv = causal_qv[t, :, s] if causal_volume else slice_qv
            left = N_SLICES - s
            for j in tradeable:
                rem = remaining[j]
                if rem == 0.0:
                    continue
                px = slice_px[j]
                qv = slice_qv[j]
                size_qv = sizing_qv[j]
                if not np.isfinite(px) or px <= 0 or not np.isfinite(qv) or qv <= 0:
                    continue
                if not np.isfinite(size_qv) or size_qv <= 0:
                    continue
                request = rem / left
                # Physically honest routing. The child order is sized against a
                # volume estimate knowable before the bar opens, but no order can
                # fill more than the market actually prints, so the realised bar
                # volume caps the fill too. Neither bound uses foresight to decide
                # what to send; the unfilled remainder simply carries forward,
                # which is where the real economic cost of thin bars shows up.
                cap_causal = HARD_PARTICIPATION_PER_SLICE * size_qv / px
                cap_realized = HARD_PARTICIPATION_PER_SLICE * qv / px
                cap_qty = min(cap_causal, cap_realized) if causal_volume else cap_realized
                fill = np.sign(request) * min(abs(request), cap_qty)
                if fill == 0.0:
                    continue
                if abs(request) > cap_qty:
                    partial_slices += 1
                notional = abs(fill) * px
                participation = notional / qv
                max_realized_participation = max(max_realized_participation, participation)
                if participation > HARD_PARTICIPATION_PER_SLICE + 1e-12:
                    capacity_breaches += 1
                impact_rate = impact_coeff * participation
                cost = notional * (fee_rate + spread_rate + slip_rate + impact_rate)
                realised = fill * (px_now[j] - px) if np.isfinite(px_now[j]) else 0.0
                pnl_price += realised
                pnl_cost += cost
                sym_pnl_today[j] += realised - cost
                daily_gross[t] += notional
                position[j] += fill
                remaining[j] = rem - fill
                if trace:
                    fills_today.append({
                        "symbol": str(symbols[j]), "slice": s, "qty": float(fill),
                        "price": float(px), "notional": float(notional),
                        "requested_qty": float(request), "partial": bool(abs(request) > cap_qty),
                        "participation": float(participation),
                        "cost": float(cost),
                        "fee": float(notional * fee_rate),
                        "spread": float(notional * spread_rate),
                        "slippage": float(notional * slip_rate),
                        "impact": float(notional * impact_rate),
                    })
                if not sc.zero_funding:
                    fd = f_during[t, j, s]
                    if fd != 0.0:
                        c = position[j] * fd
                        pnl_funding += c
                        sym_pnl_today[j] += c
            tradeable = tradeable[np.abs(remaining[tradeable]) > 0]
        cancelled_remainders += int(np.count_nonzero(np.abs(remaining) > 1e-12))

        # ---- mark the carried position from prior close to current close ------------
        live = np.isfinite(px_now) & np.isfinite(px_prev)
        contrib = np.where(live, carried * (px_now - px_prev), 0.0)
        pnl_price += contrib.sum()
        sym_pnl_today += contrib

        if not sc.zero_funding:
            contrib = position * f_after[t]
            pnl_funding += contrib.sum()
            sym_pnl_today += contrib

        gross_notional = float(np.nansum(np.abs(position) * np.where(np.isfinite(px_now), px_now, 0.0)))
        if gross_notional > 0:
            margin_buffers.append(sc.capital / (gross_notional * 0.05))

        if trace:
            px_mark = np.where(np.isfinite(px_now), px_now, 0.0)
            live_idx = np.nonzero(np.abs(position) > 0)[0]
            trace_rows.append({
                "day": str(panel["day_ms"][t].astype("datetime64[ms]").astype("datetime64[D]")),
                "day_index": int(t),
                "gross_multiplier": float(multiplier),
                "state_value": float(idio_rank[t]) if idio_rank is not None else None,
                "market_volatility": float(vol[t]) if np.isfinite(vol[t]) else None,
                "chosen_hold": int(chosen) if state_hold is not None else int(hold_days),
                "active_vintages": len(vintages),
                "intent_notional": float(np.nansum(np.abs(desired) * px_mark)),
                "position_notional": float(np.nansum(np.abs(position) * px_mark)),
                "positions": {str(symbols[j]): float(position[j]) for j in live_idx},
                "fills": fills_today,
                "cancelled_remainder_symbols": int(np.count_nonzero(np.abs(remaining) > 1e-12)),
                "gap_exit_symbols": [str(symbols[s]) for s in gap_symbols],
                "price_pnl": float(pnl_price), "cost_pnl": float(pnl_cost),
                "funding_pnl": float(pnl_funding),
                "net_pnl": float(pnl_price - pnl_cost + pnl_funding),
            })

        daily_price_pnl[t] = pnl_price
        daily_cost[t] = pnl_cost
        daily_funding[t] = pnl_funding
        daily_pnl[t] = pnl_price - pnl_cost + pnl_funding
        symbol_daily_pnl[t] = sym_pnl_today
        symbol_pnl += sym_pnl_today
        if first_active_day is not None and t >= first_active_day:
            scored_days += 1

    start = first_active_day if first_active_day is not None else 1
    pnl = daily_pnl[start:]
    days = panel["day_ms"][start:]
    years = len(pnl) / ANNUALIZATION_DAYS
    total = float(pnl.sum())
    equity = np.cumsum(pnl)
    peak = np.maximum.accumulate(np.concatenate([[0.0], equity]))[1:]
    drawdown = float(np.max(peak - equity)) / sc.capital if len(equity) else 0.0
    sd = float(np.std(pnl, ddof=1)) if len(pnl) > 1 else 0.0
    sharpe = float(np.mean(pnl)) / sd * np.sqrt(ANNUALIZATION_DAYS) if sd > 0 else 0.0
    pos = float(pnl[pnl > 0].sum())
    neg = float(-pnl[pnl < 0].sum())

    dates = days.astype("datetime64[ms]").astype("datetime64[D]")
    years_idx = dates.astype("datetime64[Y]").astype(int) + 1970
    months_idx = dates.astype("datetime64[M]").astype(int)
    quarters_idx = months_idx // 3
    half = len(pnl) // 2

    def bucket(keys):
        out = {}
        for k, v in zip(keys, pnl):
            out[int(k)] = out.get(int(k), 0.0) + float(v)
        return out

    by_year = bucket(years_idx)
    by_quarter = bucket(quarters_idx)
    by_month = bucket(months_idx)

    positive_share = 0.0
    positive_total = float(symbol_pnl[symbol_pnl > 0].sum())
    if positive_total > 0:
        positive_share = float(symbol_pnl.max()) / positive_total
    best_symbol = int(np.argmax(symbol_pnl))
    best_year = max(by_year, key=by_year.get) if by_year else None

    return {
        "scenario": sc.name,
        "weighting": weighting,
        "capital": sc.capital,
        "liquidity_capped_symbol_days": liquidity_capped_symbols,
        "gross_shortfall_notional": gross_shortfall,
        "total_pnl": total,
        "annualized_return": total / sc.capital / years if years > 0 else 0.0,
        "daily_sharpe": sharpe,
        "daily_profit_factor": pos / neg if neg > 0 else float("inf"),
        "max_drawdown_fraction": drawdown,
        "scored_days": int(len(pnl)),
        "years": years,
        "first_half_pnl": float(pnl[:half].sum()),
        "second_half_pnl": float(pnl[half:].sum()),
        "positive_years": sum(1 for v in by_year.values() if v > 0),
        "total_years": len(by_year),
        "positive_quarters": sum(1 for v in by_quarter.values() if v > 0),
        "total_quarters": len(by_quarter),
        "positive_months": sum(1 for v in by_month.values() if v > 0),
        "total_months": len(by_month),
        "by_year": {str(k): round(v, 2) for k, v in sorted(by_year.items())},
        "campaigns": campaigns,
        "risk_off_days": risk_off_days,
        "conviction_days": conviction_days,
        "idio_gated_days": idio_gated_days,
        "state_hold_counts": {str(k): v for k, v in sorted(state_hold_counts.items())},
        "mean_conviction_multiplier": conviction_sum / conviction_days if conviction_days else 0.0,
        "max_positive_symbol_share": positive_share,
        "best_symbol": str(symbols[best_symbol]),
        "leave_best_symbol_pnl": total - float(symbol_pnl[best_symbol]),
        "leave_best_year_pnl": total - by_year[best_year] if best_year is not None else total,
        "price_pnl": float(daily_price_pnl[start:].sum()),
        "cost_pnl": float(daily_cost[start:].sum()),
        "funding_pnl": float(daily_funding[start:].sum()),
        "gross_traded_notional": float(daily_gross[start:].sum()),
        "capacity_breaches": capacity_breaches,
        "max_realized_participation": max_realized_participation,
        "partial_slices": partial_slices,
        "cancelled_remainders": cancelled_remainders,
        "gap_exits": gap_exits,
        "emergency_exit_pnl": emergency_exit_pnl,
        "min_margin_buffer": float(min(margin_buffers)) if margin_buffers else float("inf"),
        "_daily_pnl": pnl,
        "_symbol_daily_pnl": symbol_daily_pnl[start:],
        "_days": days,
        "_symbols": symbols,
        "_trace": trace_rows,
    }


SCENARIOS = [
    Scenario("BASELINE_100K"),
    Scenario("ADVERSE_100K", costs=dict(ADVERSE_COSTS)),
    Scenario("ZERO_FUNDING_100K", zero_funding=True),
    Scenario("INVERTED_ZERO_COST_100K", invert_signal=True, zero_cost=True, zero_funding=False),
    Scenario("DELAYED_SIGNAL_ONE_DAY_ADVERSE_100K", costs=dict(ADVERSE_COSTS), signal_delay_days=1),
    Scenario("HALF_EXECUTION_VOLUME_BASELINE_100K", volume_multiplier=0.5),
    Scenario("BASELINE_1M", capital=1_000_000.0),
    Scenario("ADVERSE_1M", capital=1_000_000.0, costs=dict(ADVERSE_COSTS)),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--only", default=None, help="comma separated scenario names")
    ap.add_argument("--dump-dir", default=None, help="directory for per-scenario daily npz dumps")
    ap.add_argument("--lineage", default="021", choices=["021", "022", "023"],
                    help="021 four legs per side; 022 rank weights; 023 multi-mechanism blend")
    ap.add_argument("--mechanism", default=None,
                    help="replay a single Lineage-023 mechanism standalone")
    ap.add_argument("--alphas", default=None,
                    help="JSON map of mechanism to blend weight; equal if omitted")
    args = ap.parse_args()

    weighting = WEIGHTING_LINEAR_RANK if args.lineage == "022" else WEIGHTING_TOP_K
    mechanisms = None
    if args.mechanism:
        mechanisms = (args.mechanism,)
    elif args.lineage == "023":
        mechanisms = MECHANISMS
    alphas = json.loads(args.alphas) if args.alphas else None
    if alphas is not None and mechanisms is not None:
        # An explicit alpha map defines the blend, including any subset of it.
        mechanisms = tuple(alphas)

    panel = load_panel()
    wanted = set(args.only.split(",")) if args.only else None
    results = {}
    for sc in SCENARIOS:
        if wanted and sc.name not in wanted:
            continue
        r = run(panel, sc, weighting=weighting, mechanisms=mechanisms, mechanism_alphas=alphas)
        daily = r.pop("_daily_pnl")
        sym_daily = r.pop("_symbol_daily_pnl")
        days = r.pop("_days")
        syms = r.pop("_symbols")
        if args.dump_dir:
            out = Path(args.dump_dir)
            out.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(
                out / f"{sc.name}.npz",
                daily_pnl=daily,
                symbol_daily_pnl=sym_daily,
                day_ms=days,
                symbols=syms,
                capital=sc.capital,
            )
        results[sc.name] = r
        print(
            f"{sc.name:38s} pnl={r['total_pnl']:>12,.2f} "
            f"ann={r['annualized_return']*100:6.2f}% sharpe={r['daily_sharpe']:5.3f} "
            f"pf={r['daily_profit_factor']:5.3f} dd={r['max_drawdown_fraction']*100:5.2f}% "
            f"yrs={r['positive_years']}/{r['total_years']} q={r['positive_quarters']}/{r['total_quarters']}"
        )

    payload = {
        "interpretations": INTERPRETATIONS,
        "cache_sha256": panel["cache_sha256"],
        "results": results,
    }
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
