import unittest

import numpy as np

from greenfield.first_passage_distributional import add_price_distances, causal_state
from greenfield.uncapped_trend_survival import Config, forward_targets


def synthetic(days=150, names=2):
    close = np.full((days, names), 100.0)
    return {
        "day_ms": np.arange(days, dtype=np.int64) * 86_400_000,
        "symbols": np.array(["A", "B"]),
        "open": close.copy(), "high": close * 1.01, "low": close * 0.99,
        "close": close.copy(), "quote_volume": np.full_like(close, 10e6),
    }


class TargetTests(unittest.TestCase):
    def test_target_is_informational_and_does_not_cap_return(self):
        panel = synthetic()
        config = Config(min_age=20)
        state = causal_state(panel, config)
        add_price_distances(state, panel)
        decision = 100
        panel["open"][decision + 31, 0] = 140.0
        targets = forward_targets(panel, state, config)
        net = float(targets["net_return"][decision, 0, 0, 1])
        self.assertGreater(net, 0.35)
        self.assertEqual(int(targets["target"][decision, 0, 0, 1]), 1)

    def test_missing_path_is_total_slice_loss(self):
        panel = synthetic()
        config = Config(min_age=20)
        state = causal_state(panel, config)
        add_price_distances(state, panel)
        panel["close"][110, 0] = np.nan
        targets = forward_targets(panel, state, config)
        self.assertEqual(float(targets["net_return"][100, 0, 0, 0]), -1.0)


if __name__ == "__main__":
    unittest.main()
