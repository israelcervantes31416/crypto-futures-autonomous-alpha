"""Candidate registry and causal target-book construction.

Every candidate is declared with its honest operating gross rather than its nominal
one. The distinction matters: PROJECT_STATE records that at the inherited nominal
gross of 0.50, Lineage-024 carries a 30.6% probability of breaching its own 10%
drawdown budget over five years. The runtime operates the gross whose bootstrapped
p95 drawdown fits the budget, which is the number a real operator would use.

Live eligibility is enforced, not assumed. The dispersion state needs a 252-day
trailing percentile of a 28-day correlation, and the only history this project may
use is post-seal. That was measured, not guessed: absolute TRAIN cut points agree
with the percentile rule on 65.7% of days and collapse the early walk-forward window,
and no shorter percentile window survives a 5% tolerance. So the state-dependent
candidates warm up in shadow and the runtime operates the one that is eligible today.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import claude_l021_independent_replay as rep  # noqa: E402

# The frozen forty-symbol panel the candidates were developed on. Ranking the live
# archive by liquidity no longer selects crypto -- Binance USD-M now lists commodity,
# equity and index perpetuals under a contractType this panel never contained -- so
# the universe stays frozen to keep the runtime evidence about the same asset class.
PANEL_UNIVERSE = [
    "AAVEUSDT", "ADAUSDT", "ALGOUSDT", "ATOMUSDT", "AVAXUSDT", "BCHUSDT", "BNBUSDT",
    "BTCUSDT", "COMPUSDT", "CRVUSDT", "DOGEUSDT", "DOTUSDT", "EGLDUSDT", "EOSUSDT",
    "ETCUSDT", "ETHUSDT", "FILUSDT", "FTMUSDT", "IOTAUSDT", "KAVAUSDT", "LINKUSDT",
    "LTCUSDT", "LUNAUSDT", "MKRUSDT", "NEARUSDT", "RUNEUSDT", "SNXUSDT", "SOLUSDT",
    "SRMUSDT", "SUSHIUSDT", "THETAUSDT", "TRBUSDT", "TRXUSDT", "UNIUSDT", "WAVESUSDT",
    "XEMUSDT", "XLMUSDT", "XRPUSDT", "YFIUSDT", "ZECUSDT",
]

POINT_IN_TIME_UNIVERSE_SIZE = 20
# Headroom below which a book is treated as riding its eligibility floor. Two names, because
# TRAIN itself averaged 18.17 eligible against a 16-name demand and that thin margin is what
# makes attrition damage look catastrophic in sample. This is a health flag, not a gate: it is
# recorded so a shrinking universe is visible before it stops the book, and it never suppresses
# an intent on its own.
ELIGIBILITY_HEADROOM_WARNING = 2
STATE_WARMUP_DAYS = 281   # 252-day percentile of a 28-day correlation, plus a day of lag

# The overlay needs 28 consecutive cross-sectional market returns. Those are medians over
# the point-in-time universe, and the universe itself cannot be formed until 20 days of
# liquidity history exist -- so the 28-day window cannot begin until day 20. This was 29
# until the universe rule was corrected, and the correction cascaded: restricting
# membership also restricted the market-return series the overlay is built from. Measured,
# not assumed; the runtime settled zero days until the number was fixed here.
BASE_WARMUP_DAYS = 20 + 28 + 1


@dataclass(frozen=True)
class Candidate:
    name: str
    lineage: str
    gross_fraction: float
    warmup_days: int
    status: str
    note: str
    lookback_days: int = 14
    hold_budget_divisor: int = 5
    legs_per_side: int = 4
    overlay: bool = True
    overlay_mode: str = rep.OVERLAY_UNCONDITIONAL
    state_hold: dict | None = None
    idio_gate: float | None = None
    contract_sha256: str | None = None
    extra: dict = field(default_factory=dict)

    @property
    def needs_state(self) -> bool:
        return self.state_hold is not None or self.idio_gate is not None \
            or self.overlay_mode != rep.OVERLAY_UNCONDITIONAL

    def run_kwargs(self) -> dict:
        # legs_per_side is a module constant in the shared engine, so it is applied by the
        # caller around the run rather than passed. See settle() in supervisor.
        return {"lookback_days": self.lookback_days, "hold_days": self.hold_budget_divisor,
                "state_hold": dict(self.state_hold) if self.state_hold else None,
                "idio_gate": self.idio_gate, "overlay": self.overlay,
                "overlay_mode": self.overlay_mode, "causal_volume": True}


TERCILES = {"terciles": [1.0 / 3.0, 2.0 / 3.0]}

REGISTRY: tuple[Candidate, ...] = (
    Candidate(
        name="L035_LEG_CONCENTRATION",
        lineage="M03-LINEAGE-035-LEG-CONCENTRATION",
        gross_fraction=0.50, warmup_days=BASE_WARMUP_DAYS, status="OPERATING",
        legs_per_side=8,
        note="Lineage-024 with legs_per_side 4->8 and the gross that change affords, 0.30->0.50. "
             "Risk-honest 7.49% against L024's 6.13%, a 22% improvement, at LOWER bootstrap p95 "
             "drawdown (8.64% against 8.89%) and higher Sharpe (1.367 against 1.222). Beats the "
             "incumbent in 4 of 4 rolling origins on return, Sharpe AND return per unit of "
             "realised drawdown, and walk-forward Sharpe improves in both halves. Same warmup as "
             "L024, so it is a strict upgrade with no delay cost.",
    ),
    Candidate(
        name="L024_HORIZON_RIDGE",
        lineage="M03-LINEAGE-024-HORIZON-RIDGE-STABLE-SIGNAL-FAST-REBALANCE",
        contract_sha256="0ba606fd37cfa2c89ff8c1e921e14f313cbf25afecee0c714f2bf957ad838e09",
        gross_fraction=0.30, warmup_days=BASE_WARMUP_DAYS, status="SHADOW_WARMING",
        note="the previous operating candidate, retained as the reference L035 must keep "
             "beating on forward data. Risk-honest 6.13%.",
    ),
    Candidate(
        name="L026_DISPERSION_GATE",
        lineage="M03-LINEAGE-026-IDIOSYNCRATIC-DISPERSION-GATE",
        gross_fraction=0.35, warmup_days=STATE_WARMUP_DAYS, status="SHADOW_WARMING",
        idio_gate=0.20,
        note="stands the book down in the bottom quintile of dispersion, where measured "
             "risk-adjusted edge is 0.002. Risk-honest 7.08% on TRAIN.",
    ),
    Candidate(
        name="L028_STATE_HOLD",
        lineage="M03-LINEAGE-028-STATE-DEPENDENT-HOLD-TURNOVER-BALANCED",
        contract_sha256=None,
        gross_fraction=0.40, warmup_days=STATE_WARMUP_DAYS, status="SHADOW_WARMING",
        state_hold={**TERCILES, "low": 0, "mid": 10, "high": 3},
        note="the standing research benchmark. Risk-honest gross 0.40 gives 9.24% on TRAIN "
             "with p95 bootstrap drawdown 9.01%. Becomes the operating candidate once "
             "281 days of post-seal history exist.",
    ),
    Candidate(
        name="L029_S1_DISPERSION_CONDITIONAL",
        lineage="M03-LINEAGE-029-DISPERSION-CONDITIONAL-VOLATILITY-OVERLAY",
        gross_fraction=0.30, warmup_days=STATE_WARMUP_DAYS, status="COMPETITOR_NO_PASS",
        state_hold={**TERCILES, "low": 0, "mid": 10, "high": 3},
        overlay_mode=rep.OVERLAY_SKIP_TOP_DISPERSION,
        note="CLOSED NO_PASS under its own predeclared contract: it improved risk-honest "
             "return to 10.25% and cut $1m adverse drawdown from 10.94% to 8.35%, but its "
             "early-window Sharpe fell 1.414 -> 1.103 and partial improvement was "
             "predeclared as failure. It is logged forward as a declared competitor so "
             "unconditioned forward data settles it instead of a choice of metric.",
    ),
)

BY_NAME = {c.name: c for c in REGISTRY}


def operating_candidate(history_days: int) -> Candidate:
    """The best candidate whose warmup is satisfied. Never a NO_PASS competitor."""
    eligible = [c for c in REGISTRY
                if c.status in ("OPERATING", "SHADOW_WARMING") and history_days >= c.warmup_days]
    if not eligible:
        raise RuntimeError(f"no candidate has its warmup satisfied at {history_days} days")
    order = {"L024_HORIZON_RIDGE": 0, "L035_LEG_CONCENTRATION": 1,
             "L026_DISPERSION_GATE": 2, "L028_STATE_HOLD": 3}
    return max(eligible, key=lambda c: order.get(c.name, -1))


def intent(panel: dict, candidate: Candidate, as_of: date, capital: float) -> dict:
    """The target book for `as_of`, from closes strictly before it.

    Quantities are deliberately NOT produced. The engine converts notional to quantity
    at the actual slice open, so the commitment is the set of symbols, sides and
    fractions of capital -- the part that is a prediction. Eligibility here also cannot
    include "today printed a bar", which the engine checks at execution time, so the
    intent is explicitly conditional on the named symbols printing.
    """
    close = panel["close"]
    days = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    cutoff = np.datetime64(as_of.isoformat())
    usable = int(np.searchsorted(days, cutoff))  # strictly before as_of
    if usable < candidate.warmup_days:
        return {"available": False, "history_days": usable,
                "warmup_days": candidate.warmup_days,
                "reason": f"needs {candidate.warmup_days} days of post-seal history, has {usable}"}

    sub = {k: (v[:usable] if isinstance(v, np.ndarray) and v.shape and v.shape[0] == close.shape[0]
               else v) for k, v in panel.items()}
    sub["day_ms"] = panel["day_ms"][:usable]

    last = usable - 1
    lb = candidate.lookback_days
    legs = candidate.legs_per_side
    with np.errstate(invalid="ignore", divide="ignore"):
        momentum = close[last] / close[last - lb] - 1.0

    liq = rep.liquidity_bound(sub)[last]
    liquidity_20d = np.nanmedian(panel["quote_volume"][usable - 20:usable], axis=0)
    eligible = (panel["membership"][last] & np.isfinite(momentum) & np.isfinite(liq)
                & np.isfinite(liquidity_20d) & (liquidity_20d > 0))
    idx = np.nonzero(eligible)[0]
    if idx.size < 2 * legs:
        return {"available": False, "history_days": usable,
                "reason": f"only {idx.size} eligible symbols, need {2 * legs}"}

    # Point-in-time universe: the most liquid still-listed names of the frozen panel.
    take = idx[np.argsort(liquidity_20d[idx])[::-1][:POINT_IN_TIME_UNIVERSE_SIZE]]
    order = take[np.argsort(momentum[take], kind="stable")]
    winners, losers = order[-legs:], order[:legs]

    vol = rep.market_volatility_series(sub)[last]
    state = None
    hold = candidate.hold_budget_divisor
    multiplier = rep.RISK_ON_MULTIPLIER
    flat_reason = None

    if candidate.needs_state:
        series = rep.idio_share_rank(sub)
        state = float(series[last]) if np.isfinite(series[last]) else None
        if candidate.state_hold is not None:
            lo, hi = candidate.state_hold["terciles"]
            if state is None:
                hold = 0
                flat_reason = "dispersion state undefined; fail closed to flat"
            else:
                hold = (candidate.state_hold["low"] if state < lo
                        else candidate.state_hold["mid"] if state < hi
                        else candidate.state_hold["high"])
                if hold == 0:
                    flat_reason = "bottom dispersion tercile: no measurable risk-adjusted edge"

    if candidate.overlay and not np.isfinite(vol):
        # Fail closed, exactly as the settlement replay now does. The engine's original
        # risk-off branch was guarded by isfinite, so an undefined volatility silently
        # meant full gross with the risk control inert. The intent path had the identical
        # defect and would have committed a full-size book while claiming risk-on.
        return {"available": False, "history_days": usable,
                "warmup_days": candidate.warmup_days,
                "reason": "market volatility undefined; the overlay fails closed rather than "
                          "committing a full-gross book with the risk control inert"}

    risk_off = bool(candidate.overlay and np.isfinite(vol) and vol > rep.RISK_THRESHOLD_ANNUAL_VOL)
    if risk_off and candidate.overlay_mode == rep.OVERLAY_SKIP_TOP_DISPERSION:
        risk_off = not (state is not None and state >= rep.OVERLAY_DISPERSION_BOUNDARY)
    if risk_off:
        multiplier = rep.RISK_OFF_MULTIPLIER
    if candidate.idio_gate is not None and state is not None and state < candidate.idio_gate:
        multiplier = 0.0
        flat_reason = "below the idiosyncratic dispersion gate"

    symbols = panel["symbols"]
    per_leg_fraction = (candidate.gross_fraction * multiplier
                        / (candidate.hold_budget_divisor * legs * 2)) if hold else 0.0
    lag = int((cutoff - days[last]).astype(int))
    return {
        "available": True,
        "candidate": candidate.name,
        "lineage": candidate.lineage,
        "contract_sha256": candidate.contract_sha256,
        "as_of_utc": as_of.isoformat(),
        "last_close_day": str(days[last]),
        # The candidate trades at 00:30 on the day after the close it reads, so steady
        # state is 1. Anything larger means the archive had not published yet and the
        # entry is a staler rule than the frozen candidate. Declared, not hidden.
        "signal_lag_days": lag,
        "matches_candidate_lag": lag == 1,
        "history_days": usable,
        "gross_fraction": candidate.gross_fraction,
        "gross_multiplier": float(multiplier),
        "market_volatility_annualized": float(vol) if np.isfinite(vol) else None,
        "risk_off": bool(risk_off),
        "dispersion_state_percentile": state,
        "state_window_days_available": usable,
        "chosen_hold_days": int(hold),
        "flat_reason": flat_reason,
        "long": [str(symbols[i]) for i in winners] if hold else [],
        "short": [str(symbols[i]) for i in losers] if hold else [],
        "weight_per_leg_fraction_of_capital": float(per_leg_fraction),
        "target_leg_notional": float(per_leg_fraction * capital),
        "liquidity_bound_notional": {str(symbols[i]): float(liq[i])
                                     for i in (list(winners) + list(losers))} if hold else {},
        "eligible_universe": int(take.size),
        # Eligible-names-per-day is the first-order driver of this book's economics, measured
        # after the fact rather than assumed: across 40 random attrition draws, retention
        # correlates +0.919 with it, and draws that fall below the 2 * legs floor retain 0.323
        # against 0.898 for draws that stay above it. So the headroom to that floor is a real
        # risk number and it is recorded on every intent instead of being inferred later.
        # See artifacts/results/m08_universe_composition_explained_and_a_retraction.md.
        "eligible_before_universe_cap": int(idx.size),
        "eligible_floor_required": int(2 * legs),
        "eligible_headroom_names": int(idx.size - 2 * legs),
        "riding_the_eligibility_floor": bool(idx.size - 2 * legs <= ELIGIBILITY_HEADROOM_WARNING),
        "conditional_on": "the named symbols printing a 00:30 UTC bar; the engine drops any "
                          "that do not and the gap policy exits any held name that goes stale",
    }
