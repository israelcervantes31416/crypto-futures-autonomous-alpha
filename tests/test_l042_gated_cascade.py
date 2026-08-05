"""Lineage-042's two load-bearing claims, and the sleeve's safety invariants.

The gate must be causal -- an expanding quantile that could have been computed in 2020 -- and
the loss bound must come from tightening the stop rather than shrinking the position, because
shrinking the position is exactly what inverted the alpha weighting in the parent lineage.
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from claude_l042_magnitude_gated_cascade import (  # noqa: E402
    MAX_STOP, MIN_PRIOR_EVENTS, causal_gate, max_statistic_p_value,
    studentised_max_statistic,
)
from runtime import cascade_sleeve  # noqa: E402


def events_from(dislocations: list[float]) -> dict:
    d = np.asarray(dislocations, dtype=float)
    return {"bar": np.arange(d.size, dtype=np.int64) * 1000,
            "symbol": np.zeros(d.size, dtype=np.int64),
            "dislocation": -np.abs(d)}


def test_gate_refuses_to_fire_before_it_has_history() -> None:
    events = events_from([0.05] * (MIN_PRIOR_EVENTS - 1))
    passes, threshold = causal_gate(events, 0.80)
    assert not passes.any()
    assert not np.isfinite(threshold).any()


def test_gate_is_causal_and_cannot_see_later_events() -> None:
    """A huge dislocation at the end must not raise the threshold applied before it."""
    early = [0.03 + 0.0001 * i for i in range(MIN_PRIOR_EVENTS + 50)]
    base = events_from(early)
    with_monster = events_from(early + [5.0])
    passes_base, threshold_base = causal_gate(base, 0.80)
    passes_monster, threshold_monster = causal_gate(with_monster, 0.80)
    n = len(early)
    assert np.allclose(threshold_base[np.isfinite(threshold_base)],
                       threshold_monster[:n][np.isfinite(threshold_monster[:n])])
    assert np.array_equal(passes_base, passes_monster[:n])


def test_gate_admits_roughly_the_declared_tail_fraction() -> None:
    rng = np.random.default_rng(3)
    d = np.abs(rng.lognormal(mean=-3.0, sigma=0.6, size=4000))
    passes, _ = causal_gate(events_from(list(d)), 0.80)
    scored = passes[MIN_PRIOR_EVENTS:]
    assert 0.13 < scored.mean() < 0.27


def test_stop_cap_bounds_the_loss_without_shrinking_the_position() -> None:
    """The whole sizing thesis: notional stays fixed and the STOP is what gets capped."""
    d = np.array([0.05, 0.15, 0.60])
    stop = np.minimum(1.0 * d, MAX_STOP)
    assert stop.tolist() == [0.05, 0.15, MAX_STOP]
    notional_fraction = 0.20
    risk = notional_fraction * stop
    assert risk.max() == pytest.approx(notional_fraction * MAX_STOP)
    # Risk parity would have done the opposite: the biggest dislocation gets the tiniest size.
    risk_parity_notional = 0.005 / d
    assert risk_parity_notional[0] > risk_parity_notional[-1] * 10


def test_studentised_max_statistic_has_power_where_the_raw_one_does_not() -> None:
    """A quiet real signal beside one wildly noisy column.

    The raw-mean maximum is dominated by the noisy column, whose resampled mean is symmetric
    about zero with a standard error hundreds of times the signal's whole mean -- so the
    p-value collapses toward a coin flip regardless of how strong the signal is. That is the
    pathology: not conservatism, but blindness. Studentising restores the power.
    """
    rng = np.random.default_rng(11)
    n = 800
    signal = rng.normal(0.001, 0.0015, size=n)          # t of roughly +19
    noise = rng.normal(0.0, 0.5, size=n)                # same mean, 300x the scale
    matrix = np.column_stack([noise, signal])
    raw = max_statistic_p_value(matrix, float(signal.mean()), rng, draws=200)
    student = studentised_max_statistic(matrix, 1, rng, draws=200)
    assert raw["p_value"] > 0.30, "the raw maximum should be near a coin flip here"
    assert student["p_value"] < 0.10
    assert raw["p_value"] > 10.0 * student["p_value"]


# ------------------------------------------------------------------- the prospective sleeve

def test_the_sleeve_has_no_order_path_at_all() -> None:
    source = (REPO / "runtime" / "cascade_sleeve.py").read_text(encoding="utf-8")
    for forbidden in ("submit_order", "place_order", "POST", "newOrder", "/fapi/v1/order"):
        assert forbidden not in source, f"{forbidden!r} must not appear in a shadow sleeve"


def test_the_sleeve_refuses_sealed_dates() -> None:
    from runtime.marketdata import SealViolation
    with pytest.raises(SealViolation):
        cascade_sleeve.build_15m_panel(["BTCUSDT"], date(2026, 6, 1), date(2026, 6, 30))


def test_frozen_configuration_matches_the_contract() -> None:
    """The forward rule must be the rule that was measured, not a nearby one."""
    import json
    contract = json.loads((REPO / "artifacts" / "freezes"
                           / "m09_lineage_042_magnitude_gated_cascade_development_contract.json"
                           ).read_text(encoding="utf-8"))
    frozen = contract["configuration_inherited_from_the_parent_and_not_re_searched"]
    assert cascade_sleeve.K_BARS == frozen["K_bars"]
    assert cascade_sleeve.Z_THRESHOLD == frozen["Z_threshold"]
    assert cascade_sleeve.HORIZON_BARS == frozen["horizon_bars"]
    assert cascade_sleeve.MAX_STOP == contract["grid"]["MAX_STOP"]
    assert cascade_sleeve.ENTRY_OFFSET_BARS == contract["grid"]["primary_entry_offset"]
    assert cascade_sleeve.NOTIONAL_FRACTION in contract["grid"]["notional_fraction_ladder"]


def test_settlement_resolves_the_three_outcomes_on_a_known_path() -> None:
    n_bars = cascade_sleeve.BARS_PER_DAY * 2
    panel = {"symbols": ["XUSDT"], "n_days": 2,
             "bar_ms": np.arange(n_bars, dtype=np.int64) * cascade_sleeve.BAR_MS,
             "open": np.full((n_bars, 1), 100.0), "close": np.full((n_bars, 1), 100.0),
             "high": np.full((n_bars, 1), 100.0), "low": np.full((n_bars, 1), 100.0),
             "quote_volume": np.full((n_bars, 1), 1e6)}
    event = {"symbol": "XUSDT", "column": 0, "decision_bar": 10, "entry_bar": 12,
             "entry_price": 100.0, "target_distance": 0.05, "stop_distance": 0.05,
             "dislocation": -0.05, "dislocation_abs": 0.05}

    timeout = cascade_sleeve.settle(panel, event)
    assert timeout["exit_reason"] == "TIMEOUT"
    assert timeout["gross_return"] == pytest.approx(0.0)
    assert timeout["net_return"] == pytest.approx(-cascade_sleeve.ROUND_TRIP_COST)

    won = {k: v.copy() if isinstance(v, np.ndarray) else v for k, v in panel.items()}
    won["high"][14, 0] = 106.0
    out = cascade_sleeve.settle(won, event)
    assert out["exit_reason"] == "TARGET"
    assert out["gross_return"] == pytest.approx(0.05)

    lost = {k: v.copy() if isinstance(v, np.ndarray) else v for k, v in panel.items()}
    lost["low"][13, 0] = 94.0
    out = cascade_sleeve.settle(lost, event)
    assert out["exit_reason"] == "STOP"
    assert out["gross_return"] == pytest.approx(-0.05)

    straddle = {k: v.copy() if isinstance(v, np.ndarray) else v for k, v in panel.items()}
    straddle["high"][13, 0] = 106.0
    straddle["low"][13, 0] = 94.0
    out = cascade_sleeve.settle(straddle, event)
    assert out["exit_reason"] == "AMBIGUOUS_ADVERSE"
    assert out["gross_return"] == pytest.approx(-0.05)


def test_settlement_waits_rather_than_guessing_an_incomplete_horizon() -> None:
    n_bars = 20
    panel = {"symbols": ["XUSDT"], "n_days": 1,
             "bar_ms": np.arange(n_bars, dtype=np.int64) * cascade_sleeve.BAR_MS,
             "open": np.full((n_bars, 1), 100.0), "close": np.full((n_bars, 1), 100.0),
             "high": np.full((n_bars, 1), 100.0), "low": np.full((n_bars, 1), 100.0),
             "quote_volume": np.full((n_bars, 1), 1e6)}
    event = {"symbol": "XUSDT", "column": 0, "decision_bar": 14, "entry_bar": 16,
             "entry_price": 100.0, "target_distance": 0.05, "stop_distance": 0.05,
             "dislocation": -0.05, "dislocation_abs": 0.05}
    assert cascade_sleeve.settle(panel, event) is None


def test_the_frozen_gate_threshold_is_the_train_value_the_rule_would_have_carried() -> None:
    """Provenance guard: a drifting constant here would silently change the forward rule."""
    assert cascade_sleeve.GATE_THRESHOLD_TRAIN_Q80 == pytest.approx(0.108142, abs=1e-6)
