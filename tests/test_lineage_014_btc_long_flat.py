from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_014_btc_long_flat import trend_signal


class Lineage014BtcTrendTests(unittest.TestCase):
    def test_rising_history_is_long_and_falling_is_flat(self) -> None:
        rising = np.arange(1.0, 251.0)
        falling = rising[::-1]
        self.assertTrue(trend_signal(rising, 249))
        self.assertFalse(trend_signal(falling, 249))

    def test_signal_uses_only_history_through_explicit_index(self) -> None:
        values = np.arange(1.0, 252.0)
        first = trend_signal(values, 249)
        values[250:] = -1_000_000.0
        self.assertEqual(first, trend_signal(values, 249))

    def test_missing_history_fails_closed(self) -> None:
        values = np.arange(1.0, 251.0)
        values[100] = np.nan
        with self.assertRaisesRegex(ValueError, "history"):
            trend_signal(values, 249)


if __name__ == "__main__":
    unittest.main()
