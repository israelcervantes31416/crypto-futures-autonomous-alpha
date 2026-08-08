import numpy as np

from greenfield.intraday_cash_perp_dislocation import add_cash_states


def _panel() -> dict[str, np.ndarray]:
    values = np.ones((40, 2), float) * 100
    return {
        "symbols": np.array(["BTCUSDT", "XRPUSDT"]),
        "open": values.copy(), "close": values.copy(),
    }


def _event(absorption: bool) -> dict:
    return {
        "bar": 20, "entry_bar": 22, "symbol": 0, "forced_direction": 1,
        "absorption": absorption, "intensity": 2.0,
    }


def test_cash_rejection_requires_binance_absorption():
    panel = _panel()
    panel["close"][20, 0] = 110
    coinbase = {"open": panel["open"].copy(), "close": panel["close"].copy()}
    coinbase["close"][20, 0] = 102
    coinbase["close"][21, 0] = 99
    accepted, diagnostic = add_cash_states([_event(True)], panel, coinbase)
    assert accepted[0]["cash_state"] == "REJECTION_FADE"
    assert accepted[0]["side"] == -1
    assert diagnostic["rejection_fade_events"] == 1


def test_cash_confirmation_requires_external_continuation():
    panel = _panel()
    panel["close"][20, 0] = 110
    coinbase = {"open": panel["open"].copy(), "close": panel["close"].copy()}
    coinbase["close"][20, 0] = 109
    coinbase["close"][21, 0] = 101
    accepted, diagnostic = add_cash_states([_event(False)], panel, coinbase)
    assert accepted[0]["cash_state"] == "CONFIRMATION_FOLLOW"
    assert accepted[0]["side"] == 1
    assert diagnostic["confirmation_follow_events"] == 1


def test_non_allowlisted_product_stays_flat():
    panel = _panel()
    event = {**_event(True), "symbol": 1}
    accepted, diagnostic = add_cash_states(
        [event], panel, {"open": panel["open"], "close": panel["close"]},
    )
    assert accepted == []
    assert diagnostic["inherited_events_in_fixed_products"] == 0
