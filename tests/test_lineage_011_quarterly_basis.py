from __future__ import annotations

import unittest
from datetime import timedelta

import numpy as np

from alpha_engine.lineage_011_data import expiry_from_symbol
from alpha_engine.lineage_011_quarterly_basis import (
    HOUR_MS,
    ZERO,
    CostProfile,
    _causal_mark,
    evaluate,
    simulate_contract,
)


def _series(symbol: str, future_price: float, *, decision_future: float | None = None) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    expiry = expiry_from_symbol(symbol)
    start = expiry - timedelta(days=61)
    stop = expiry
    times = np.arange(int(start.timestamp() * 1000), int(stop.timestamp() * 1000), HOUR_MS, dtype=np.int64)
    spot_close = np.full(times.size, 100.0)
    future_close = np.full(times.size, future_price)
    decision_ms = int((expiry - timedelta(days=60, hours=1)).timestamp() * 1000)
    future_close[np.searchsorted(times, decision_ms)] = decision_future or future_price
    def arrays(close: np.ndarray, volume: float) -> dict[str, np.ndarray]:
        return {
            "open_time_ms": times,
            "open": close.copy(),
            "high": close.copy(),
            "low": close.copy(),
            "close": close,
            "volume": np.full(times.size, volume),
            "quote_or_base_volume": np.full(times.size, 100_000_000.0),
        }
    return arrays(spot_close, 1_000_000.0), arrays(future_close, 1_000_000.0)


class Lineage011ReplayTests(unittest.TestCase):
    def test_inverse_lock_reconciles_zero_cost_convergence(self) -> None:
        spot, future = _series("BTCUSD_240927", 102.0)
        # Exit converges to spot while the decision and entry future remain 102.
        exit_ms = int((expiry_from_symbol("BTCUSD_240927") - timedelta(hours=8)).timestamp() * 1000)
        future["open"][np.searchsorted(future["open_time_ms"], exit_ms)] = 100.0
        record, _ = simulate_contract("BTCUSD_240927", spot, future, ZERO)
        self.assertTrue(record["entered"])
        self.assertAlmostEqual(record["final_cash_usd"], 102_000.0, places=6)
        self.assertAlmostEqual(record["ledger_reconciliation_error_usd"], 0.0, places=9)

    def test_signal_below_frozen_floor_stays_flat(self) -> None:
        spot, future = _series("BTCUSD_240927", 101.0)
        record, path = simulate_contract("BTCUSD_240927", spot, future, ZERO)
        self.assertFalse(record["entered"])
        self.assertEqual(record["net_pnl_usd"], 0.0)
        self.assertEqual(path[0].size, 0)

    def test_costs_cannot_improve_same_trade(self) -> None:
        spot, future = _series("BTCUSD_240927", 102.0)
        exit_ms = int((expiry_from_symbol("BTCUSD_240927") - timedelta(hours=8)).timestamp() * 1000)
        future["open"][np.searchsorted(future["open_time_ms"], exit_ms)] = 100.0
        costly = CostProfile("costly", 0.001, 0.001, 0.0005, 0.001, 1)
        zero, _ = simulate_contract("BTCUSD_240927", spot, future, ZERO)
        net, _ = simulate_contract("BTCUSD_240927", spot, future, costly)
        self.assertLess(net["net_pnl_usd"], zero["net_pnl_usd"])

    def test_capacity_uses_prior_closed_hour(self) -> None:
        spot, future = _series("BTCUSD_240927", 102.0)
        record, _ = simulate_contract("BTCUSD_240927", spot, future, ZERO)
        buy_index = np.searchsorted(spot["open_time_ms"], record["spot_buy_ms"])
        # Changing the fill-hour volume cannot affect the already-computed prior-volume record.
        spot["quote_or_base_volume"][buy_index] = 0.0
        replay, _ = simulate_contract("BTCUSD_240927", spot, future, ZERO)
        self.assertEqual(
            record["prior_closed_hour_volume_usd"]["spot_buy"],
            replay["prior_closed_hour_volume_usd"]["spot_buy"],
        )

    def test_intermediate_mark_is_causal_and_capped_at_two_hours(self) -> None:
        series = {
            "open_time_ms": np.asarray([0, HOUR_MS], dtype=np.int64),
            "close": np.asarray([10.0, 11.0]),
        }
        self.assertEqual(_causal_mark(series, "close", 3 * HOUR_MS), (11.0, 2))
        with self.assertRaisesRegex(ValueError, "beyond two"):
            _causal_mark(series, "close", 4 * HOUR_MS)

    def test_dataset_gap_becomes_explicit_failure_not_future_fill(self) -> None:
        spot, future = _series("BTCUSD_240927", 102.0)
        # The full evaluator needs all symbols; a structural gap is represented
        # as a failed contract, never forward-filled or silently omitted.
        broken = {key: value[:10] for key, value in future.items()}
        futures = {symbol: broken for symbol in __import__(
            "alpha_engine.lineage_011_data", fromlist=["DELIVERY_SYMBOLS"]
        ).DELIVERY_SYMBOLS}
        result = evaluate(spot, futures)
        self.assertEqual(result["verdict"], "DEVELOPMENT_FAIL")
        self.assertFalse(result["floors"]["all_contracts_data_valid"])


if __name__ == "__main__":
    unittest.main()
