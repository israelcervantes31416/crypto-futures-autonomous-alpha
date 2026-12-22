"""Show what a single price bar can and cannot say about a stop and a target.

A bar records its open, high and low, but not the order in which the high and the low
happened. When both exit levels lie inside the bar, ``alpha_engine.core`` assumes that the
stop came first. The bars are invented. Run it from the repository root:

    python -m examples.intrabar_ambiguity
"""

from __future__ import annotations

from alpha_engine.core import resolve_intrabar_barrier

ENTRY = 100.0
SIDES = {"LONG": (1, 95.0, 110.0), "SHORT": (-1, 105.0, 90.0)}  # sign, stop, target

# (side, open, high, low)
BARS = (
    ("LONG", 100.0, 104.0, 97.0),
    ("LONG", 100.0, 112.0, 98.0),
    ("LONG", 100.0, 112.0, 94.0),
    ("LONG", 92.0, 96.0, 90.0),
    ("LONG", 113.0, 115.0, 111.0),
    ("SHORT", 100.0, 103.0, 96.0),
    ("SHORT", 100.0, 102.0, 88.0),
    ("SHORT", 100.0, 106.0, 88.0),
    ("SHORT", 108.0, 110.0, 104.0),
    ("SHORT", 87.0, 89.0, 85.0),
)


def evaluate(side: str, bar_open: float, high: float, low: float) -> dict[str, object]:
    """Resolve one bar three times: with both levels, only the stop, and only the target."""
    sign, stop, target = SIDES[side]

    def resolve(stop_price: float | None, target_price: float | None):
        return resolve_intrabar_barrier(
            position_side=sign,
            bar_open=bar_open,
            bar_high=high,
            bar_low=low,
            stop_price=stop_price,
            take_profit_price=target_price,
        )

    outcome, price = resolve(stop, target)
    stop_only = resolve(stop, None)[1]
    target_only = resolve(None, target)[1]
    ambiguous = stop_only is not None and target_only is not None
    return {
        "side": side,
        "bar": (bar_open, high, low),
        "outcome": outcome,
        "exit": price,
        "pnl": None if price is None else sign * (price - ENTRY),
        "ambiguous": ambiguous,
        "other_pnl": sign * (target_only - ENTRY) if ambiguous else None,
    }


def main() -> None:
    results = [evaluate(*bar) for bar in BARS]
    print("Entry 100. LONG: stop 95, target 110. SHORT: stop 105, target 90.")
    print()
    print("side   open  high  low  result        exit  PnL/unit")
    for result in results:
        bar_open, high, low = result["bar"]
        line = f"{result['side']:<5} {bar_open:5.0f} {high:5.0f} {low:4.0f}  "
        if result["outcome"] is None:
            line += "still open       -         -"
        else:
            line += f"{result['outcome']:<11} {result['exit']:6.0f} {result['pnl']:+9.0f}"
        print(line + ("  ambiguous" if result["ambiguous"] else ""))
    print()
    for result in results:
        if result["ambiguous"]:
            print(
                f"{result['side']}: the ambiguous bar counts as {result['pnl']:+.0f}. "
                f"If the target came first, it would be {result['other_pnl']:+.0f}."
            )


if __name__ == "__main__":
    main()
