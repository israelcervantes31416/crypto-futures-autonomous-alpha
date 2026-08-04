from __future__ import annotations

import unittest
from pathlib import Path

from alpha_engine.lineage_019_binance_momentum import CANDIDATE, load_cache


class Lineage019BinanceMomentumTests(unittest.TestCase):
    def test_candidate_is_unchanged_from_bybit_selection(self) -> None:
        self.assertEqual(CANDIDATE.candidate_id, "MH-a8b70571daec")
        self.assertEqual((CANDIDATE.lookback_days, CANDIDATE.hold_days, CANDIDATE.legs_per_side), (7, 14, 4))

    def test_exact_train_cache_has_no_2025_rows(self) -> None:
        data = load_cache(Path("data/derived/b24/train_daily.npz"))
        self.assertEqual(str(data["day_ms"][-1].astype("datetime64[ms]")), "2024-12-31T00:00:00.000")


if __name__ == "__main__":
    unittest.main()
