import numpy as np

from greenfield.forced_flow_hazard import TARGET_BARS, _first_arrival_labels, _signals


def test_first_arrival_direction_and_tie_are_causal():
    bars = np.array([100, 100, 100, 200])
    symbols = np.array([0, 1, 2, 0])
    events = [
        {"bar": 100 + TARGET_BARS, "symbol": 0, "forced_direction": 1},
        {"bar": 101, "symbol": 1, "forced_direction": -1},
        {"bar": 102, "symbol": 2, "forced_direction": 1},
        {"bar": 102, "symbol": 2, "forced_direction": -1},
    ]
    labels = _first_arrival_labels(bars, symbols, events)
    assert labels.tolist() == [1, 2, 0, 0]


def test_signal_builder_enforces_twelve_hour_cooldown_and_resolution():
    bars = np.array([100, 120, 300])
    symbols = np.array([0, 0, 0])
    scores = np.array([0.9, 0.95, 0.99])
    directions = np.array([1, -1, 1])
    signals = _signals(bars, symbols, scores, directions, 0.8, 72, 0.98, resolved_before=500)
    assert [signal["bar"] for signal in signals] == [100, 300]
    assert signals[-1]["aggressive"] is True
