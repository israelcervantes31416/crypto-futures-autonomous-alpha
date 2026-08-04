from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_008_diversified_trend import (
    DAY_MS,
    DEVELOPMENT_START_MS,
    END_MS_EXCLUSIVE,
    SYMBOLS,
    SymbolData,
    _target_weights,
    replay,
)


def _synthetic_data() -> dict[str, SymbolData]:
    timestamps = np.arange(
        DEVELOPMENT_START_MS, END_MS_EXCLUSIVE + DAY_MS, DAY_MS, dtype=np.int64
    )
    offset = np.arange(timestamps.size, dtype=np.float64)
    funding_timestamps = np.arange(
        DEVELOPMENT_START_MS,
        END_MS_EXCLUSIVE + DAY_MS,
        8 * 60 * 60 * 1000,
        dtype=np.int64,
    )
    result = {}
    for number, symbol in enumerate(SYMBOLS, start=1):
        price = 100.0 + number + 0.05 * offset
        result[symbol] = SymbolData(
            timestamp_ms=timestamps.copy(),
            open=price.copy(),
            close=(price + 0.02).copy(),
            turnover=np.full(timestamps.size, 100_000_000.0),
            funding_timestamp_ms=funding_timestamps.copy(),
            funding_rate=np.full(funding_timestamps.size, 0.00001),
        )
    return result


class DiversifiedTrendTests(unittest.TestCase):
    def test_signal_uses_only_prior_close(self) -> None:
        data = _synthetic_data()
        monday = int(np.datetime64("2022-01-03", "ms").astype(np.int64))
        first, _ = _target_weights(
            data, monday, signal_delay_days=0, signal_multiplier=1.0
        )
        index = int(np.flatnonzero(data[SYMBOLS[0]].timestamp_ms == monday)[0])
        data[SYMBOLS[0]].close[index] *= 100.0
        second, _ = _target_weights(
            data, monday, signal_delay_days=0, signal_multiplier=1.0
        )
        self.assertEqual(first, second)

    def test_target_is_capped_without_gross_leverage(self) -> None:
        data = _synthetic_data()
        monday = int(np.datetime64("2022-01-03", "ms").astype(np.int64))
        target, _ = _target_weights(
            data, monday, signal_delay_days=0, signal_multiplier=1.0
        )
        self.assertLessEqual(sum(abs(value) for value in target.values()), 1.0 + 1e-12)
        self.assertLessEqual(max(abs(value) for value in target.values()), 0.15)

    def test_replay_is_bounded_and_accounts_for_funding(self) -> None:
        data = _synthetic_data()
        with_funding = replay(data, cost_bps=0.0, include_funding=True)
        without_funding = replay(data, cost_bps=0.0, include_funding=False)
        self.assertEqual(with_funding["daily"][0]["timestamp_ms"], int(np.datetime64("2022-01-01", "ms").astype(np.int64)))
        self.assertEqual(with_funding["daily"][-1]["timestamp_ms"], int(np.datetime64("2024-12-31", "ms").astype(np.int64)))
        funded_total = sum(row["net_pnl"] for row in with_funding["daily"])
        zero_total = sum(row["net_pnl"] for row in without_funding["daily"])
        self.assertLess(funded_total, zero_total)

    def test_signal_inversion_reverses_target(self) -> None:
        data = _synthetic_data()
        monday = int(np.datetime64("2022-01-03", "ms").astype(np.int64))
        normal, _ = _target_weights(
            data, monday, signal_delay_days=0, signal_multiplier=1.0
        )
        inverted, _ = _target_weights(
            data, monday, signal_delay_days=0, signal_multiplier=-1.0
        )
        for symbol in SYMBOLS:
            self.assertAlmostEqual(normal[symbol], -inverted[symbol])


if __name__ == "__main__":
    unittest.main()
