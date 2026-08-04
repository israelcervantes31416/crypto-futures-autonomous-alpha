from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_005_carry_replay import DAY_MS
from alpha_engine.lineage_007_selection_contract import evaluate_selection


def fixture(funding: float) -> tuple[np.ndarray, np.ndarray, dict[str, np.ndarray]]:
    rows = 401
    days = np.arange(rows, dtype=np.int64) * DAY_MS
    symbols = np.asarray(["BTCUSD_PERP", "ETHUSD_PERP", "XRPUSD_PERP"])
    shape = (rows, symbols.size)
    price = np.full(shape, 100.0)
    contract_faces = np.asarray([100.0, 10.0, 10.0])
    contract_volume = np.full(shape, 1_000_000.0)
    base_volume = contract_volume * contract_faces[np.newaxis, :] / price
    rates = np.full(shape, funding)
    return days, symbols, {
        "spot_open": price.copy(),
        "spot_turnover_usd": np.full(shape, 100_000_000.0),
        "inverse_open": price.copy(),
        "inverse_high": np.full(shape, 101.0),
        "inverse_contract_volume": contract_volume,
        "inverse_base_volume": base_volume,
        "funding_total": rates,
        "funding_after_open": rates.copy(),
    }


class Lineage007SelectionContractTests(unittest.TestCase):
    def test_positive_full_year_passes_all_frozen_floors(self) -> None:
        days, symbols, panel = fixture(0.0004)
        result = evaluate_selection(
            days=days, symbols=symbols, panel=panel, score_start_row=35
        )
        self.assertTrue(result["selection_passed"])

    def test_negative_funding_fails(self) -> None:
        days, symbols, panel = fixture(-0.0004)
        result = evaluate_selection(
            days=days, symbols=symbols, panel=panel, score_start_row=35
        )
        self.assertFalse(result["selection_passed"])


if __name__ == "__main__":
    unittest.main()
