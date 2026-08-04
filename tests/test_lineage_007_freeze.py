from __future__ import annotations

import unittest
from pathlib import Path

from alpha_engine.lineage_007_freeze import build


class Lineage007FreezeTests(unittest.TestCase):
    def test_freeze_is_deterministic_and_sealed(self) -> None:
        root = Path(__file__).resolve().parents[1]
        first = build(root)
        second = build(root)
        self.assertEqual(first, second)
        self.assertEqual(first["phase"], "AWAITING_SELECTION_AUTHORIZATION")
        self.assertEqual(
            first["selection_data_contract"]["status"], "SEALED_UNACQUIRED"
        )
        self.assertEqual(len(first["freeze_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
