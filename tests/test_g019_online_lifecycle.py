import unittest

import numpy as np

from greenfield.online_lifecycle_portfolio import Config, market_state, sleeve_targets


def synthetic(days=140, names=3):
    close = np.full((days, names), np.nan)
    close[:, 0] = 100.0
    close[20:, 1] = 50.0
    close[80:, 2] = 25.0
    open_ = close.copy()
    return {"day_ms": np.arange(days, dtype=np.int64) * 86_400_000,
            "symbols": np.array(["OLD", "NEW1", "NEW2"]), "open": open_,
            "high": close * 1.01, "low": close * 0.99, "close": close,
            "quote_volume": np.where(np.isfinite(close), 10e6, np.nan)}


class LifecycleTests(unittest.TestCase):
    def test_pre_window_symbol_never_enters_listing_cohorts(self):
        state = market_state(synthetic(), Config())
        self.assertFalse(state["early"][:, 0].any())
        self.assertTrue(state["early"][:, 1].any())
        self.assertTrue(state["discovery"][:, 1].any())

    def test_sleeves_respect_unit_gross(self):
        state = market_state(synthetic(), Config())
        targets = sleeve_targets(state, Config())
        finite = np.isfinite(targets).any(axis=2)
        gross = np.nansum(np.abs(targets), axis=2)
        self.assertTrue((gross[finite] <= 1 + 1e-12).all())


if __name__ == "__main__":
    unittest.main()
