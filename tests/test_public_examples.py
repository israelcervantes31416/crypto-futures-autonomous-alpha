"""The public examples give the values obtained by hand from their inputs.

The expected figures are computed here with ``Decimal`` from the published inputs, without
calling ``alpha_engine``, so an error in the engine cannot confirm itself.
"""

from __future__ import annotations

import contextlib
import io
import os
import socket
import sys
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alpha_engine.core import resolve_intrabar_barrier  # noqa: E402
from examples import intrabar_ambiguity, portfolio_accounting  # noqa: E402


class PortfolioAccountingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.portfolio = portfolio_accounting.build_portfolio()
        self.summary = portfolio_accounting.summarize(self.portfolio)

    def assertAmount(self, name: str, expected: D) -> None:
        self.assertAlmostEqual(self.summary[name], float(expected), places=9, msg=name)

    def test_equity_matches_an_independent_calculation(self) -> None:
        adverse = D("0.0004") + D("0.0006")
        fee_rate = D("0.0005")
        alpha_entry = D(50) * (1 + adverse)
        beta_entry = D(250) * (1 - adverse)
        alpha_exit = D(52) * (1 - adverse)

        realized = 15 * (alpha_exit - alpha_entry)
        # A long pays a positive funding rate and a short receives it.
        funding = -40 * D(51) * D("0.0002") + 8 * D(248) * D("0.0002")
        fees = fee_rate * (40 * alpha_entry + 8 * beta_entry + 15 * alpha_exit)
        cash = 10_000 + realized + funding - fees
        unrealized = 25 * (53 - alpha_entry) - 8 * (255 - beta_entry)

        self.assertAmount("realized_pnl", realized)
        self.assertAmount("funding", funding)
        self.assertAmount("fees", fees)
        self.assertAmount("cash", cash)
        self.assertAmount("unrealized_pnl", unrealized)
        self.assertAmount("equity", cash + unrealized)

    def test_embedded_costs_explain_the_gap_to_reference_prices_once(self) -> None:
        turnover = D(40 * 50 + 8 * 250 + 15 * 52)
        self.assertAmount("spread_cost", turnover * D("0.0004"))
        self.assertAmount("slippage_cost", turnover * D("0.0006"))
        at_reference = 15 * (52 - 50) + 25 * (53 - 50) - 8 * (255 - 250)
        rebuilt = (
            self.summary["initial_collateral"]
            + at_reference
            + self.summary["funding"]
            - self.summary["fees"]
            - self.summary["spread_cost"]
            - self.summary["slippage_cost"]
        )
        self.assertAlmostEqual(rebuilt, self.summary["equity"], places=9)

    def test_reconciliation_rejects_an_altered_ledger(self) -> None:
        for field, message in (("fee", "cash ledger"), ("quantity", "position ledger")):
            with self.subTest(field=field):
                portfolio = portfolio_accounting.build_portfolio()
                portfolio.ledger[0][field] += 0.01
                with self.assertRaisesRegex(AssertionError, message):
                    portfolio.reconcile()


class IntrabarAmbiguityTests(unittest.TestCase):
    def test_each_bar_has_the_expected_outcome(self) -> None:
        expected = [
            (None, None, None, False, None),
            ("TAKE_PROFIT", 110, 10, False, None),
            ("STOP", 95, -5, True, 10),
            ("STOP", 92, -8, False, None),
            ("TAKE_PROFIT", 113, 13, False, None),
            (None, None, None, False, None),
            ("TAKE_PROFIT", 90, 10, False, None),
            ("STOP", 105, -5, True, 10),
            ("STOP", 108, -8, False, None),
            ("TAKE_PROFIT", 87, 13, False, None),
        ]
        results = [intrabar_ambiguity.evaluate(*bar) for bar in intrabar_ambiguity.BARS]
        fields = ("outcome", "exit", "pnl", "ambiguous", "other_pnl")
        self.assertEqual([tuple(row[name] for name in fields) for row in results], expected)

    def test_touching_a_level_exactly_counts(self) -> None:
        for low, high, expected in (
            (95, 109, ("STOP", 95)),
            (96, 110, ("TAKE_PROFIT", 110)),
            (96, 109, (None, None)),
        ):
            with self.subTest(low=low, high=high):
                self.assertEqual(self.resolve(100, high, low), expected)

    def test_the_stop_wins_even_when_the_bar_opens_beyond_the_target(self) -> None:
        """Documented policy: stricter than reality, because the target was reachable first."""
        self.assertEqual(self.resolve(113, 115, 94), ("STOP", 95))

    @staticmethod
    def resolve(bar_open: float, high: float, low: float):
        return resolve_intrabar_barrier(
            position_side=1,
            bar_open=bar_open,
            bar_high=high,
            bar_low=low,
            stop_price=95,
            take_profit_price=110,
        )


class IsolationTests(unittest.TestCase):
    def test_examples_use_no_network_environment_or_files(self) -> None:
        def refuse(*args: object, **kwargs: object) -> None:
            raise AssertionError(f"unexpected access: {args!r}")

        for example in (portfolio_accounting, intrabar_ambiguity):
            with self.subTest(example=example.__name__):
                outputs = []
                for _ in range(2):
                    output = io.StringIO()
                    with (
                        contextlib.redirect_stdout(output),
                        mock.patch.object(socket, "socket", refuse),
                        mock.patch.object(os, "getenv", refuse),
                        mock.patch("builtins.open", refuse),
                        mock.patch.object(io, "open", refuse),
                    ):
                        example.main()
                    outputs.append(output.getvalue())
                self.assertEqual(outputs[0], outputs[1])
                self.assertTrue(outputs[0].isascii())


if __name__ == "__main__":
    unittest.main()
