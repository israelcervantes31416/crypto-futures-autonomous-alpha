"""The economic floor is a promotion gate, so it gets tested like one.

A floor that can be read charitably is not a floor. These tests fix the two ways it could
quietly stop binding: a clause silently passing when it should fail, and the mandate's numbers
drifting away from the mission document that carries the user's words.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

import claude_economic_floor_audit as floor  # noqa: E402

MISSION = (REPO / "docs" / "missions"
           / "MISSION_09_CRYPTO_OPPORTUNITY_ENGINE_PARADIGM_RESET.md")


def test_floor_constants_match_the_user_mandate_in_the_mission() -> None:
    """The numbers in code must be the numbers in the mandate, not near them."""
    text = MISSION.read_text(encoding="utf-8")
    assert "### 2.3 Floor económico vinculante" in text
    assert "+10% neto sobre margen" in text
    assert "1,000% anual permanece como stretch target aspiracional" in text
    assert floor.TARGET_FLOOR_ON_MARGIN == 0.10
    assert floor.STRETCH_TARGET_ANNUAL == 10.0


def test_the_five_binding_clauses_are_all_present_in_the_mission() -> None:
    text = MISSION.read_text(encoding="utf-8")
    for clause in ("F1", "F2", "F3", "F4", "F5"):
        assert f"**{clause} —" in text, f"{clause} must be spelled out in the mandate"


def test_audit_returns_a_verdict_for_every_clause() -> None:
    report = floor.audit_l042()
    expected = {
        "F1_target_at_least_10pct_net_on_margin",
        "F2_net_expectancy_positive",
        "F3_calibrated_probability_of_target_before_stop",
        "F4_losses_drawdown_and_ruin_controlled",
        "F5_leverage_not_used_to_dress_a_weak_signal",
        "F6_exemptions_do_not_count_as_compliance",
        "F7_stretch_target_is_not_a_floor",
    }
    assert set(report["clauses"]) == expected
    for name, clause in report["clauses"].items():
        assert clause["verdict"] in ("PASS", "FAIL", "N/A"), name


def test_l042_does_not_meet_the_floor_and_f3_is_why() -> None:
    """The measured verdict. If this ever flips, something real changed and must be explained."""
    report = floor.audit_l042()
    assert report["verdict"] == "FLOOR_NOT_MET"
    assert report["blocking_clauses"] == [
        "F3_calibrated_probability_of_target_before_stop"]
    f3 = report["clauses"]["F3_calibrated_probability_of_target_before_stop"]
    assert f3["model_emits_a_probability"] is False


def test_a_rule_with_no_probability_can_never_satisfy_f3() -> None:
    """F3 fails on definition, not on a threshold. No number repairs it."""
    report = floor.audit_l042()
    f3 = report["clauses"]["F3_calibrated_probability_of_target_before_stop"]
    assert f3["verdict"] == "FAIL"
    # The economics are favourable and must NOT be enough on their own.
    assert f3["target_hit_rate"] > f3["stop_hit_rate"]
    assert report["clauses"]["F2_net_expectancy_positive"]["verdict"] == "PASS"


def test_the_target_floor_binds_on_the_target_not_on_the_realised_mean() -> None:
    """Realised mean is +2.85%, far below 10%. F1 must still pass, and F2 must own the mean."""
    report = floor.audit_l042()
    f1 = report["clauses"]["F1_target_at_least_10pct_net_on_margin"]
    f2 = report["clauses"]["F2_net_expectancy_positive"]
    assert f1["verdict"] == "PASS"
    assert f1["min_net_target_on_margin_pct"] >= 10.0
    assert 0.0 < f2["mean_net_per_trade_pct"] < 10.0


def test_exemptions_are_recorded_as_not_counting_as_compliance() -> None:
    report = floor.audit_l042()
    f6 = report["clauses"]["F6_exemptions_do_not_count_as_compliance"]
    assert "L035_LEG_CONCENTRATION" in f6["exempt"]
    assert f6["verdict"] == "N/A", "an exemption is not a pass"


def test_stretch_target_is_never_treated_as_a_floor() -> None:
    report = floor.audit_l042()
    f7 = report["clauses"]["F7_stretch_target_is_not_a_floor"]
    assert f7["verdict"] == "N/A"
    # Observed is two orders of magnitude below the stretch target and that is not a failure.
    assert f7["observed_annualised"] < f7["stretch_target_annual"]


def test_the_floor_did_not_rescue_a_prior_refusal() -> None:
    """The floor must add grounds for refusal, never remove one."""
    report = floor.audit_l042()
    assert report["already_not_promotable_before_this_floor"] is True
    assert "289" in report["prior_reason"]


def test_committed_audit_artifact_matches_a_fresh_run() -> None:
    """A stale artifact would let the recorded verdict drift from the code's verdict."""
    path = REPO / "artifacts" / "results" / "m09_economic_floor_audit.json"
    stored = json.loads(path.read_text(encoding="utf-8"))
    fresh = floor.audit_l042()
    assert stored["audits"]["L042"]["verdict"] == fresh["verdict"]
    assert stored["audits"]["L042"]["blocking_clauses"] == fresh["blocking_clauses"]
    assert stored["floor"]["target_floor_net_on_margin"] == floor.TARGET_FLOOR_ON_MARGIN
    assert stored["floor"]["binding"] is True
