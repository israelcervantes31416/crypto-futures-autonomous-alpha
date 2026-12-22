"""Account for a two-asset futures portfolio, one event at a time.

Every number is invented. The example calls the accounting functions in
``alpha_engine.core``; it does not implement its own. Run it from the repository root:

    python -m examples.portfolio_accounting
"""

from __future__ import annotations

from alpha_engine.core import CostModel, ExecutionConfig, Portfolio

INITIAL_COLLATERAL = 10_000.0
COSTS = ExecutionConfig(fee_bps=5.0, half_spread_bps=4.0, slippage_bps=6.0)

# ("FILL", asset, signed quantity, reference price) or ("FUNDING", asset, mark, rate).
EVENTS = (
    ("FILL", "ALPHA", 40.0, 50.0),
    ("FILL", "BETA", -8.0, 250.0),
    ("FUNDING", "ALPHA", 51.0, 0.0002),
    ("FUNDING", "BETA", 248.0, 0.0002),
    ("FILL", "ALPHA", -15.0, 52.0),
)
CLOSING_MARKS = {"ALPHA": 53.0, "BETA": 255.0}


def build_portfolio() -> Portfolio:
    """Replay the events, mark the open positions and reconcile the ledger."""
    model = CostModel(COSTS)
    portfolio = Portfolio(INITIAL_COLLATERAL)
    for kind, asset, first, second in EVENTS:
        if kind == "FUNDING":
            portfolio.apply_funding(asset, mark=first, rate=second)
            continue
        fill = model.taker_fill(
            side=1 if first > 0 else -1, requested_quantity=first, reference_price=second
        )
        assert fill is not None
        portfolio.apply_fill(asset, fill)
    for asset, price in CLOSING_MARKS.items():
        portfolio.mark(asset, price)
    portfolio.reconcile()
    return portfolio


def summarize(portfolio: Portfolio) -> dict[str, float]:
    """Group the ledger into the parts of the equity identity, in USDT."""

    def total(name: str) -> float:
        return sum(row[name] for row in portfolio.ledger)

    return {
        "initial_collateral": portfolio.initial_collateral,
        "realized_pnl": total("realized_pnl"),
        "funding": total("funding"),
        "fees": total("fee"),
        "cash": portfolio.cash_balance,
        "unrealized_pnl": portfolio.unrealized_pnl,
        "equity": portfolio.equity,
        "spread_cost": total("spread_cost"),
        "slippage_cost": total("slippage_cost"),
    }


def main() -> None:
    portfolio = build_portfolio()
    summary = summarize(portfolio)
    print("Ledger (USDT)")
    print("event    asset  quantity     price  realized     fee  funding")
    for row in portfolio.ledger:
        print(
            f"{row['event_type']:<8} {row['instrument']:<5} {row['quantity']:+9.2f} "
            f"{row['price']:9.4f} {row['realized_pnl']:+9.4f} {row['fee']:7.4f} "
            f"{row['funding']:+8.4f}"
        )
    embedded = summary["spread_cost"] + summary["slippage_cost"]
    print()
    print("Equity (USDT)")
    for label, value in (
        ("initial collateral", f"{summary['initial_collateral']:.4f}"),
        ("realized PnL", f"{summary['realized_pnl']:+.4f}"),
        ("funding", f"{summary['funding']:+.4f}"),
        ("fees", f"{-summary['fees']:+.4f}"),
        ("cash", f"{summary['cash']:.4f}"),
        ("unrealized PnL", f"{summary['unrealized_pnl']:+.4f}"),
        ("equity", f"{summary['equity']:.4f}"),
    ):
        print(f"{label:<20}{value:>12}")
    print()
    print(f"Spread and slippage: {embedded:.4f}, already inside the fill prices")
    print("Ledger reconciliation: PASS")


if __name__ == "__main__":
    main()
