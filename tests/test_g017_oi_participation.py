import tempfile
import unittest
from pathlib import Path

import numpy as np

from greenfield.oi_participation_trend import load_b33_daily


class DataGateTests(unittest.TestCase):
    def test_selection_path_is_refused_before_read(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "selection"
            path.mkdir()
            with self.assertRaisesRegex(ValueError, "DEVELOPMENT"):
                load_b33_daily(path)


if __name__ == "__main__":
    unittest.main()
