import unittest

import numpy as np

from greenfield.directional_regime_beta import hmm_filter, hmm_fit


class HMMTests(unittest.TestCase):
    def test_three_state_filter_is_deterministic_and_normalized(self):
        rng = np.random.default_rng(12)
        x = np.r_[rng.normal(-1, 0.2, (120, 4)), rng.normal(0, 0.2, (120, 4)),
                  rng.normal(1, 0.2, (120, 4))]
        first, second = hmm_fit(x, 3, 20), hmm_fit(x, 3, 20)
        np.testing.assert_allclose(first["transition"], second["transition"], atol=0, rtol=0)
        filtered = hmm_filter(first, x[-40:])
        np.testing.assert_allclose(filtered.sum(axis=1), 1.0, atol=1e-12)
        self.assertTrue(np.isfinite(filtered).all())


if __name__ == "__main__":
    unittest.main()
