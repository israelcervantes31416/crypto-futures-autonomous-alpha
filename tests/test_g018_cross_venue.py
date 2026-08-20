import tempfile
import unittest
from pathlib import Path

import numpy as np

from greenfield.cross_venue_spot_leadership import Config, add_coinbase_state
from greenfield.first_passage_distributional import add_price_distances, causal_state


class CoverageTests(unittest.TestCase):
    def test_missing_external_product_is_not_replaced(self):
        days, names = 120, 2
        close = np.full((days, names), 100.0)
        panel = {"day_ms": np.arange(days, dtype=np.int64) * 86_400_000,
                 "symbols": np.array(["BTCUSDT", "BNBUSDT"]), "open": close.copy(),
                 "high": close * 1.01, "low": close * 0.99, "close": close.copy(),
                 "quote_volume": np.full_like(close, 10e6), "open_interest": np.full_like(close, 1e6),
                 "mark": close.copy(), "funding": np.zeros_like(close),
                 "intraday_realized_vol": np.full_like(close, 0.01),
                 "close_location": np.zeros_like(close), "volume_concentration": np.full_like(close, 0.05)}
        state = causal_state(panel, Config(min_age=20))
        add_price_distances(state, panel)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            np.savez_compressed(root / "BTCUSD.npz", day_ms=panel["day_ms"], close=close[:, 0],
                                volume_base=np.full(days, 1000.0))
            add_coinbase_state(state, panel, root)
        self.assertTrue(state["eligible"][:, 0].any())
        self.assertFalse(state["eligible"][:, 1].any())


if __name__ == "__main__":
    unittest.main()
