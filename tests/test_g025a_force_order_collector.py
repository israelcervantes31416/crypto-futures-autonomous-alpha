from datetime import datetime, timezone

import pytest

from tools.run_g025a_force_order_collector import canonical_record, guard_url


def _payload(st: int = 1, symbol: str = "BTCUSDT", pair: str = "BTCUSD") -> dict:
    return {
        "e": "forceOrder", "E": 1591154240950,
        "o": {
            "s": symbol, "ps": pair, "S": "SELL", "o": "LIMIT", "f": "IOC",
            "q": "2", "p": "9425.5", "ap": "9496.5", "X": "FILLED",
            "l": "1", "z": "2", "T": 1591154240949, "st": st,
        },
    }


def test_exact_url_guard():
    guard_url()
    with pytest.raises(ValueError):
        guard_url("wss://evil.example/ws/!forceOrder@arr")
    with pytest.raises(ValueError):
        guard_url("wss://dstream.binance.com/ws/!forceOrder@arr?token=secret")


def test_parser_accepts_fixed_um_and_cm_universe():
    receipt = datetime(2026, 8, 7, tzinfo=timezone.utc)
    um = canonical_record(_payload(), receipt)
    cm = canonical_record(_payload(2, "BTCUSD_PERP", "BTCUSD"), receipt)
    assert um["st"] == 1 and cm["st"] == 2
    assert um["last_fill_quantity"] == 1
    assert cm["receipt_time_utc"] == "2026-08-07T00:00:00Z"


def test_parser_accepts_official_example_event_level_symbol_type():
    payload = _payload()
    payload["st"] = payload["o"].pop("st")
    assert canonical_record(payload, datetime.now(timezone.utc))["st"] == 1


def test_parser_filters_universe_and_rejects_bad_numbers():
    receipt = datetime.now(timezone.utc)
    assert canonical_record(_payload(1, "TRUMPUSDT", "TRUMPUSD"), receipt) is None
    broken = _payload()
    broken["o"]["l"] = "nan"
    with pytest.raises(ValueError):
        canonical_record(broken, receipt)
