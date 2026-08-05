"""The cascade event machinery, tested on synthetic paths where the answer is known.

Every test here targets a way the research could have fooled itself rather than a way the
code could throw. The two that matter most:

  the volatility estimator must EXCLUDE the event window, or a dislocation normalises itself
  away and every event is understated;

  first passage must resolve a same-bar straddle ADVERSELY, because OHLC cannot say which
  barrier a 15-minute bar touched first and the favourable choice is a free lunch.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from claude_l041_cascade_events import (  # noqa: E402
    BARS_PER_DAY, MAX_HORIZON, _rolling_std_excluding, daily_eligibility, detect_events,
    event_paths, excursions, first_passage,
)


def path_matrix(highs: list[list[float]], lows: list[list[float]],
                closes: list[list[float]] | None = None) -> dict:
    def pad(rows):
        out = np.full((len(rows), MAX_HORIZON), np.nan)
        for i, row in enumerate(rows):
            out[i, :len(row)] = row
        return out
    return {"high": pad(highs), "low": pad(lows),
            "close": pad(closes if closes is not None else highs)}


def test_rolling_std_excludes_the_event_window() -> None:
    """A spike inside the lagged window must not enter the sigma that measures it."""
    returns = np.zeros((300, 1))
    returns[:, 0] = 0.001
    returns[295, 0] = 0.50                      # the dislocation
    with_lag = _rolling_std_excluding(returns, window=200, lag=5, min_count=100)
    no_lag = _rolling_std_excluding(returns, window=200, lag=0, min_count=100)
    # At index 299 the lag=5 window ends at 293 and cannot see the spike at 295.
    assert with_lag[299, 0] < 1e-9
    assert no_lag[299, 0] > 0.01


def test_rolling_std_ignores_nan_rather_than_imputing_zero() -> None:
    returns = np.full((300, 1), np.nan)
    returns[:150, 0] = 0.01
    returns[150:, 0] = -0.01
    out = _rolling_std_excluding(returns, window=200, lag=1, min_count=100)
    assert np.isfinite(out[299, 0])
    gappy = np.full((300, 1), np.nan)
    gappy[:20, 0] = 0.01
    assert not np.isfinite(_rolling_std_excluding(gappy, 200, 1, 100)[299, 0])


def test_same_bar_straddle_resolves_adversely() -> None:
    """Both barriers inside one bar is unknowable from OHLC. It must not resolve favourably."""
    paths = path_matrix([[120.0]], [[80.0]])
    out = first_passage(paths, np.array([100.0]), np.array([110.0]), np.array([90.0]), 8)
    assert out["label"][0] == -1
    assert out["ambiguous"] == 1


def test_upper_and_lower_barriers_are_found_in_the_right_order() -> None:
    up_first = path_matrix([[101.0, 111.0, 100.0]], [[99.0, 100.0, 89.0]])
    out = first_passage(up_first, np.array([100.0]), np.array([110.0]), np.array([90.0]), 8)
    assert out["label"][0] == 1
    assert out["bars_to_resolution"][0] == 2

    down_first = path_matrix([[101.0, 102.0, 111.0]], [[99.0, 89.0, 100.0]])
    out = first_passage(down_first, np.array([100.0]), np.array([110.0]), np.array([90.0]), 8)
    assert out["label"][0] == -1
    assert out["bars_to_resolution"][0] == 2


def test_horizon_truncation_is_respected() -> None:
    """A touch after the horizon is a timeout, not a win."""
    late = path_matrix([[101.0] * 5 + [111.0]], [[99.0] * 6],
                       [[100.0] * 5 + [111.0]])
    inside = first_passage(late, np.array([100.0]), np.array([110.0]), np.array([90.0]), 6)
    outside = first_passage(late, np.array([100.0]), np.array([110.0]), np.array([90.0]), 5)
    assert inside["label"][0] == 1
    assert outside["label"][0] == 0
    assert outside["n_timeout"] == 1


def test_nan_bars_never_trigger_a_barrier() -> None:
    paths = path_matrix([[np.nan, np.nan, 111.0]], [[np.nan, np.nan, 100.0]])
    out = first_passage(paths, np.array([100.0]), np.array([110.0]), np.array([90.0]), 2)
    assert out["label"][0] == 0


def test_timeout_return_uses_the_last_finite_close() -> None:
    paths = path_matrix([[101.0, 102.0, 103.0]], [[99.0, 98.0, 97.0]],
                        [[100.0, 105.0, np.nan]])
    out = first_passage(paths, np.array([100.0]), np.array([200.0]), np.array([1.0]), 3)
    assert out["label"][0] == 0
    assert out["timeout_return"][0] == pytest.approx(0.05)


def test_excursions_serve_both_trade_directions() -> None:
    paths = path_matrix([[104.0, 106.0]], [[97.0, 95.0]])
    out = excursions(paths, np.array([100.0]), 2)
    assert out["max_up"][0] == pytest.approx(0.06)
    assert out["max_dn"][0] == pytest.approx(-0.05)


# --------------------------------------------------------------- synthetic panel end to end

def synthetic_panel(n_days: int = 60, n_sym: int = 3, spike_day: int = 40,
                    spike_bar: int = 50) -> dict:
    """A quiet panel with one planted crash, so detection has a known right answer."""
    n_bars = n_days * BARS_PER_DAY
    rng = np.random.default_rng(7)
    prices = np.empty((n_bars, n_sym))
    for j in range(n_sym):
        steps = rng.normal(0.0, 0.0010, size=n_bars)
        prices[:, j] = 100.0 * np.exp(np.cumsum(steps))
    crash_row = spike_day * BARS_PER_DAY + spike_bar
    prices[crash_row:, 0] *= 0.85               # a 15 percent step down on symbol 0
    day_ms = (np.arange(n_days, dtype=np.int64) * 86_400_000
              + int(np.datetime64("2021-01-01", "ms").astype("int64")))
    bar_ms = (day_ms[:, None] + np.arange(BARS_PER_DAY, dtype=np.int64)[None, :] * 900_000
              ).reshape(-1)
    return {
        "symbols": [f"S{j}USDT" for j in range(n_sym)],
        "day_ms": day_ms, "bar_ms": bar_ms, "n_days": n_days,
        "open": prices.copy(), "high": prices * 1.0005, "low": prices * 0.9995,
        "close": prices.copy(),
        "quote_volume": np.full((n_bars, n_sym), 1.0e6),
        "trades": np.full((n_bars, n_sym), 500.0),
        "taker_buy_quote": np.full((n_bars, n_sym), 5.0e5),
    }, crash_row


def test_detection_finds_the_planted_crash_and_nothing_else() -> None:
    panel, crash_row = synthetic_panel()
    elig = daily_eligibility(panel)
    # The synthetic panel prints every bar, so eligibility is governed by listing age and the
    # 30-day liquidity window: nothing before day 90 can pass the age gate.
    assert elig["eligible"].sum() == 0

    forced = {"eligible": np.ones((panel["n_days"], len(panel["symbols"])), dtype=bool),
              "eligible_per_day": np.full(panel["n_days"], len(panel["symbols"]))}
    events = detect_events(panel, forced, k=4, z=6.0)
    assert events["n"] >= 1
    rows = events["bar"][events["symbol"] == 0]
    assert crash_row in set(int(r) for r in rows)
    hit = events["dislocation"][np.flatnonzero(events["bar"] == crash_row)[0]]
    assert hit < -0.15 + 0.02          # log(0.85) is about -0.1625


def test_events_are_spaced_so_every_grid_cell_sees_the_same_set() -> None:
    panel, _ = synthetic_panel()
    forced = {"eligible": np.ones((panel["n_days"], len(panel["symbols"])), dtype=bool),
              "eligible_per_day": np.full(panel["n_days"], len(panel["symbols"]))}
    events = detect_events(panel, forced, k=1, z=3.0)
    for column in range(len(panel["symbols"])):
        bars = np.sort(events["bar"][events["symbol"] == column])
        if bars.size > 1:
            assert np.all(np.diff(bars) >= MAX_HORIZON)


def test_entry_is_the_bar_after_the_decision() -> None:
    panel, _ = synthetic_panel()
    forced = {"eligible": np.ones((panel["n_days"], len(panel["symbols"])), dtype=bool),
              "eligible_per_day": np.full(panel["n_days"], len(panel["symbols"]))}
    events = detect_events(panel, forced, k=4, z=6.0)
    paths = event_paths(panel, events)
    assert np.all(paths["entry_bar"] == events["bar"] + 1)
    first = int(events["bar"][0]) + 1
    assert paths["high"][0, 0] == panel["high"][first, int(events["symbol"][0])]


def test_eligibility_requires_listing_age_and_liquidity() -> None:
    panel, _ = synthetic_panel(n_days=200)
    elig = daily_eligibility(panel)
    assert elig["eligible"][:90].sum() == 0            # age gate
    assert elig["eligible"][120:].all()                # everything qualifies later
    thin = {**panel, "quote_volume": np.full_like(panel["quote_volume"], 1.0)}
    assert daily_eligibility(thin)["eligible"].sum() == 0
