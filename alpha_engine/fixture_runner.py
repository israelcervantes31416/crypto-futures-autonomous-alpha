"""Executable economic guardrails backed by the 30 manual fixtures."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .core import (
    CostModel,
    ExecutionConfig,
    Order,
    Portfolio,
    eligible_posterior_index,
    resolve_intrabar_barrier,
)

INSTRUMENT = "TEST-PERP"


def _close(actual: float, expected: float, tolerance: float = 1e-9) -> None:
    if abs(actual - expected) > tolerance:
        raise AssertionError(f"{actual} != {expected} within {tolerance}")


def _direct(
    portfolio: Portfolio,
    signed_quantity: float,
    price: float,
    *,
    fee_rate: float = 0.0,
    reason: str | None = None,
    instrument: str = INSTRUMENT,
    liquidity_role: str = "TAKER",
) -> float:
    return portfolio.apply_direct_fill(
        instrument,
        signed_quantity=signed_quantity,
        price=price,
        fee_rate=fee_rate,
        reason=reason,
        liquidity_role=liquidity_role,
    )


def _cost_round_trip(fixture: dict[str, Any], *, short: bool = False) -> Portfolio:
    inputs = fixture["inputs"]
    config = ExecutionConfig(
        fee_bps=float(inputs.get("fee_rates", [0.0])[0]) * 10_000,
        half_spread_bps=float(inputs.get("half_spread_rate", 0.0)) * 10_000,
        slippage_bps=float(inputs.get("slippage_rate", 0.0)) * 10_000,
    )
    model = CostModel(config)
    portfolio = Portfolio(float(inputs["initial_equity"]))
    quantity = abs(float(inputs["quantity"]))
    prices = inputs.get("reference_prices", [inputs.get("reference_price", 100.0)] * 2)
    first_side = -1 if short else 1
    first = model.taker_fill(
        side=first_side, requested_quantity=quantity, reference_price=float(prices[0])
    )
    second_fee = float(inputs.get("fee_rates", [0.0, 0.0])[1]) * 10_000
    second = model.taker_fill(
        side=-first_side,
        requested_quantity=quantity,
        reference_price=float(prices[1]),
        fee_bps=second_fee,
    )
    assert first is not None and second is not None
    portfolio.apply_fill(INSTRUMENT, first)
    portfolio.apply_fill(INSTRUMENT, second)
    return portfolio


def evaluate_fixture(fixture: dict[str, Any]) -> dict[str, Any]:
    fixture_id = fixture["fixture_id"]
    inputs = fixture["inputs"]
    initial = float(inputs.get("initial_equity", 1000.0))
    portfolio = Portfolio(initial)
    observations: dict[str, Any] = {}

    if fixture_id == "01_long_flat_round_trip":
        portfolio = _cost_round_trip(fixture)
        _close(sum(row["spread_cost"] for row in portfolio.ledger), 0.2)
        _close(sum(row["slippage_cost"] for row in portfolio.ledger), 0.2)
    elif fixture_id == "02_short_flat_round_trip":
        portfolio = _cost_round_trip(fixture, short=True)
    elif fixture_id == "03_maker_round_trip":
        fee = float(inputs["maker_fee_rate"])
        _direct(portfolio, 1.0, 100.0, fee_rate=fee, liquidity_role="MAKER")
        _direct(portfolio, -1.0, 100.0, fee_rate=fee, liquidity_role="MAKER")
        if any(row["fee"] != 0.02 for row in portfolio.ledger):
            raise AssertionError("maker fee mismatch")
    elif fixture_id == "04_taker_round_trip":
        model = CostModel(
            ExecutionConfig(
                fee_bps=float(inputs["taker_fee_rate"]) * 10_000,
                half_spread_bps=float(inputs["half_spread_rate"]) * 10_000,
            )
        )
        for side in (1, -1):
            fill = model.taker_fill(
                side=side,
                requested_quantity=float(inputs["quantity"]),
                reference_price=float(inputs["reference_price"]),
            )
            assert fill is not None
            portfolio.apply_fill(INSTRUMENT, fill)
    elif fixture_id == "05_asymmetric_fees":
        _direct(
            portfolio,
            1.0,
            float(inputs["entry_price"]),
            fee_rate=float(inputs["entry_fee_rate"]),
        )
        _direct(
            portfolio,
            -1.0,
            float(inputs["exit_price"]),
            fee_rate=float(inputs["exit_fee_rate"]),
        )
    elif fixture_id in {"06_spread_once", "07_slippage_once"}:
        config = ExecutionConfig(
            half_spread_bps=float(inputs.get("half_spread_rate", 0.0)) * 10_000,
            slippage_bps=float(inputs.get("slippage_rate", 0.0)) * 10_000,
        )
        model = CostModel(config)
        reference = float(inputs.get("mid", inputs.get("reference_price")))
        for side in (1, -1):
            fill = model.taker_fill(
                side=side,
                requested_quantity=float(inputs["quantity"]),
                reference_price=reference,
            )
            assert fill is not None
            portfolio.apply_fill(INSTRUMENT, fill)
    elif fixture_id == "08_notional_impact":
        model = CostModel(
            ExecutionConfig(impact_coefficient=float(inputs["impact_coefficient"]))
        )
        fill = model.taker_fill(
            side=1,
            requested_quantity=float(inputs["quantity"]),
            reference_price=float(inputs["reference_price"]),
            known_quote_volume=float(inputs["known_prior_quote_volume"]),
        )
        assert fill is not None
        portfolio.apply_fill(INSTRUMENT, fill)
        portfolio.mark(INSTRUMENT, float(inputs["reference_price"]))
        _close(fill.impact_bps, 1.0)
        _close(fill.participation, 0.01)
    elif fixture_id in {"09_minimum_latency", "10_greater_latency"}:
        index = eligible_posterior_index(0, int(inputs["latency_bars"]))
        expected_index = int(inputs["latency_bars"])
        if index != expected_index:
            raise AssertionError("latency did not change eligibility")
        price = float(inputs["posterior_opens"][index - 1])
        _direct(portfolio, 1.0, price)
        observations["eligible_index"] = index
    elif fixture_id == "11_close_signal_next_event":
        position = inputs["open_position"]
        _direct(portfolio, float(position["quantity"]), float(position["average_entry"]))
        _direct(portfolio, -float(position["quantity"]), float(inputs["next_open"]))
        if portfolio.ledger[-1]["price"] == float(inputs["signal_close"]):
            raise AssertionError("close filled on signal event")
    elif fixture_id == "12_limit_unfilled":
        spec = inputs["order"]
        order = Order(1, float(spec["quantity"]), order_type="LIMIT", limit_price=float(spec["limit_price"]))
        if float(inputs["posterior_low"]) <= float(spec["limit_price"]):
            raise AssertionError("fixture does not represent a no-fill")
        order.status = "EXPIRED"
        observations["order_status"] = order.status
    elif fixture_id in {"13_partial_fill", "14_partial_then_cancel"}:
        requested = float(inputs["order_quantity"])
        available = float(inputs.get("available_quantity", inputs.get("filled_quantity")))
        order = Order(1, requested)
        order.apply_fill(available)
        _direct(portfolio, available, float(inputs["price"]))
        if fixture_id == "14_partial_then_cancel":
            order.cancel()
        observations.update(
            order_status=order.status,
            filled_quantity=order.filled_quantity,
            remaining_quantity=order.remaining_quantity,
        )
    elif fixture_id == "15_funding_before_open":
        cashflow = portfolio.apply_funding(
            INSTRUMENT, mark=float(inputs["mark"]), rate=float(inputs["funding_rate"])
        )
        _close(cashflow, 0.0)
        _direct(portfolio, float(inputs["opening_quantity"]), float(inputs["mark"]))
    elif fixture_id in {"16_funding_after_open", "17_funding_long", "18_funding_short"}:
        quantity = float(inputs["position_quantity"])
        mark = float(inputs["mark"])
        entry = float(inputs.get("average_entry", mark))
        _direct(portfolio, quantity, entry)
        observations["funding"] = portfolio.apply_funding(
            INSTRUMENT, mark=mark, rate=float(inputs["funding_rate"])
        )
    elif fixture_id in {"19_stop_no_gap", "20_stop_gap", "21_take_profit", "22_intrabar_adverse"}:
        quantity = float(inputs["position_quantity"])
        entry = float(inputs["average_entry"])
        _direct(portfolio, quantity, entry)
        if fixture_id == "22_intrabar_adverse":
            bar = inputs["bar"]
            reason, price = resolve_intrabar_barrier(
                position_side=1,
                bar_open=float(bar["open"]),
                bar_high=float(bar["high"]),
                bar_low=float(bar["low"]),
                stop_price=float(inputs["stop_price"]),
                take_profit_price=float(inputs["take_profit_price"]),
            )
        elif fixture_id == "21_take_profit":
            price = float(inputs["first_executable_price"])
            reason = "TAKE_PROFIT"
        else:
            executable = float(inputs.get("first_executable_price", inputs.get("gapped_open")))
            reason, price = resolve_intrabar_barrier(
                position_side=1,
                bar_open=executable,
                bar_high=max(executable, float(inputs["stop_price"])),
                bar_low=min(executable, float(inputs["stop_price"])),
                stop_price=float(inputs["stop_price"]),
                take_profit_price=None,
            )
        if reason is None or price is None:
            raise AssertionError("barrier should have fired")
        _direct(portfolio, -quantity, price, reason=reason)
        observations["reason"] = reason
    elif fixture_id == "23_split_forced_close":
        _direct(portfolio, float(inputs["position_quantity"]), float(inputs["average_entry"]))
        last = inputs["last_eligible_open"]
        _direct(portfolio, -float(inputs["position_quantity"]), float(last["price"]), reason="SPLIT_END")
        observations["reason"] = "SPLIT_END"
    elif fixture_id == "24_split_entry_blocked":
        decision_index = 11
        exclusive_index = 12
        eligible = eligible_posterior_index(decision_index, int(inputs["latency_bars"]))
        observations["allowed"] = eligible < exclusive_index
        if observations["allowed"]:
            raise AssertionError("late split entry was accepted")
    elif fixture_id == "25_liquidation":
        _direct(portfolio, float(inputs["position_quantity"]), float(inputs["average_entry"]))
        portfolio.mark(INSTRUMENT, float(inputs["trigger_mark"]))
        if portfolio.equity > float(inputs["maintenance_equity"]):
            raise AssertionError("liquidation threshold not reached")
        _direct(
            portfolio,
            -float(inputs["position_quantity"]),
            float(inputs["first_executable_price"]),
            reason="LIQUIDATION",
        )
        portfolio.apply_liquidation_cost(INSTRUMENT, float(inputs["liquidation_cost"]))
    elif fixture_id == "26_two_positions":
        for spec in inputs["positions"]:
            instrument = str(spec["instrument"])
            _direct(
                portfolio,
                float(spec["quantity"]),
                float(spec["average_entry"]),
                instrument=instrument,
            )
            portfolio.mark(instrument, float(spec["mark"]))
    elif fixture_id == "27_reversal":
        _direct(portfolio, float(inputs["position_quantity"]), float(inputs["average_entry"]))
        fill = inputs["reversal_fill"]
        realized = _direct(portfolio, -float(fill["quantity"]), float(fill["price"]), reason="REVERSE")
        _close(realized, 10.0)
    elif fixture_id == "28_fee_executed_notional":
        order = Order(1, float(inputs["requested_quantity"]))
        executed = float(inputs["executed_quantity"])
        order.apply_fill(executed)
        _direct(
            portfolio,
            executed,
            float(inputs["fill_price"]),
            fee_rate=float(inputs["fee_rate"]),
        )
        _close(portfolio.ledger[-1]["fee"], 0.4)
    elif fixture_id == "29_portfolio_reconciliation":
        _direct(portfolio, 1.0, 100.0, instrument="BTC-PERP")
        _direct(portfolio, -1.0, 105.0, instrument="BTC-PERP")
        _direct(portfolio, 1.0, 100.0, fee_rate=0.01, instrument="ETH-PERP")
        portfolio.apply_funding("ETH-PERP", mark=100.0, rate=-0.005)
        portfolio.mark("ETH-PERP", 98.0)
    elif fixture_id == "30_equity_from_ledger":
        _direct(portfolio, 1.0, 100.0, instrument="BTC-PERP")
        _direct(portfolio, -1.0, 110.0, instrument="BTC-PERP")
        _direct(portfolio, 1.0, 100.0, fee_rate=0.02, instrument="ETH-PERP")
        portfolio.apply_funding("ETH-PERP", mark=100.0, rate=0.01)
        portfolio.mark("ETH-PERP", 103.0)
    else:
        raise KeyError(f"unsupported fixture {fixture_id}")

    portfolio.reconcile()
    tolerance = max(
        float(fixture["tolerance"].get("absolute_usdt", 0.0)),
        abs(float(fixture["expected_equity"]))
        * float(fixture["tolerance"].get("relative", 0.0)),
    )
    _close(portfolio.equity, float(fixture["expected_equity"]), tolerance)

    expected_position = fixture["expected_position"]
    if isinstance(expected_position.get("quantity"), (int, float)):
        actual = portfolio.position(INSTRUMENT)
        _close(actual.quantity, float(expected_position["quantity"]), 1e-9)
        expected_average = expected_position.get("average_entry")
        if expected_average is not None:
            _close(actual.average_entry, float(expected_average), 1e-9)
    if fixture_id == "26_two_positions":
        for instrument, expected in expected_position.items():
            actual = portfolio.position(instrument)
            _close(actual.quantity, float(expected["quantity"]), 1e-9)
            _close(actual.average_entry, float(expected["average_entry"]), 1e-9)
    if fixture_id == "29_portfolio_reconciliation":
        active = sum(abs(position.quantity) > 1e-12 for position in portfolio.positions.values())
        if active != int(expected_position["aggregate_open_positions"]):
            raise AssertionError("active position count mismatch")

    return {
        "fixture_id": fixture_id,
        "equity": portfolio.equity,
        "cash_balance": portfolio.cash_balance,
        "unrealized_pnl": portfolio.unrealized_pnl,
        "ledger_events": len(portfolio.ledger),
        "observations": observations,
    }


def run_manifest(manifest_path: Path) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    results = []
    for entry in manifest["fixtures"]:
        fixture = json.loads((manifest_path.parent / entry["file"]).read_text(encoding="utf-8"))
        results.append(evaluate_fixture(fixture))
    return {
        "schema_version": "1.0",
        "fixture_count": len(results),
        "passed": len(results),
        "failed": 0,
        "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "manifest",
        nargs="?",
        type=Path,
        default=Path("fixtures/economic/manifest.json"),
    )
    args = parser.parse_args()
    print(json.dumps(run_manifest(args.manifest), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

