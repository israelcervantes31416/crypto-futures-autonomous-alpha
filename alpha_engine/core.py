"""Small event, execution, and accounting core.

The ledger is authoritative. Spread, slippage, and impact are embedded in fill
prices and retained only as diagnostic attribution. Fees, funding, and
liquidation costs are cash events.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite, sqrt
from typing import Any

BPS = 1e-4
EPS = 1e-12


@dataclass(frozen=True)
class ExecutionConfig:
    fee_bps: float = 0.0
    half_spread_bps: float = 0.0
    slippage_bps: float = 0.0
    impact_coefficient: float = 0.0
    participation_cap: float = 0.02
    latency_bars: int = 1

    def __post_init__(self) -> None:
        if self.latency_bars < 1:
            raise ValueError("latency_bars must be at least one posterior event")
        if not 0.0 < self.participation_cap <= 1.0:
            raise ValueError("participation_cap must be in (0, 1]")
        for value in (
            self.fee_bps,
            self.half_spread_bps,
            self.slippage_bps,
            self.impact_coefficient,
        ):
            if value < 0 or not isfinite(value):
                raise ValueError("cost inputs must be finite and non-negative")


@dataclass(frozen=True)
class FillResult:
    signed_quantity: float
    reference_price: float
    price: float
    executed_notional: float
    fee: float
    spread_cost: float
    slippage_cost: float
    impact_cost: float
    impact_bps: float
    participation: float
    liquidity_role: str = "TAKER"


class CostModel:
    def __init__(self, config: ExecutionConfig) -> None:
        self.config = config

    def max_fillable_quantity(
        self, requested_quantity: float, reference_price: float, known_quote_volume: float | None
    ) -> float:
        requested = abs(float(requested_quantity))
        if requested == 0:
            return 0.0
        if known_quote_volume is None:
            return requested
        if not isfinite(known_quote_volume) or known_quote_volume <= 0 or reference_price <= 0:
            return 0.0
        cap_quantity = self.config.participation_cap * known_quote_volume / reference_price
        return min(requested, cap_quantity)

    def impact_bps(
        self, quantity: float, reference_price: float, known_quote_volume: float | None
    ) -> tuple[float, float]:
        if self.config.impact_coefficient == 0:
            return 0.0, 0.0
        if known_quote_volume is None or known_quote_volume <= 0 or not isfinite(known_quote_volume):
            return 0.0, 0.0
        reference_notional = abs(quantity) * reference_price
        participation = min(1.0, max(0.0, reference_notional / known_quote_volume))
        return self.config.impact_coefficient * 10.0 * sqrt(participation), participation

    def taker_fill(
        self,
        *,
        side: int,
        requested_quantity: float,
        reference_price: float,
        known_quote_volume: float | None = None,
        enforce_capacity: bool = False,
        fee_bps: float | None = None,
    ) -> FillResult | None:
        if side not in (-1, 1):
            raise ValueError("side must be -1 or +1")
        if reference_price <= 0 or not isfinite(reference_price):
            raise ValueError("reference_price must be finite and positive")
        quantity = abs(float(requested_quantity))
        if enforce_capacity:
            quantity = self.max_fillable_quantity(quantity, reference_price, known_quote_volume)
        if quantity <= EPS:
            return None
        impact_bps, participation = self.impact_bps(
            quantity, reference_price, known_quote_volume
        )
        adverse_bps = (
            self.config.half_spread_bps + self.config.slippage_bps + impact_bps
        )
        price = reference_price * (1.0 + side * adverse_bps * BPS)
        executed_notional = quantity * price
        applied_fee_bps = self.config.fee_bps if fee_bps is None else fee_bps
        fee = executed_notional * applied_fee_bps * BPS
        reference_notional = quantity * reference_price
        return FillResult(
            signed_quantity=side * quantity,
            reference_price=reference_price,
            price=price,
            executed_notional=executed_notional,
            fee=fee,
            spread_cost=reference_notional * self.config.half_spread_bps * BPS,
            slippage_cost=reference_notional * self.config.slippage_bps * BPS,
            impact_cost=reference_notional * impact_bps * BPS,
            impact_bps=impact_bps,
            participation=participation,
        )


@dataclass
class Position:
    quantity: float = 0.0
    average_entry: float = 0.0

    def apply(self, signed_quantity: float, price: float) -> float:
        delta = float(signed_quantity)
        if abs(delta) <= EPS:
            return 0.0
        old_quantity = self.quantity
        if abs(old_quantity) <= EPS:
            self.quantity = delta
            self.average_entry = price
            return 0.0
        same_side = old_quantity * delta > 0
        if same_side:
            total = abs(old_quantity) + abs(delta)
            self.average_entry = (
                abs(old_quantity) * self.average_entry + abs(delta) * price
            ) / total
            self.quantity = old_quantity + delta
            return 0.0

        closed = min(abs(old_quantity), abs(delta))
        realized = closed * (price - self.average_entry) * (1.0 if old_quantity > 0 else -1.0)
        new_quantity = old_quantity + delta
        if abs(new_quantity) <= EPS:
            self.quantity = 0.0
            self.average_entry = 0.0
        elif old_quantity * new_quantity < 0:
            self.quantity = new_quantity
            self.average_entry = price
        else:
            self.quantity = new_quantity
        return realized

    def unrealized(self, mark: float) -> float:
        if abs(self.quantity) <= EPS:
            return 0.0
        return self.quantity * (mark - self.average_entry)


@dataclass
class Order:
    side: int
    quantity: float
    reduce_only: bool = False
    order_type: str = "MARKET"
    limit_price: float | None = None
    filled_quantity: float = 0.0
    status: str = "OPEN"

    @property
    def remaining_quantity(self) -> float:
        return max(0.0, self.quantity - self.filled_quantity)

    def apply_fill(self, quantity: float) -> None:
        if self.status not in {"OPEN", "PARTIALLY_FILLED"}:
            raise ValueError("cannot fill an inactive order")
        if quantity <= 0 or quantity > self.remaining_quantity + EPS:
            raise ValueError("invalid fill quantity")
        self.filled_quantity += quantity
        self.status = "FILLED" if self.remaining_quantity <= EPS else "PARTIALLY_FILLED"

    def cancel(self) -> None:
        if self.status not in {"OPEN", "PARTIALLY_FILLED"}:
            raise ValueError("cannot cancel inactive order")
        self.status = "CANCELLED"


@dataclass
class Portfolio:
    initial_collateral: float
    cash_balance: float = field(init=False)
    positions: dict[str, Position] = field(default_factory=dict)
    marks: dict[str, float] = field(default_factory=dict)
    ledger: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.cash_balance = float(self.initial_collateral)

    def position(self, instrument: str) -> Position:
        return self.positions.setdefault(instrument, Position())

    def apply_fill(
        self,
        instrument: str,
        fill: FillResult,
        *,
        event_type: str = "FILL",
        reason: str | None = None,
    ) -> float:
        position = self.position(instrument)
        realized = position.apply(fill.signed_quantity, fill.price)
        self.cash_balance += realized - fill.fee
        self.marks[instrument] = fill.price
        self.ledger.append(
            {
                "event_type": event_type,
                "instrument": instrument,
                "quantity": fill.signed_quantity,
                "price": fill.price,
                "notional": fill.executed_notional,
                "fee": fill.fee,
                "spread_cost": fill.spread_cost,
                "slippage_cost": fill.slippage_cost,
                "impact_cost": fill.impact_cost,
                "funding": 0.0,
                "liquidation_cost": 0.0,
                "realized_pnl": realized,
                "position_quantity": position.quantity,
                "average_entry": position.average_entry or None,
                "reason": reason,
            }
        )
        return realized

    def apply_direct_fill(
        self,
        instrument: str,
        *,
        signed_quantity: float,
        price: float,
        fee_rate: float = 0.0,
        liquidity_role: str = "TAKER",
        reason: str | None = None,
        event_type: str = "FILL",
    ) -> float:
        notional = abs(signed_quantity) * price
        fill = FillResult(
            signed_quantity=signed_quantity,
            reference_price=price,
            price=price,
            executed_notional=notional,
            fee=notional * fee_rate,
            spread_cost=0.0,
            slippage_cost=0.0,
            impact_cost=0.0,
            impact_bps=0.0,
            participation=0.0,
            liquidity_role=liquidity_role,
        )
        return self.apply_fill(instrument, fill, event_type=event_type, reason=reason)

    def apply_funding(self, instrument: str, *, mark: float, rate: float) -> float:
        position = self.position(instrument)
        cashflow = -position.quantity * mark * rate
        self.cash_balance += cashflow
        self.marks[instrument] = mark
        self.ledger.append(
            {
                "event_type": "FUNDING",
                "instrument": instrument,
                "quantity": 0.0,
                "price": mark,
                "notional": abs(position.quantity * mark),
                "fee": 0.0,
                "spread_cost": 0.0,
                "slippage_cost": 0.0,
                "impact_cost": 0.0,
                "funding": cashflow,
                "liquidation_cost": 0.0,
                "realized_pnl": 0.0,
                "position_quantity": position.quantity,
                "average_entry": position.average_entry or None,
                "reason": "FUNDING_SETTLEMENT",
            }
        )
        return cashflow

    def apply_liquidation_cost(self, instrument: str, amount: float) -> None:
        if amount < 0:
            raise ValueError("liquidation cost must be non-negative")
        self.cash_balance -= amount
        position = self.position(instrument)
        self.ledger.append(
            {
                "event_type": "LIQUIDATION_COST",
                "instrument": instrument,
                "quantity": 0.0,
                "price": None,
                "notional": 0.0,
                "fee": 0.0,
                "spread_cost": 0.0,
                "slippage_cost": 0.0,
                "impact_cost": 0.0,
                "funding": 0.0,
                "liquidation_cost": amount,
                "realized_pnl": 0.0,
                "position_quantity": position.quantity,
                "average_entry": position.average_entry or None,
                "reason": "LIQUIDATION",
            }
        )

    def mark(self, instrument: str, price: float) -> None:
        if price <= 0 or not isfinite(price):
            raise ValueError("mark must be finite and positive")
        self.marks[instrument] = price

    @property
    def unrealized_pnl(self) -> float:
        return sum(
            position.unrealized(self.marks.get(instrument, position.average_entry))
            for instrument, position in self.positions.items()
        )

    @property
    def equity(self) -> float:
        return self.cash_balance + self.unrealized_pnl

    def reconcile(self, tolerance: float = 1e-9) -> None:
        cash = self.initial_collateral
        for row in self.ledger:
            cash += (
                row.get("realized_pnl", 0.0)
                + row.get("funding", 0.0)
                - row.get("fee", 0.0)
                - row.get("liquidation_cost", 0.0)
            )
        if abs(cash - self.cash_balance) > tolerance:
            raise AssertionError(f"cash ledger mismatch: {cash} != {self.cash_balance}")
        for instrument, position in self.positions.items():
            ledger_quantity = sum(
                row.get("quantity", 0.0)
                for row in self.ledger
                if row.get("instrument") == instrument
            )
            if abs(ledger_quantity - position.quantity) > tolerance:
                raise AssertionError(
                    f"position ledger mismatch {instrument}: {ledger_quantity} != {position.quantity}"
                )


def eligible_posterior_index(observation_index: int, latency_bars: int) -> int:
    if latency_bars < 1:
        raise ValueError("latency must select a posterior event")
    return observation_index + latency_bars


def resolve_intrabar_barrier(
    *,
    position_side: int,
    bar_open: float,
    bar_high: float,
    bar_low: float,
    stop_price: float | None,
    take_profit_price: float | None,
) -> tuple[str | None, float | None]:
    if position_side not in (-1, 1):
        raise ValueError("position_side must be -1 or +1")
    if position_side > 0:
        stop_hit = stop_price is not None and bar_low <= stop_price
        take_hit = take_profit_price is not None and bar_high >= take_profit_price
        if stop_hit:
            return "STOP", min(bar_open, float(stop_price))
        if take_hit:
            return "TAKE_PROFIT", max(bar_open, float(take_profit_price))
    else:
        stop_hit = stop_price is not None and bar_high >= stop_price
        take_hit = take_profit_price is not None and bar_low <= take_profit_price
        if stop_hit:
            return "STOP", max(bar_open, float(stop_price))
        if take_hit:
            return "TAKE_PROFIT", min(bar_open, float(take_profit_price))
    return None, None
