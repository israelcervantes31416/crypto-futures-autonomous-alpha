import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from greenfield.coinm_forced_flow import (
    BROAD_SYMBOLS_UM, Config, _utc_milliseconds, event_return, load_usdm_panel,
)


class GuardTests(unittest.TestCase):
    def test_refuses_selection_directory(self):
        with self.assertRaises(ValueError):
            load_usdm_panel(Path("data/derived/b33/selection"))

    def test_broad_universe_is_frozen_sorted_and_unique(self):
        self.assertEqual(tuple(sorted(BROAD_SYMBOLS_UM)), BROAD_SYMBOLS_UM)
        self.assertEqual(len(set(BROAD_SYMBOLS_UM)), 33)

    def test_pandas_datetime_unit_is_explicitly_milliseconds(self):
        values = pd.Series(["2023-06-25 00:00:00"])
        self.assertEqual(_utc_milliseconds(values)[0], 1687651200000)


class PayoffTests(unittest.TestCase):
    def panel(self):
        bars = 1000
        values = np.ones((bars, 1), float) * 100
        return {
            "open": values.copy(), "high": values.copy(), "low": values.copy(),
            "funding": np.zeros((bars, 1), float),
        }

    def test_follow_and_fade_are_opposites_before_cost(self):
        panel = self.panel()
        panel["open"][50, 0] = 110
        event = {"symbol": 0, "entry_bar": 2, "forced_direction": 1}
        cfg = Config(cost_round_trip=0.0042)
        follow = event_return(event, "FOLLOW", 48, panel, cfg.cost_round_trip, cfg)
        fade = event_return(event, "FADE", 48, panel, cfg.cost_round_trip, cfg)
        self.assertAlmostEqual(follow + fade, -2 * cfg.cost_round_trip)

    def test_catastrophic_stop_keeps_full_distribution_loss(self):
        panel = self.panel()
        panel["low"][4, 0] = 80
        event = {"symbol": 0, "entry_bar": 2, "forced_direction": 1}
        cfg = Config(cost_round_trip=0.0042)
        result = event_return(event, "FOLLOW", 48, panel, cfg.cost_round_trip, cfg)
        self.assertAlmostEqual(result, -0.1542)


if __name__ == "__main__":
    unittest.main()
