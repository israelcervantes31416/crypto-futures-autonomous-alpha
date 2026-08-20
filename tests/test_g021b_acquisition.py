import unittest

from tools.acquire_g021b_broad_forced_flow import guarded_url, object_path


class BroadAcquisitionGuardTests(unittest.TestCase):
    def test_frozen_liquidation_path(self):
        path = object_path("liquidation", "AAVEUSDT", "2023-06-25")
        self.assertEqual(path, "/data/futures/cm/daily/liquidationSnapshot/AAVEUSD_PERP/AAVEUSD_PERP-liquidationSnapshot-2023-06-25.zip")

    def test_refuses_2024(self):
        with self.assertRaises(ValueError):
            object_path("metrics", "AAVEUSDT", "2024-01-01")

    def test_refuses_symbol_not_frozen(self):
        with self.assertRaises(ValueError):
            object_path("klines", "CHZUSDT", "2023-08")

    def test_exact_host_guard(self):
        url = guarded_url(object_path("funding", "AAVEUSDT", "2023-06"), True)
        self.assertTrue(url.startswith("https://data.binance.vision/data/futures/"))


if __name__ == "__main__":
    unittest.main()
