from __future__ import annotations

import unittest

from alpha_engine.lineage_015_data import archive_url, months


class Lineage015DataTests(unittest.TestCase):
    def test_month_boundary_is_exact_and_excludes_consumed_2025(self) -> None:
        self.assertEqual(months()[0], "2020-01")
        self.assertEqual(months()[-1], "2024-12")
        self.assertEqual(len(months()), 60)
        with self.assertRaisesRegex(ValueError, "boundary"):
            archive_url("funding", "2025-01")

    def test_archive_kinds_are_allowlisted(self) -> None:
        self.assertIn("futures/um/monthly/fundingRate", archive_url("funding", "2024-12"))
        with self.assertRaisesRegex(ValueError, "allowlist"):
            archive_url("mark_price", "2024-12")


if __name__ == "__main__":
    unittest.main()
