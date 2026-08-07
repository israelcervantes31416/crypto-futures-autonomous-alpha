import unittest

import numpy as np

from greenfield.first_passage_distributional import (
    Config, add_price_distances, causal_state, first_passage_labels,
    _normalize_probabilities,
)


def synthetic(days=120, names=3):
    base = np.arange(days, dtype=float)[:, None]
    close = 100 * np.exp(0.001 * base) * np.ones((1, names))
    return {
        "day_ms": np.arange(days, dtype=np.int64) * 86_400_000,
        "symbols": np.array([f"S{i}" for i in range(names)]),
        "open": close.copy(), "high": close * 1.01, "low": close * 0.99,
        "close": close.copy(), "quote_volume": np.full_like(close, 10e6),
    }


class CausalityTests(unittest.TestCase):
    def test_truncation_preserves_shared_state(self):
        panel = synthetic()
        full = causal_state(panel, Config(min_age=20))
        cut = {key: (value[:100] if getattr(value, "ndim", 0) and len(value) == 120 else value)
               for key, value in panel.items()}
        short = causal_state(cut, Config(min_age=20))
        for key in ("mom7", "vol20", "liquidity", "rank_mom30", "eligible"):
            np.testing.assert_allclose(full[key][:100], short[key], equal_nan=True, atol=0, rtol=0)


class PathTests(unittest.TestCase):
    def test_same_day_both_barriers_resolves_adversely(self):
        panel = synthetic()
        config = Config(min_age=20, horizon=7)
        state = causal_state(panel, config)
        add_price_distances(state, panel)
        decision, symbol = 90, 0
        entry = panel["open"][decision + 1, symbol]
        panel["high"][decision + 1, symbol] = entry * 1.20
        panel["low"][decision + 1, symbol] = entry * 0.80
        labels = first_passage_labels(panel, state, config)
        self.assertEqual(int(labels["outcome"][decision, symbol, 0]), 0)
        self.assertEqual(int(labels["outcome"][decision, symbol, 1]), 0)

    def test_target_leaves_ten_percent_after_worst_holding_cost(self):
        panel = synthetic()
        config = Config(min_age=20, horizon=7)
        state = causal_state(panel, config)
        add_price_distances(state, panel)
        decision, symbol = 90, 0
        entry = panel["open"][decision + 1, symbol]
        for day in range(decision + 1, decision + 8):
            panel["high"][day, symbol] = min(panel["high"][day, symbol], entry * 1.04)
            panel["low"][day, symbol] = max(panel["low"][day, symbol], entry * 0.96)
        panel["high"][decision + 7, symbol] = entry * 1.105
        labels = first_passage_labels(panel, state, config)
        self.assertEqual(int(labels["outcome"][decision, symbol, 0]), 2)
        self.assertGreaterEqual(float(labels["net_return"][decision, symbol, 0]), 0.10)


class ProbabilityTests(unittest.TestCase):
    def test_competing_probabilities_sum_to_one(self):
        target, stop, timeout = _normalize_probabilities(
            np.array([0.8, 0.2]), np.array([0.7, 0.3]))
        np.testing.assert_allclose(target + stop + timeout, 1.0)
        self.assertTrue((target >= 0).all() and (stop >= 0).all() and (timeout >= 0).all())


if __name__ == "__main__":
    unittest.main()
