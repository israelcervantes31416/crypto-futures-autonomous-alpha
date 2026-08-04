from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.lineage_016_relative_trend import relative_state


class Lineage016RelativeTrendTests(unittest.TestCase):
    def test_rising_ratio_selects_long_eth_short_btc(self) -> None:
        btc = np.full(220, 100.0)
        eth = np.linspace(5.0, 20.0, 220)
        close = np.column_stack((btc, eth))
        self.assertEqual(relative_state(close, 219), 1)
        self.assertEqual(relative_state(close, 219, invert=True), -1)

    def test_falling_ratio_selects_long_btc_short_eth(self) -> None:
        btc = np.full(220, 100.0)
        eth = np.linspace(20.0, 5.0, 220)
        close = np.column_stack((btc, eth))
        self.assertEqual(relative_state(close, 219), -1)

    def test_decision_does_not_read_current_day_close(self) -> None:
        btc = np.full(220, 100.0)
        eth = np.linspace(5.0, 20.0, 220)
        close = np.column_stack((btc, eth))
        before = relative_state(close, 219)
        close[219, 1] = 0.001
        self.assertEqual(before, relative_state(close, 219))

    def test_insufficient_warmup_is_flat(self) -> None:
        close = np.ones((200, 2))
        self.assertEqual(relative_state(close, 199), 0)


if __name__ == "__main__":
    unittest.main()
