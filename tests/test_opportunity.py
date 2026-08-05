"""The opportunity contract must refuse the mistakes that would silently fake alpha."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from alpha_engine.opportunity import FLAT, LONG, SHORT, Opportunity, rank, write_jsonl


def make(**overrides) -> Opportunity:
    base = dict(
        lineage="TEST", model_version="v1", mechanism="test",
        symbol="BTCUSDT", decision_ts_ms=1_000_000, entry_ts_ms=1_900_000,
        direction=LONG, horizon_bars=8, bar_seconds=900,
        dislocation=-0.08, expected_return_gross=0.03, round_trip_cost=0.0042,
        net_expected_return=0.0258, target_distance=0.08, stop_distance=0.08,
        risk_fraction=0.016, notional=20_000.0, leverage=0.2, taken=True,
    )
    base.update(overrides)
    return Opportunity(**base)


def test_entry_must_be_strictly_after_the_decision() -> None:
    """The whole causal claim of this project lives in this one inequality."""
    with pytest.raises(ValueError, match="strictly after"):
        make(entry_ts_ms=1_000_000)
    with pytest.raises(ValueError, match="strictly after"):
        make(entry_ts_ms=999_999)


def test_direction_is_restricted_to_the_three_real_decisions() -> None:
    with pytest.raises(ValueError, match="FLAT, LONG or SHORT"):
        make(direction="BUY")


def test_taken_and_flat_cannot_coexist() -> None:
    with pytest.raises(ValueError, match="taken and FLAT"):
        make(direction=FLAT, taken=True)


def test_a_taken_opportunity_needs_a_position() -> None:
    with pytest.raises(ValueError, match="positive notional"):
        make(notional=0.0)


def test_distances_are_magnitudes() -> None:
    with pytest.raises(ValueError, match="cannot be negative"):
        make(stop_distance=-0.01)


def test_net_expectancy_per_day_uses_the_expected_hold_not_the_horizon() -> None:
    """A two-hour hold and an eight-bar horizon are different denominators."""
    quick = make(expected_bars_held=2.0)      # 30 minutes
    slow = make(expected_bars_held=8.0)       # 2 hours
    assert quick.net_expected_return_per_day > slow.net_expected_return_per_day
    assert slow.net_expected_return_per_day == pytest.approx(0.0258 / (8 * 900 / 86_400))


def test_utility_prices_a_big_edge_on_an_unsizeable_position_correctly() -> None:
    """Per-day expectancy alone would rank an untradeable sliver above a real position."""
    sliver = make(risk_fraction=0.0001)
    real = make(risk_fraction=0.02)
    assert sliver.net_expected_return_per_day == real.net_expected_return_per_day
    assert real.utility > sliver.utility


def test_flat_decisions_sort_last_and_are_still_recorded() -> None:
    flat = make(direction=FLAT, taken=False, notional=0.0, risk_fraction=0.0,
                decline_reason="BELOW_MAGNITUDE_GATE")
    ranked = rank([flat, make(risk_fraction=0.01), make(risk_fraction=0.03)])
    assert ranked[-1] is flat
    assert flat.utility == 0.0
    assert flat.to_record()["decline_reason"] == "BELOW_MAGNITUDE_GATE"


def test_identity_is_stable_and_direction_sensitive() -> None:
    long_id = make(direction=LONG).opportunity_id
    assert long_id == make(direction=LONG).opportunity_id
    assert long_id != make(direction=SHORT, dislocation=0.08).opportunity_id


def test_jsonl_round_trips_and_hashes_deterministically(tmp_path: Path) -> None:
    path = tmp_path / "opportunities.jsonl"
    items = [make(), make(symbol="ETHUSDT")]
    first = write_jsonl(path, items)
    second = write_jsonl(path, items)
    assert first == second
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    record = json.loads(lines[0])
    assert record["symbol"] == "BTCUSDT"
    assert record["opportunity_id"] == items[0].opportunity_id
    assert "utility" in record


def test_empty_write_is_a_valid_empty_file(tmp_path: Path) -> None:
    path = tmp_path / "empty.jsonl"
    digest = write_jsonl(path, [])
    assert path.read_text(encoding="utf-8") == ""
    assert len(digest) == 64
