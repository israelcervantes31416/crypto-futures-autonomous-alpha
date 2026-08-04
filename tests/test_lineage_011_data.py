from __future__ import annotations

import hashlib
import io
import unittest
import zipfile

from alpha_engine.lineage_011_data import (
    archive_url,
    expiry_from_symbol,
    parse_checksum,
    parse_kline_zip,
    required_months,
)


def _zip_row(row: str) -> bytes:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("fixture.csv", row)
    return output.getvalue()


class Lineage011DataTests(unittest.TestCase):
    def test_allowlist_and_expiry_are_exact(self) -> None:
        self.assertEqual(expiry_from_symbol("BTCUSD_240927").isoformat(), "2024-09-27T08:00:00+00:00")
        with self.assertRaisesRegex(ValueError, "allowlist"):
            expiry_from_symbol("ETHUSD_240927")
        with self.assertRaisesRegex(ValueError, "allowlist"):
            archive_url("spot", "ETHUSDT", "2024-01")

    def test_required_months_cover_sixty_three_days(self) -> None:
        self.assertEqual(required_months("BTCUSD_200925"), ["2020-07", "2020-08", "2020-09"])
        self.assertEqual(required_months("BTCUSD_231229"), ["2023-10", "2023-11", "2023-12"])

    def test_checksum_parser_is_strict(self) -> None:
        digest = hashlib.sha256(b"x").hexdigest()
        self.assertEqual(parse_checksum(f"{digest}  x.zip\n".encode()), digest)
        with self.assertRaisesRegex(ValueError, "checksum"):
            parse_checksum(b"not-a-digest x.zip")

    def test_kline_parser_rejects_sealed_and_accepts_header(self) -> None:
        header = "open_time,open,high,low,close,volume,close_time,quote_volume,count,taker_base,taker_quote,ignore\n"
        row = "1727395200000,10,12,9,11,5,0,50,1,0,0,0\n"
        parsed = parse_kline_zip(_zip_row(header + row), "fixture")
        self.assertEqual(parsed["open_time_ms"].tolist(), [1727395200000])
        sealed = "1735689600000,10,12,9,11,5,0,50,1,0,0,0\n"
        with self.assertRaisesRegex(ValueError, "sealed"):
            parse_kline_zip(_zip_row(sealed), "fixture")


if __name__ == "__main__":
    unittest.main()
