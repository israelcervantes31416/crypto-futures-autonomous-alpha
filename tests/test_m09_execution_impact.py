"""Pin the book-walk arithmetic, the conservatism ordering, and the contract's limits.

The economic claim rests on one small piece of arithmetic -- how far a taker order reaches
into a book of known depth -- so that arithmetic is pinned against hand-computed cases
rather than against the tool's own output. Two guards matter more than the rest:

* ``marginal`` must never come out cheaper than ``uniform``, because the whole cost
  revision is only admissible while the decision statistic bounds the truth from above;
* the revision must NOT rescue the cascade family. If a future edit ever makes the revised
  cost dip under the +13.2bp gross that family measured, that is the signature of a floor
  being relaxed until a mechanism passes, and this test is here to catch it.
"""

from __future__ import annotations

import json
import pathlib

import numpy as np
import pytest

from tools.claude_m09_execution_impact_at_size import (
    BANDS, FEE_BPS_PER_SIDE, HALF_SPREAD_FLOOR_BPS, LEGACY_ROUND_TRIP_BPS,
    OPERATIVE_SIZE_CURRENT_ACCOUNT, SIZE_LADDER, incremental, walk_book,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "artifacts" / "freezes" / "m09_execution_impact_at_size_contract.json"
RESULT = ROOT / "artifacts" / "results" / "m09_execution_impact_at_size.json"
REACH = ROOT / "artifacts" / "results" / "m09_impact_stress_reach.json"
ARTIFACTS = ROOT / "artifacts" / "results" / "m09_impact_artifacts_and_capacity.json"

CASCADE_MEAN_GROSS_BP = 13.2   # D-047: the best measured mean gross per event


def flat_book(per_band: float = 1000.0, rows: int = 1) -> np.ndarray:
    return np.full((rows, BANDS), float(per_band))


def test_half_fill_of_first_band():
    """500 into a 1000-deep first band reaches 0.5% and averages 0.25%."""
    r = walk_book(flat_book(), 500.0)
    assert r["marginal"][0] == pytest.approx(50.0)
    assert r["uniform"][0] == pytest.approx(25.0)
    assert not r["infeasible"][0]


def test_exact_fill_of_first_band():
    r = walk_book(flat_book(), 1000.0)
    assert r["marginal"][0] == pytest.approx(100.0)
    assert r["uniform"][0] == pytest.approx(50.0)


def test_walks_into_the_second_band():
    """1500 fills band one and half of band two: deepest 1.5%, VWAP 0.75%."""
    r = walk_book(flat_book(), 1500.0)
    assert r["marginal"][0] == pytest.approx(150.0)
    assert r["uniform"][0] == pytest.approx(75.0)


def test_order_larger_than_the_book_is_infeasible_not_expensive():
    r = walk_book(flat_book(), 6000.0)
    assert r["infeasible"][0]
    assert np.isnan(r["marginal"][0]) and np.isnan(r["uniform"][0])


def test_marginal_never_cheaper_than_uniform():
    """The decision statistic must bound the truth from above at every size."""
    book = flat_book(rows=1)
    for q in SIZE_LADDER + [7, 999, 4999]:
        r = walk_book(book * 1e3, float(q))
        if np.isfinite(r["marginal"][0]):
            assert r["marginal"][0] >= r["uniform"][0] - 1e-9


def test_impact_is_monotone_in_size():
    book = flat_book(per_band=50_000.0)
    prev = -1.0
    for q in SIZE_LADDER:
        v = walk_book(book, float(q))["marginal"][0]
        assert v >= prev - 1e-9
        prev = v


def test_deeper_book_is_cheaper():
    thin = walk_book(flat_book(per_band=10_000.0), 5000.0)["marginal"][0]
    deep = walk_book(flat_book(per_band=10_000_000.0), 5000.0)["marginal"][0]
    assert deep < thin


def test_incremental_clamps_non_monotone_cumulative():
    """A cumulative row that goes backwards must not create negative liquidity."""
    cum = np.array([[100.0, 90.0, 300.0, 300.0, 500.0]])
    inc = incremental(cum)
    assert (inc >= 0).all()
    assert inc[0, 0] == pytest.approx(100.0)
    assert inc[0, 1] == pytest.approx(0.0)


def test_zero_depth_band_is_skipped_not_divided_by():
    inc = np.array([[0.0, 1000.0, 1000.0, 1000.0, 1000.0]])
    r = walk_book(inc, 500.0)
    assert np.isfinite(r["marginal"][0])
    # nothing available inside 1%, so the fill starts in the second band
    assert r["marginal"][0] == pytest.approx(150.0)


def test_fixed_terms_are_conservative_against_the_venue():
    """feeTier 0 taker is 5.0bp per side; the model must not undercharge it."""
    assert FEE_BPS_PER_SIDE >= 5.0
    assert HALF_SPREAD_FLOOR_BPS >= 1.0
    assert 2 * FEE_BPS_PER_SIDE + 2 * HALF_SPREAD_FLOOR_BPS == pytest.approx(13.0)


def test_contract_was_declared_before_the_first_number():
    c = json.loads(CONTRACT.read_text(encoding="utf-8"))
    assert c["declared_before_first_number"] is True
    assert "R2" in c["declared_outcome_rules"]
    r2 = c["declared_outcome_rules"]["R2"]
    assert "future" in r2.lower() and "no consumed verdict is recomputed" in r2.lower()
    # R6 must keep a failed measurement from becoming a licence to guess
    assert "VOID" in c["declared_outcome_rules"]["R6"]


@pytest.mark.skipif(not RESULT.exists(), reason="impact result not built")
def test_revision_does_not_rescue_the_cascade_family():
    """The revised cost must stay ABOVE the +13.2bp gross that family measured.

    If this ever fails, the revision has drifted into the exact failure the contract's R2
    was written to forbid: a cost lowered until a closed mechanism passes.
    """
    d = json.loads(RESULT.read_text(encoding="utf-8"))
    op = d["universe_level"][str(OPERATIVE_SIZE_CURRENT_ACCOUNT)]
    revised = op["worst_of_forward_tradeable_bp"]
    assert revised > CASCADE_MEAN_GROSS_BP, (
        f"revised cost {revised:.2f}bp fell below the {CASCADE_MEAN_GROSS_BP}bp gross; "
        "a closed verdict must not be reopened by a cost edit")
    assert revised < LEGACY_ROUND_TRIP_BPS


@pytest.mark.skipif(not RESULT.exists(), reason="impact result not built")
def test_result_records_what_it_may_not_do():
    d = json.loads(RESULT.read_text(encoding="utf-8"))
    joined = " ".join(d["binding_constraints"]).lower()
    assert "f3" in joined and "closed" in joined
    assert "042" in joined and "045" in joined and "046" in joined


@pytest.mark.skipif(not REACH.exists(), reason="stress reach not built")
def test_stress_conditioning_reports_that_it_falls_short_of_event_scale():
    """The measurement must not imply coverage it does not have."""
    d = json.loads(REACH.read_text(encoding="utf-8"))
    assert d["event_scale_abs_move"] == pytest.approx(0.08)
    assert "EXTRAPOLATED" in d["note"]


@pytest.mark.skipif(not ARTIFACTS.exists(), reason="artifact screen not built")
def test_per_side_screen_catches_the_one_sided_freak_book():
    """Regression for a real defect: a first screen summed both sides.

    ETHUSDT's worst snapshot priced a $500 round trip at 113bp on a $106M book. Summing
    the sides let a one-sided partial write hide behind a healthy opposite side. A taker
    crosses one side, so the screen must be per side.
    """
    d = json.loads(ARTIFACTS.read_text(encoding="utf-8"))
    eth = d["per_symbol"]["ETHUSDT"]["worst_snapshot_round_trip_at_500_bp"]
    assert eth["all_snapshots"] > 50.0
    assert eth["screened"] < 20.0
    assert d["per_symbol"]["ETHUSDT"]["suspect_thin_book_snapshots"] >= 1


@pytest.mark.skipif(not ARTIFACTS.exists(), reason="artifact screen not built")
def test_largest_move_is_reported_after_removing_gaps():
    """The raw maxima were gap-spanning arithmetic, and the honest figure is smaller."""
    d = json.loads(ARTIFACTS.read_text(encoding="utf-8"))
    assert d["largest_contiguous_clean_move_as_fraction_of_event_scale"] < 1.0
    for sym, row in d["per_symbol"].items():
        assert row["largest_abs_move_contiguous_and_clean"] <= row["largest_abs_move_raw"] + 1e-12


@pytest.mark.skipif(not ARTIFACTS.exists(), reason="artifact screen not built")
def test_capacity_falls_as_the_bar_tightens():
    d = json.loads(ARTIFACTS.read_text(encoding="utf-8"))
    for sym, row in d["per_symbol"].items():
        cap = row["max_notional_under_bar_usdt"]
        vals = [cap[k] for k in ("16bp", "26bp", "42bp")]
        seen = [v for v in vals if v is not None]
        assert seen == sorted(seen), f"{sym} capacity not monotone in the bar: {cap}"
