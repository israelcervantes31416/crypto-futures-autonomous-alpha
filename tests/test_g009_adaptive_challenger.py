import unittest

import numpy as np

from greenfield.adaptive_challenger import (
    Config, causal_features, construct_weights, economic_metrics, hmm_filter, hmm_fit,
)


def synthetic(days=100, names=20):
    rng = np.random.default_rng(7)
    ret = rng.normal(0, 0.01, (days, names))
    close = 100 * np.exp(np.cumsum(ret, axis=0))
    return {
        "close": close, "execution_open": close * np.exp(rng.normal(0, 0.001, close.shape)),
        "quote_volume": np.full_like(close, 10e6), "funding_rate": np.zeros_like(close),
        "premium_close": rng.normal(0, 0.001, close.shape),
        "taker_imbalance": rng.normal(0, 0.1, close.shape),
        "membership": np.ones_like(close, dtype=bool),
        "day_ms": np.arange(days, dtype=np.int64) * 86_400_000,
        "symbols": np.array([f"S{i}" for i in range(names)]),
    }


class CausalityTests(unittest.TestCase):
    def test_truncation_does_not_change_shared_features(self):
        panel = synthetic()
        full = causal_features(panel)["features"]
        cut = {k: (v[:80] if getattr(v, "ndim", 0) and len(v) == 100 else v) for k, v in panel.items()}
        short = causal_features(cut)["features"]
        np.testing.assert_allclose(full[:80], short, equal_nan=True, atol=0, rtol=0)

    def test_future_perturbation_does_not_change_past(self):
        panel = synthetic()
        before = causal_features(panel)["features"]
        panel["close"][81:] *= 2
        after = causal_features(panel)["features"]
        np.testing.assert_allclose(before[:81], after[:81], equal_nan=True, atol=0, rtol=0)


class PortfolioTests(unittest.TestCase):
    def test_book_is_neutral_and_respects_gross(self):
        c = Config(legs=3)
        w = construct_weights(np.arange(10.0), np.ones(10), np.ones(10, bool), np.ones(10), c)
        self.assertAlmostEqual(float(w.sum()), 0.0)
        self.assertAlmostEqual(float(np.abs(w).sum()), c.gross)
        self.assertEqual(int(np.count_nonzero(w)), 6)

    def test_book_stays_flat_when_thin(self):
        c = Config(legs=3)
        w = construct_weights(np.arange(5.0), np.ones(5), np.ones(5, bool), np.ones(5), c)
        self.assertFalse(np.any(w))

    def test_metrics_reconcile_geometric_and_tail(self):
        x = np.array([0.01, -0.02, 0.015, 0.0])
        m = economic_metrics(x, x + 0.001, np.ones(4) * 0.1, np.array([1.0, -1.0]))
        self.assertEqual(m["days"], 4)
        self.assertLess(m["es95_daily_pct"], 0)
        self.assertFalse(m["ruined_50pct"])


class HiddenStateTests(unittest.TestCase):
    def test_filtered_probabilities_are_deterministic_and_normalized(self):
        rng = np.random.default_rng(9)
        x = np.r_[rng.normal(-1, 0.3, (150, 3)), rng.normal(1, 0.3, (150, 3))]
        first, second = hmm_fit(x), hmm_fit(x)
        np.testing.assert_allclose(first["transition"], second["transition"], atol=0, rtol=0)
        filtered = hmm_filter(first, x[-20:])
        np.testing.assert_allclose(filtered.sum(axis=1), 1.0, atol=1e-12)
        self.assertTrue(np.isfinite(filtered).all())


if __name__ == "__main__":
    unittest.main()
