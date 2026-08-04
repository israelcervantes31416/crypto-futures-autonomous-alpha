from __future__ import annotations

import unittest
from pathlib import Path
import json

import numpy as np

from alpha_engine.lineage_020_netted_execution import load_cache, sha256_file
from alpha_engine.lineage_021_volatility_overlay import (
    CONTRACT_SHA256, RISK_OFF_MULTIPLIER, causal_market_risk_scale,
)


class Lineage021VolatilityOverlayTests(unittest.TestCase):
    def test_contract_hash_is_frozen(self) -> None:
        self.assertEqual(
            sha256_file(
                Path("artifacts/freezes/m03_lineage_021_volatility_overlay_development_contract.json")
            ),
            CONTRACT_SHA256,
        )

    def test_risk_state_is_binary_and_uses_train_only(self) -> None:
        data = load_cache(Path("data/derived/b24/train_execution_4h.npz"))
        scale, volatility = causal_market_risk_scale(data)
        self.assertTrue(set(np.unique(scale)).issubset({RISK_OFF_MULTIPLIER, 1.0}))
        self.assertGreater(int(np.sum(scale == RISK_OFF_MULTIPLIER)), 0)
        self.assertTrue(np.all(np.isnan(volatility[:29])))
        self.assertEqual(
            str(data["day_ms"][-1].astype("datetime64[ms]")),
            "2024-12-31T00:00:00.000",
        )

    def test_selection_freeze_is_exact_and_unacquired(self) -> None:
        path = Path("artifacts/freezes/m03_lineage_021_selection_2026h1_freeze.json")
        self.assertEqual(
            sha256_file(path),
            "cb5fe635a970ffcc237a6b64637e1f607d4c947c95f88baee2c34b6ff0081899",
        )
        freeze = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(
            freeze["split_state"]["binance_2026_selection"],
            "SEALED_UNACQUIRED_AWAITING_HUMAN_AUTHORIZATION",
        )
        self.assertFalse(freeze["data_contract"]["existing_2025_files_may_be_opened"])


if __name__ == "__main__":
    unittest.main()
