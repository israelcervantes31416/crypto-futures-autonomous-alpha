from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_005_carry_replay import DAY_MS
from alpha_engine.lineage_007_funding_hysteresis import simulate_hysteresis


def panel(days: int, funding: float) -> tuple[np.ndarray, np.ndarray, dict[str, np.ndarray]]:
    day_index = np.arange(days, dtype=np.int64) * DAY_MS
    symbols = np.asarray(["BTCUSD_PERP"])
    shape = (days, 1)
    prices = np.full(shape, 100.0)
    rates = np.full(shape, funding)
    return day_index, symbols, {
        "spot_open": prices.copy(),
        "inverse_open": prices.copy(),
        "funding_total": rates,
        "funding_after_open": rates.copy(),
    }


class Lineage007FundingHysteresisTests(unittest.TestCase):
    def test_positive_trailing_carry_enters_and_reconciles(self) -> None:
        days, symbols, arrays = panel(100, 0.0004)
        result, ledger = simulate_hysteresis(
            days=days,
            symbols=symbols,
            panel=arrays,
            transition_cost_bps=18.0,
            funding_sweep_cost_bps=25.0,
        )
        self.assertGreater(result["metrics"]["net_pnl"], 0.0)
        self.assertEqual(result["activity"]["entries_by_symbol"]["BTCUSD_PERP"], 1)
        self.assertAlmostEqual(np.sum(ledger["net_pnl"]), result["components"]["net_pnl"])

    def test_zero_funding_stays_flat(self) -> None:
        days, symbols, arrays = panel(100, 0.0)
        result, _ = simulate_hysteresis(
            days=days,
            symbols=symbols,
            panel=arrays,
            transition_cost_bps=18.0,
            funding_sweep_cost_bps=25.0,
        )
        self.assertEqual(result["activity"]["active_symbol_days"], 0)
        self.assertEqual(result["metrics"]["net_pnl"], 0.0)

    def test_current_day_spike_is_not_used_for_entry(self) -> None:
        days, symbols, arrays = panel(40, 0.0)
        arrays["funding_total"][28, 0] = 0.01
        arrays["funding_after_open"][28, 0] = 0.01
        _, ledger = simulate_hysteresis(
            days=days,
            symbols=symbols,
            panel=arrays,
            transition_cost_bps=18.0,
            funding_sweep_cost_bps=25.0,
        )
        active = ledger["active"].reshape(days.size, 1)
        self.assertFalse(active[28, 0])
        self.assertTrue(active[29, 0])

    def test_one_day_signal_delay_defers_entry_again(self) -> None:
        days, symbols, arrays = panel(40, 0.0)
        arrays["funding_total"][28, 0] = 0.01
        arrays["funding_after_open"][28, 0] = 0.01
        _, ledger = simulate_hysteresis(
            days=days,
            symbols=symbols,
            panel=arrays,
            transition_cost_bps=18.0,
            funding_sweep_cost_bps=25.0,
            signal_delay_days=1,
        )
        active = ledger["active"].reshape(days.size, 1)
        self.assertFalse(active[29, 0])
        self.assertTrue(active[30, 0])

    def test_scored_window_uses_warmup_but_resets_flat(self) -> None:
        days, symbols, arrays = panel(100, 0.0004)
        result, ledger = simulate_hysteresis(
            days=days,
            symbols=symbols,
            panel=arrays,
            transition_cost_bps=18.0,
            funding_sweep_cost_bps=25.0,
            score_start_row=50,
        )
        self.assertEqual(ledger["day_ms"][0], days[50])
        self.assertEqual(result["activity"]["entries_by_symbol"]["BTCUSD_PERP"], 1)
        self.assertEqual(result["metrics"]["years_observed"], 1)


if __name__ == "__main__":
    unittest.main()
