from __future__ import annotations

import unittest
from pathlib import Path

from alpha_engine.lineage_020_netted_execution import (
    CANDIDATE, CONTRACT_SHA256, load_cache, sha256_file,
)


class Lineage020NettedExecutionTests(unittest.TestCase):
    def test_candidate_is_unchanged(self) -> None:
        self.assertEqual(CANDIDATE.candidate_id, "MH-a8b70571daec")
        self.assertEqual(
            (CANDIDATE.lookback_days, CANDIDATE.hold_days, CANDIDATE.legs_per_side),
            (7, 14, 4),
        )

    def test_execution_cache_is_train_only_and_has_sixteen_slices(self) -> None:
        data = load_cache(Path("data/derived/b24/train_execution_4h.npz"))
        self.assertEqual(data["execution_open"].shape[2], 16)
        self.assertEqual(
            str(data["day_ms"][-1].astype("datetime64[ms]")),
            "2024-12-31T00:00:00.000",
        )

    def test_amended_contract_hash_is_frozen(self) -> None:
        self.assertEqual(
            sha256_file(
                Path("artifacts/freezes/m03_lineage_020_netted_execution_development_contract.json")
            ),
            CONTRACT_SHA256,
        )


if __name__ == "__main__":
    unittest.main()
