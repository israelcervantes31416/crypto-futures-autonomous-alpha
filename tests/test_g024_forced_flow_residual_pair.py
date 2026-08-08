import numpy as np

from greenfield.coinm_forced_flow import Config
from greenfield.forced_flow_residual_pair import add_residual_states, replay_pairs


def _panel(bars: int = 9000) -> dict[str, np.ndarray]:
    btc = 100 * np.exp(np.arange(bars) * 1e-6)
    alt = 50 * np.exp(np.arange(bars) * 1.5e-6)
    close = np.column_stack((btc, alt))
    open_ = close.copy()
    return {
        "grid_ms": np.arange(bars, dtype=np.int64) * 300_000,
        "symbols": np.array(["BTCUSDT", "ALTUSDT"]),
        "open": open_, "close": close, "high": close * 1.0001, "low": close * 0.9999,
        "funding": np.zeros_like(close),
    }


def test_residual_state_excludes_btc_and_builds_beta_neutral_weights():
    panel = _panel()
    t = 8800
    panel["close"][t, 1] *= 1.05
    events = [
        {"bar": t, "entry_bar": t + 2, "symbol": 0, "forced_direction": 1, "absorption": True, "intensity": 2.0},
        {"bar": t, "entry_bar": t + 2, "symbol": 1, "forced_direction": 1, "absorption": True, "intensity": 2.0},
    ]
    accepted, diagnostic = add_residual_states(events, panel)
    assert diagnostic["btc_signal_flat"] == 1
    assert accepted[0]["residual_state"] == "RESIDUAL_ABSORB"
    assert accepted[0]["side"] == -1
    assert np.isclose(accepted[0]["alt_weight"] + accepted[0]["btc_weight"], 1)


def test_pair_replay_charges_both_legs_and_aggregates_one_signal():
    panel = _panel(100)
    event = {
        "entry_bar": 10, "symbol": 1, "side": 1, "btc_symbol": 0, "btc_side": -1,
        "alt_weight": 0.5, "btc_weight": 0.5, "holding_bars": 12,
        "residual_state": "RESIDUAL_FLOW", "aggressive": False,
    }
    result = replay_pairs([event], panel, Config(), 0.0042)
    assert len(result["trades"]) == 1
    assert result["trades"][0]["executed_legs"] == 2
    assert result["trades"][0]["net_return"] < -0.003
