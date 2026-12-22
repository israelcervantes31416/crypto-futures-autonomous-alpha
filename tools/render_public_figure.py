"""Draw the README figure from the values that the public examples compute.

    python tools/render_public_figure.py            write docs/assets/offline-examples.svg
    python tools/render_public_figure.py --check    compare without writing
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from examples import intrabar_ambiguity, portfolio_accounting  # noqa: E402

FIGURE = ROOT / "docs" / "assets" / "offline-examples.svg"
GAIN, LOSS, INK, MUTED, RULE = "#257de0", "#ec4647", "#191919", "#666666", "#c9ced6"


def text(x: float, y: float, value: str, *, size: int = 26, fill: str = INK,
         anchor: str = "start", weight: int = 400) -> str:
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{value}</text>')


def accounting_panel() -> list[str]:
    values = portfolio_accounting.summarize(portfolio_accounting.build_portfolio())
    rows = (
        ("Realized PnL", values["realized_pnl"]),
        ("Unrealized PnL", values["unrealized_pnl"]),
        ("Funding", values["funding"]),
        ("Fees", -values["fees"]),
    )
    change = values["equity"] - values["initial_collateral"]
    zero, scale = 300.0, 8.0
    out = [
        text(40, 62, "Where the change in equity comes from", size=32, weight=650),
        text(40, 100, "Two invented futures positions, in USDT", fill=MUTED),
    ]
    for index, (label, value) in enumerate(rows):
        y = 128 + index * 52
        width = max(abs(value) * scale, 2)
        left = zero if value >= 0 else zero - width
        out.append(text(40, y + 28, label))
        out.append(f'<rect x="{left:.2f}" y="{y}" width="{width:.2f}" height="38" rx="4" '
                   f'fill="{GAIN if value >= 0 else LOSS}"/>')
        out.append(text(760, y + 28, f"{value:+.2f}", anchor="end"))
    out.append(f'<path d="M{zero:g} 120V338" stroke="{MUTED}" stroke-width="2"/>')
    out.append(f'<path d="M40 350H760" stroke="{RULE}" stroke-width="2"/>')
    out.append(text(40, 386, "Change in equity", weight=650))
    out.append(text(760, 386, f"{change:+.2f}", anchor="end", weight=650))
    return out


def ambiguity_panel() -> list[str]:
    bar = next(row for row in intrabar_ambiguity.BARS
               if intrabar_ambiguity.evaluate(*row)["ambiguous"])
    result = intrabar_ambiguity.evaluate(*bar)
    side, bar_open, high, low = bar
    _, stop, target = intrabar_ambiguity.SIDES[side]
    top, unit = 560.0, 13.0

    def level(price: float) -> float:
        return top + (high - price) * unit

    out = [
        text(40, 470, "One bar, two possible stories", size=32, weight=650),
        text(40, 508, "The bar does not say which level came first", fill=MUTED),
        f'<path d="M150 {level(high):g}V{level(low):g}" stroke="{INK}" stroke-width="10" '
        'stroke-linecap="round"/>',
        f'<path d="M110 {level(bar_open):g}H150" stroke="{INK}" stroke-width="10" '
        'stroke-linecap="round"/>',
        text(96, level(bar_open) + 9, "open", fill=MUTED, anchor="end"),
    ]
    for name, price, pnl, color, note in (
        ("Target", target, result["other_pnl"], GAIN, "if it came first"),
        ("Stop", stop, result["pnl"], LOSS, "assumed by the engine"),
    ):
        y = level(price)
        out.append(f'<path d="M110 {y:g}H250" stroke="{color}" stroke-width="4" '
                   'stroke-dasharray="10 7"/>')
        out.append(f'<circle cx="150" cy="{y:g}" r="11" fill="{color}" stroke="#ffffff" '
                   'stroke-width="3"/>')
        out.append(text(270, y + 9, f"{name} {price:g}"))
        out.append(text(430, y + 9, note, fill=MUTED))
        out.append(text(760, y + 9, f"{pnl:+.0f}", anchor="end", weight=650))
    out.append(text(760, 508, "PnL per unit", fill=MUTED, anchor="end"))
    return out


def render() -> str:
    body = "\n  ".join([*accounting_panel(), *ambiguity_panel()])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 840" role="img" aria-labelledby="title description">
  <title id="title">Results of the two worked examples</title>
  <desc id="description">Top: bars split a change in equity into realized PnL, unrealized PnL, funding and fees. Bottom: a price bar reaches both a target and a stop, and the engine assumes the stop.</desc>
  <rect x="1" y="1" width="798" height="838" rx="16" fill="#ffffff" stroke="{RULE}" stroke-width="2"/>
  <g font-family="system-ui, -apple-system, 'Segoe UI', Arial, sans-serif">
  {body}
  </g>
</svg>
"""


def is_current(path: Path) -> bool:
    return path.is_file() and path.read_bytes() == render().encode("utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Draw the README figure from the examples.")
    parser.add_argument("path", nargs="?", type=Path, default=FIGURE)
    parser.add_argument("--check", action="store_true", help="compare without writing")
    args = parser.parse_args(argv)
    if args.check:
        current = is_current(args.path)
        print("figure is current" if current else "figure differs: run the command without --check")
        return 0 if current else 1
    args.path.write_bytes(render().encode("utf-8"))
    print(f"wrote {args.path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
