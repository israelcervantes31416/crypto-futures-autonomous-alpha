"""Lineage-046: the floor arithmetic, the gapped-stop fill, and the external-provenance record.

The arithmetic is the load-bearing part of this lineage, so it is pinned. If m*(L) ever stops
equalling 0.10/L + c, the whole conclusion in D-047 changes and this test should be the thing
that notices.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

import claude_l046_leverage_floor as L  # noqa: E402

CONTRACT = (REPO / "artifacts" / "freezes"
            / "m10_lineage_046_leverage_floor_frequency_development_contract.json")
AUDIT = REPO / "artifacts" / "results" / "m10_external_source_audit.json"
MATRIX = REPO / "artifacts" / "results" / "m10_opportunity_matrix.json"


# ------------------------------------------------------------------ the floor arithmetic

def test_target_hit_returns_exactly_the_floor_on_margin() -> None:
    """The whole design rests on this identity: a target hit pays exactly +10% net on margin."""
    entry = np.array([100.0, 100.0, 100.0])
    cost = np.array([0.0042, 0.0100, 0.0020])
    for leverage in (3, 5, 10, 20):
        target, _stop, _liq = L.barrier_levels(entry, cost, leverage, 1.0)
        # net on margin at a target hit = L * (target - cost)
        net = leverage * (target - cost)
        assert np.allclose(net, L.FLOOR_NET_ON_MARGIN), (
            f"L={leverage} must pay exactly the floor at a target hit")


def test_required_move_tends_to_cost_not_to_zero() -> None:
    """The economic core of D-047: m*(L) -> c as L grows, so leverage cannot shrink it away."""
    c = 0.0042
    moves = {L_: L.FLOOR_NET_ON_MARGIN / L_ + c for L_ in (3, 5, 10, 20, 100, 100_000)}
    assert moves[3] > moves[5] > moves[10] > moves[20]
    # strictly above the cost at every finite leverage, and converging to it, never to zero
    assert all(m > c for m in moves.values())
    assert moves[100_000] == pytest.approx(c, rel=1e-3)
    assert moves[100] - c == pytest.approx(0.001, abs=1e-9)
    # the values quoted in D-047 and in the wiki page
    assert moves[5] == pytest.approx(0.0242, abs=1e-4)
    assert moves[20] == pytest.approx(0.0092, abs=1e-4)


def test_leverage_multiplies_the_sign_that_already_exists() -> None:
    """If mean gross is below cost, more leverage strictly hurts. That is the law in D-047."""
    cost = 0.0042
    for gross in (0.0013, -0.0023):        # the measured best and a measured typical cell
        nets = [leverage * (gross - cost) for leverage in (3, 5, 10, 20)]
        assert all(n < 0 for n in nets)
        assert nets == sorted(nets, reverse=True), "loss must deepen monotonically with leverage"
    # and the converse: above cost, leverage helps
    good = [leverage * (0.0100 - cost) for leverage in (3, 20)]
    assert good[1] > good[0] > 0


def test_liquidation_distance_shrinks_like_one_over_leverage() -> None:
    entry = np.array([100.0])
    for leverage, expected in ((3, 1 / 3), (5, 0.20), (10, 0.10), (20, 0.05)):
        _t, _s, liq = L.barrier_levels(entry, np.array([0.0042]), leverage, 1.0)
        assert liq[0] == pytest.approx(expected - L.MAINTENANCE_MARGIN_RATE, abs=1e-9)


# ------------------------------------------------------------- the gapped-stop fill model

def _panel(rows: list[list[float]]) -> dict:
    """One symbol, one row per bar: [open, high, low, close]."""
    arr = np.asarray(rows, dtype=np.float64)
    return {"open": arr[:, [0]], "high": arr[:, [1]], "low": arr[:, [2]],
            "close": arr[:, [3]]}


def test_a_gapped_open_below_the_stop_becomes_the_fill() -> None:
    """The measured beyond-stop loss: if the breaching bar OPENED below the stop, that is the fill."""
    # entry 100, stop 2% -> 98. The bar opens at 95, well below the stop.
    flat = _panel([[100, 100, 100, 100], [95, 96, 94, 95], [95, 95, 95, 95]])
    events = {"symbol": np.array([0])}
    res = L.resolve_with_gaps(flat, events, np.array([1]), np.array([100.0]),
                              np.array([0.02]), np.array([0.02]), np.array([0.195]), 2)
    assert res["hit_stop"][0]
    assert res["gross"][0] == pytest.approx(-0.05, abs=1e-9), "fill is the gapped open, not the stop"
    assert res["beyond_stop"][0] == pytest.approx(0.03, abs=1e-9), "3% beyond a 2% stop"


def test_no_gap_fills_at_the_stop_level_and_reports_zero_beyond() -> None:
    flat = _panel([[100, 100, 100, 100], [99.5, 99.6, 97.5, 98.5], [98, 98, 98, 98]])
    events = {"symbol": np.array([0])}
    res = L.resolve_with_gaps(flat, events, np.array([1]), np.array([100.0]),
                              np.array([0.02]), np.array([0.02]), np.array([0.195]), 2)
    assert res["hit_stop"][0]
    assert res["gross"][0] == pytest.approx(-0.02, abs=1e-9)
    assert res["beyond_stop"][0] == pytest.approx(0.0, abs=1e-12)


def test_liquidation_costs_the_whole_margin_and_is_capped_there() -> None:
    """A low reaching the liquidation distance loses 100% of margin, never more."""
    flat = _panel([[100, 100, 100, 100], [99, 99, 70, 75], [75, 75, 75, 75]])
    events = {"symbol": np.array([0])}
    res = L.resolve_with_gaps(flat, events, np.array([1]), np.array([100.0]),
                              np.array([0.02]), np.array([0.02]), np.array([0.195]), 2)
    assert res["liquidated"][0]
    net = L.net_on_margin(res, np.array([0.0042]), 5)
    assert net[0] == pytest.approx(-1.0), "a liquidation loses the margin exactly once"


def test_same_bar_straddle_resolves_adversely() -> None:
    """Unchanged project convention: a bar spanning both barriers is a stop, not a win."""
    flat = _panel([[100, 100, 100, 100], [100, 103, 97, 100], [100, 100, 100, 100]])
    events = {"symbol": np.array([0])}
    res = L.resolve_with_gaps(flat, events, np.array([1]), np.array([100.0]),
                              np.array([0.02]), np.array([0.02]), np.array([0.195]), 2)
    assert res["hit_stop"][0] and not res["hit_target"][0]


def test_target_hit_is_recorded_at_the_target_distance() -> None:
    flat = _panel([[100, 100, 100, 100], [100, 103, 99.5, 102], [102, 102, 102, 102]])
    events = {"symbol": np.array([0])}
    res = L.resolve_with_gaps(flat, events, np.array([1]), np.array([100.0]),
                              np.array([0.02]), np.array([0.02]), np.array([0.195]), 2)
    assert res["hit_target"][0]
    assert res["gross"][0] == pytest.approx(0.02, abs=1e-9)


# ----------------------------------------------------------------- nulls and corrections

def test_monte_carlo_null_matches_the_analytic_two_barrier_ratio() -> None:
    """Sanity check the reimplemented null against a case with a known answer.

    For a driftless walk with a long horizon and symmetric barriers, P(up first) -> 0.5.
    """
    rng = np.random.default_rng(7)
    sigma = np.full(400, 0.01)
    out = L.monte_carlo_first_passage(sigma, np.full(400, 0.02), np.full(400, 0.02),
                                      horizon=4000, rng=rng, paths=4000)
    assert out["p_target_null"] == pytest.approx(0.5, abs=0.05)


def test_monte_carlo_null_respects_barrier_asymmetry() -> None:
    """A nearer stop must be hit first more often, so P(target) falls below one half."""
    rng = np.random.default_rng(11)
    sigma = np.full(400, 0.01)
    symmetric = L.monte_carlo_first_passage(sigma, np.full(400, 0.02), np.full(400, 0.02),
                                            4000, rng, paths=3000)["p_target_null"]
    tight_stop = L.monte_carlo_first_passage(sigma, np.full(400, 0.02), np.full(400, 0.01),
                                             4000, rng, paths=3000)["p_target_null"]
    assert tight_stop < symmetric


def test_benjamini_hochberg_is_less_strict_than_bonferroni_but_still_bites() -> None:
    p = {f"c{i}": v for i, v in enumerate([0.001, 0.01, 0.04, 0.2, 0.5, 0.9])}
    bh = L.benjamini_hochberg(p, alpha=0.05)
    assert bh["cells"] == 6
    assert "c0" in bh["survivors"]
    assert "c4" not in bh["survivors"] and "c5" not in bh["survivors"]
    # Bonferroni at 0.05/6 = 0.0083 would keep only c0; BH keeps at least as many.
    assert bh["n_survivors"] >= 1


def test_all_p_values_high_yields_no_survivors() -> None:
    bh = L.benjamini_hochberg({f"c{i}": 0.9 for i in range(32)}, alpha=0.05)
    assert bh["n_survivors"] == 0


# ------------------------------------------------------------------ provenance discipline

def test_every_external_source_has_a_commit_and_a_licence_recorded() -> None:
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    ids = {s["id"] for s in audit["sources"]}
    assert ids == {"ml4t", "numerical", "compfin", "awesome"}
    for src in audit["sources"]:
        assert len(src["commit_sha"]) == 40, f"{src['id']} needs a full commit sha"
        assert src["license"], f"{src['id']} needs a licence field"
        assert src["decision"], f"{src['id']} needs a decision"


def test_the_agpl_source_is_marked_concepts_only() -> None:
    """The one licence that could contaminate the private core must be flagged as such."""
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    agpl = next(s for s in audit["sources"] if s["id"] == "numerical")
    assert "AGPL" in agpl["license"]
    verdict = agpl["license_verdict"].upper()
    assert "INCOMPATIBLE" in verdict
    assert "concepts only" in agpl["license_verdict"].lower()


def test_no_external_code_was_executed_and_nothing_vendored() -> None:
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    acq = audit["acquisition"]
    assert acq["not_vendored"] is True
    assert acq["no_dependencies_installed"] is True
    assert "nothing from any clone was run" in acq["no_external_code_executed"]


def test_the_injection_surface_was_checked_not_assumed() -> None:
    """awesome-quant ships CLAUDE.md/AGENTS.md; the audit must record that it was inspected."""
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    finding = audit["supply_chain_hygiene_finding"]
    assert "CLAUDE.md" in finding["what"]
    assert finding["verdict"].startswith("BENIGN")
    assert "data, never instruction" in finding["standing_rule_confirmed"]


def test_P_versus_Q_separation_names_a_concrete_instance() -> None:
    """Asserting the separation is cheap; naming the caught instance is the real record."""
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    pq = audit["P_versus_Q_separation"]
    caught = " ".join(pq["concrete_instances_caught"])
    assert "Merton" in caught and "compensator" in caught
    assert "Kept the jump structure, deleted the drift." in caught


def test_nothing_external_was_adopted_as_an_alpha_source() -> None:
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    sep = audit["pricing_versus_prediction_separation"]
    assert "Not one of them is an alpha source" in sep["the_distinction_that_matters"]
    matrix = json.loads(MATRIX.read_text(encoding="utf-8"))
    counts = matrix["counts"]
    assert counts["REJECT"] >= 3, "an audit that rejects nothing has not been adversarial"
    assert len(matrix["new_or_improved_hypotheses"]) >= 3


def test_contract_declares_the_arithmetic_the_code_implements() -> None:
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    arith = contract["the_arithmetic_declared_up_front"]
    assert arith["required_underlying_move_for_the_floor"].startswith("m*(L) = 0.10/L + c")
    worked = arith["worked_values_at_c_equal_0.0042"]
    assert worked["L_5"] == pytest.approx(0.0242, abs=1e-4)
    assert L.FLOOR_NET_ON_MARGIN == 0.10
    assert L.MAINTENANCE_MARGIN_RATE == 0.005
    assert set(L.LEVERAGE_GRID) == {3, 5, 10, 20}
