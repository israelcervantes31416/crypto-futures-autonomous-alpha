import numpy as np

from greenfield.coinm_forced_flow import Config
from greenfield.systemic_forced_flow_basket import (
    cluster_basket_return, cluster_events, replay_cluster_baskets,
)


def _event(bar: int, symbol: int, direction: int = 1, absorption: bool = True) -> dict:
    return {
        "bar": bar, "entry_bar": bar + 2, "symbol": symbol,
        "forced_direction": direction, "absorption": absorption, "intensity": 3.0,
    }


def _panel(bars: int = 100, symbols: int = 3) -> dict:
    values = np.ones((bars, symbols), float) * 100
    return {
        "grid_ms": np.arange(bars, dtype=np.int64) * 300_000,
        "open": values.copy(), "high": values.copy(), "low": values.copy(),
        "close": values.copy(), "funding": np.zeros_like(values),
    }


def test_clusters_are_anchor_fixed_nonchaining_and_causal():
    events = [_event(10, 0), _event(22, 1, absorption=False), _event(23, 2)]
    clusters = cluster_events(events, 100)
    assert len(clusters) == 1
    assert clusters[0]["anchor_bar"] == 10
    assert clusters[0]["entry_bar"] == 24
    assert clusters[0]["member_count"] == 2
    assert clusters[0]["morphology"] == "SYSTEMIC_ABSORB"


def test_training_basket_return_is_on_full_reserved_gross():
    panel = _panel()
    panel["open"][30:, 0] = 110
    panel["high"][30:, 0] = 110
    panel["low"][30:, 0] = 110
    panel["close"][30:, 0] = 110
    cluster = cluster_events([_event(10, 0), _event(11, 1)], 100)[0]
    result = cluster_basket_return(cluster, "FOLLOW", 6, panel, 0.0, Config())
    assert np.isclose(result, 0.05)


def test_replay_aggregates_legs_and_reserves_until_horizon():
    panel = _panel()
    first = cluster_events([_event(10, 0), _event(11, 1)], 100)[0]
    second = cluster_events([_event(12, 1, -1), _event(13, 2, -1)], 100)[0]
    for cluster in (first, second):
        cluster.update({"holding_bars": 12, "side": cluster["forced_direction"], "aggressive": False, "window_id": 0})
    result = replay_cluster_baskets([first, second], panel, Config(), 0.0042)
    assert len(result["trades"]) == 1
    assert result["missed_clusters"] == 1
    assert result["trades"][0]["executed_legs"] == 2
    assert np.isclose(result["trades"][0]["net_return"], -0.0042)
