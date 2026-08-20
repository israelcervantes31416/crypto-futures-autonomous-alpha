from datetime import date
import unittest

from tools.acquire_g021_coinm_liquidations import guarded_url


class AcquisitionGuardTests(unittest.TestCase):
    def test_exact_frozen_url(self):
        url = guarded_url("BTCUSD_PERP", date(2023, 6, 25))
        self.assertEqual(
            url,
            "https://data.binance.vision/data/futures/cm/daily/liquidationSnapshot/"
            "BTCUSD_PERP/BTCUSD_PERP-liquidationSnapshot-2023-06-25.zip",
        )

    def test_refuses_sealed_2024(self):
        with self.assertRaises(ValueError):
            guarded_url("BTCUSD_PERP", date(2024, 1, 1))

    def test_refuses_unfrozen_symbol(self):
        with self.assertRaises(ValueError):
            guarded_url("AAVEUSD_PERP", date(2023, 8, 1))


if __name__ == "__main__":
    unittest.main()
