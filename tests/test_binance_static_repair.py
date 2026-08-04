from __future__ import annotations

import unittest

import numpy as np

from alpha_engine.binance_static_repair import _append


class BinanceStaticRepairTests(unittest.TestCase):
    def test_append_sorts_and_preserves_values(self) -> None:
        times, values = _append(
            np.asarray([100, 300]), np.asarray([1.0, 3.0]), 200, 2.0
        )
        np.testing.assert_array_equal(times, [100, 200, 300])
        np.testing.assert_allclose(values, [1.0, 2.0, 3.0])

    def test_append_rejects_conflict(self) -> None:
        with self.assertRaisesRegex(ValueError, "conflicts"):
            _append(np.asarray([100]), np.asarray([1.0]), 100, 2.0)


if __name__ == "__main__":
    unittest.main()
