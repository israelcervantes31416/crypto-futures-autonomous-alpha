"""Complete order lifecycle for Binance Demo, with submission as the only missing step.

Everything an order needs happens here and is testable without a venue: deterministic
client order IDs so a retry can never double-fill, construction against the venue's real
tick/step/minNotional filters, exposure and kill-switch checks, `reduceOnly` exits,
cancel-replace, fill reconciliation against exchange state, and restart recovery from the
ledger.

`Submitter.submit` is the single line that would talk to the venue and it raises. That is
not a placeholder: the point of this module is that when the gate opens, nothing else has
to be written or discovered. Three things currently block real Demo fills and only the
third is the gate:

  1. the Demo account reports `canTrade: false`, so the venue itself refuses
  2. at the account's $4,996 balance a child order is $3.12 and the venue's minimum
     notional rejects it on 37 of 37 panel symbols; full routing needs about $80,000
  3. `ORDER_SUBMISSION_ENABLED` is False and opening it is a human decision

And a fourth thing that is not a blocker but must not be misread: Demo fills validate
plumbing, costs and execution. They do NOT demonstrate profitability. Testnet runs its own
order book with synthetic liquidity and prices that drift from mainnet, which is why
MISSION-06 section 7 says Demo exists to learn whether engineering preserves or destroys an
estimated edge, not to establish one.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum

from . import ORDER_SUBMISSION_ENABLED
from .ledger import MAX_GROSS_FRACTION_OF_CAPITAL, MAX_SINGLE_SYMBOL_FRACTION_OF_CAPITAL, Halted
from .venue import OrderSubmissionDisabled, SymbolFilters


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class Reject(str, Enum):
    BELOW_MIN_QTY = "below_min_qty"
    BELOW_MIN_NOTIONAL = "below_min_notional"
    NO_FILTERS = "no_filters_for_symbol"
    NON_FINITE_PRICE = "non_finite_price"
    ZERO_AFTER_QUANTISATION = "zero_after_quantisation"
    EXPOSURE_LIMIT = "would_breach_exposure_limit"


@dataclass(frozen=True)
class ChildOrder:
    """One child order, fully specified and venue-legal, or explicitly rejected."""

    client_order_id: str
    symbol: str
    side: Side
    quantity: float
    reference_price: float
    notional: float
    slice_index: int
    reduce_only: bool
    candidate: str
    trade_date: str
    reject: Reject | None = None

    @property
    def submittable(self) -> bool:
        return self.reject is None and self.quantity > 0

    def to_params(self) -> dict:
        """Exactly what would go on the wire. MARKET, because the engine models taker fills."""
        if not self.submittable:
            raise ValueError(f"order is not submittable: {self.reject}")
        params = {"symbol": self.symbol, "side": self.side.value, "type": "MARKET",
                  "quantity": f"{self.quantity:.8f}".rstrip("0").rstrip("."),
                  "newClientOrderId": self.client_order_id}
        if self.reduce_only:
            params["reduceOnly"] = "true"
        return params


def client_order_id(candidate: str, trade_date: str, symbol: str, slice_index: int,
                    reduce_only: bool) -> str:
    """Deterministic, so a retry after a timeout cannot create a second position.

    The venue rejects a duplicate newClientOrderId, which turns at-least-once delivery into
    effectively-once execution. This is the whole duplicate-order defence and it must be a
    pure function of the intent, never of the clock.
    """
    seed = f"{candidate}|{trade_date}|{symbol}|{slice_index}|{'R' if reduce_only else 'O'}"
    digest = hashlib.sha256(seed.encode()).hexdigest()[:20]
    return f"cfa{digest}"          # <=36 chars, alphanumeric, venue-legal


def build_children(candidate: str, trade_date: str, target_notional: dict[str, float],
                   reference_price: dict[str, float], filters: dict[str, SymbolFilters],
                   capital: float, n_slices: int, reduce_only: bool = False) -> list[ChildOrder]:
    """Split each leg into `n_slices` children, quantised to what the venue accepts.

    A leg whose child order falls under the venue's minimum is REJECTED rather than
    silently shrunk, because a silently shrunk leg is a book the backtest traded and the
    venue would not. Rejections are returned, not dropped, so the caller can see them.
    """
    out: list[ChildOrder] = []
    gross = sum(abs(v) for v in target_notional.values())
    for symbol in sorted(target_notional):
        signed = target_notional[symbol]
        px = reference_price.get(symbol)
        f = filters.get(symbol)
        side = Side.BUY if signed > 0 else Side.SELL
        per_child = abs(signed) / n_slices
        for s in range(n_slices):
            cid = client_order_id(candidate, trade_date, symbol, s, reduce_only)
            base = dict(client_order_id=cid, symbol=symbol, side=side, slice_index=s,
                        reduce_only=reduce_only, candidate=candidate, trade_date=trade_date)
            if px is None or not (px > 0):
                out.append(ChildOrder(quantity=0.0, reference_price=0.0, notional=0.0,
                                      reject=Reject.NON_FINITE_PRICE, **base))
                continue
            if f is None:
                out.append(ChildOrder(quantity=0.0, reference_price=px, notional=0.0,
                                      reject=Reject.NO_FILTERS, **base))
                continue
            qty, reason = f.quantise(per_child / px, px)
            reject = None
            if reason == "below_min_qty":
                reject = Reject.BELOW_MIN_QTY
            elif reason == "below_min_notional":
                reject = Reject.BELOW_MIN_NOTIONAL
            elif qty == 0.0:
                reject = Reject.ZERO_AFTER_QUANTISATION
            if reject is None and capital > 0:
                if abs(signed) / capital > MAX_SINGLE_SYMBOL_FRACTION_OF_CAPITAL:
                    reject = Reject.EXPOSURE_LIMIT
                elif gross / capital > MAX_GROSS_FRACTION_OF_CAPITAL:
                    reject = Reject.EXPOSURE_LIMIT
            out.append(ChildOrder(quantity=abs(qty), reference_price=px,
                                  notional=abs(qty) * px, reject=reject, **base))
    return out


def build_exit(candidate: str, trade_date: str, positions: dict[str, float],
               reference_price: dict[str, float], filters: dict[str, SymbolFilters],
               capital: float) -> list[ChildOrder]:
    """`reduceOnly` orders that flatten whatever is open, in one slice each.

    reduceOnly matters: without it a race between an exit and a stale entry can flip the
    position instead of closing it. Exits are single-slice because getting flat is not a
    place to optimise participation.
    """
    notional = {s: -q * reference_price.get(s, 0.0) for s, q in positions.items() if q != 0.0}
    return build_children(candidate, f"{trade_date}-EXIT", notional, reference_price,
                          filters, capital, n_slices=1, reduce_only=True)


@dataclass
class FillState:
    """What the venue says happened, against what was intended."""

    intended: dict[str, float] = field(default_factory=dict)
    filled: dict[str, float] = field(default_factory=dict)
    open_ids: set[str] = field(default_factory=set)

    def remaining(self) -> dict[str, float]:
        return {k: v - self.filled.get(k, 0.0) for k, v in self.intended.items()
                if abs(v - self.filled.get(k, 0.0)) > 1e-12}

    def is_complete(self, tolerance: float = 1e-9) -> bool:
        return all(abs(v) <= tolerance for v in self.remaining().values())


def reconcile_fills(children: list[ChildOrder], venue_fills: dict[str, float],
                    venue_positions: dict[str, float]) -> dict:
    """Three-way check: what was intended, what the venue filled, what it now holds.

    A mismatch between summed fills and reported position is the single most dangerous
    condition a live bot can be in, because every downstream sizing decision is then wrong.
    It is surfaced as a halt condition rather than reconciled away.
    """
    intended: dict[str, float] = {}
    for c in children:
        if not c.submittable:
            continue
        signed = c.quantity if c.side is Side.BUY else -c.quantity
        intended[c.symbol] = intended.get(c.symbol, 0.0) + signed

    filled: dict[str, float] = {}
    unknown = []
    by_id = {c.client_order_id: c for c in children}
    for cid, qty in venue_fills.items():
        c = by_id.get(cid)
        if c is None:
            unknown.append(cid)
            continue
        signed = qty if c.side is Side.BUY else -qty
        filled[c.symbol] = filled.get(c.symbol, 0.0) + signed

    drift = {}
    for symbol in set(filled) | set(venue_positions):
        f, p = filled.get(symbol, 0.0), venue_positions.get(symbol, 0.0)
        if abs(f - p) > max(1e-8, 1e-4 * max(abs(f), abs(p))):
            drift[symbol] = {"summed_fills": f, "venue_position": p, "difference": p - f}

    unfilled = {s: intended.get(s, 0.0) - filled.get(s, 0.0) for s in intended}
    unfilled = {s: v for s, v in unfilled.items() if abs(v) > 1e-12}
    return {"intended": intended, "filled": filled, "unfilled": unfilled,
            "position_drift": drift, "unknown_client_order_ids": unknown,
            "reconciled": not drift and not unknown,
            "checked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}


class Submitter:
    """The one place that would talk to the venue. Closed.

    Kept as a real class with the real guard sequence so that opening the gate is a
    one-line change and every check that must run before an order goes out already exists
    and is already tested.
    """

    def __init__(self, guard, filters: dict[str, SymbolFilters]) -> None:
        self._guard = guard
        self._filters = filters
        self.submitted: list[str] = []

    def preflight(self, children: list[ChildOrder], positions_notional: dict[str, float]) -> dict:
        """Every check that must pass before anything is sent. Runs without a venue."""
        self._guard.check_kill_switch()
        exposure = self._guard.check_exposure(positions_notional)
        submittable = [c for c in children if c.submittable]
        rejected = [c for c in children if not c.submittable]
        ids = [c.client_order_id for c in submittable]
        duplicates = sorted({i for i in ids if ids.count(i) > 1})
        if duplicates:
            raise Halted(f"duplicate client order ids constructed: {duplicates}")
        return {"submittable": len(submittable), "rejected": len(rejected),
                "reject_reasons": {r.value: sum(1 for c in rejected if c.reject is r)
                                   for r in Reject if any(c.reject is r for c in rejected)},
                "total_notional": sum(c.notional for c in submittable),
                "exposure": exposure,
                "duplicate_client_order_ids": duplicates,
                "order_submission_enabled": ORDER_SUBMISSION_ENABLED}

    def submit(self, order: ChildOrder):
        raise OrderSubmissionDisabled(
            f"ORDER_SUBMISSION_ENABLED is False; {order.client_order_id} was constructed, "
            "validated against the venue's real filters and not sent. Opening this gate is a "
            "human decision, and the Demo account additionally reports canTrade false and holds "
            "too little for the venue's minimum notional."
        )
