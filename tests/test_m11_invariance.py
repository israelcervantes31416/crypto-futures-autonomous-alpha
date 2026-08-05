"""The two invariance properties, pinned as permanent regressions.

MISSION-11 reimplemented freqtrade's lookahead-analysis and recursive-analysis designs
independently (freqtrade is GPL-3.0; concepts only, no code copied or linked). D-050 recorded
that the truncation test passes bit-exactly and D-051 that the history-length test is
decision-invariant while not bitwise-invariant, for a verified floating-point reason.

These tests exist so that a future change which breaks either property is caught here rather
than discovered as an inexplicable divergence between backtest and shadow.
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

import claude_m11_invariance_audit as M  # noqa: E402
from claude_l041_cascade_events import VOL_MIN_COUNT, VOL_WINDOW, _rolling_std_excluding  # noqa: E402

AUDIT = REPO / "artifacts" / "results" / "m11_invariance_audit.json"
SOURCE_AUDIT = REPO / "artifacts" / "results" / "m11_external_source_audit.json"
MATRIX = REPO / "artifacts" / "results" / "m11_opportunity_matrix.json"


def _series(n: int = 4000, seed: int = 5) -> np.ndarray:
    rng = np.random.default_rng(seed)
    steps = rng.normal(0.0, 0.004, size=(n, 2))
    steps[1500, 0] = -0.09          # a dislocation, so events actually fire
    return 100.0 * np.exp(np.cumsum(steps, axis=0))


# ------------------------------------------------------------------ the properties themselves

def test_truncating_the_future_cannot_change_the_past() -> None:
    """The leakage property. Any difference here means a value at t used data after t."""
    close = _series()
    cut = 3000
    sig_full, z_full = M.sigma_and_z(close, M.K_BARS)
    sig_cut, z_cut = M.sigma_and_z(close[:cut], M.K_BARS)
    for full, part, name in ((sig_full[:cut], sig_cut, "sigma"), (z_full[:cut], z_cut, "z")):
        both = np.isfinite(full) & np.isfinite(part)
        assert both.sum() > 1000, f"{name}: too few overlapping values to be meaningful"
        assert np.array_equal(full[both], part[both]), f"{name} changed when the future was removed"


def test_a_deliberately_leaky_statistic_is_caught() -> None:
    """The test must be able to FAIL, or passing means nothing.

    The leak used here is full-sample normalisation -- dividing by a statistic computed over the
    whole array -- which is the leak that actually happens in practice, e.g. z-scoring with a
    full-sample mean and standard deviation. It perturbs EVERY value, so it lands squarely in the
    overlapping region the truncation test compares.
    """
    close = _series()
    cut = 3000

    def leaky(c: np.ndarray) -> np.ndarray:
        """Normalise by the FULL-SAMPLE mean: every value depends on the entire array."""
        return c / c.mean(axis=0)

    full = leaky(close)[:cut]
    part = leaky(close[:cut])
    both = np.isfinite(full) & np.isfinite(part)
    assert both.sum() > 100
    assert not np.array_equal(full[both], part[both]), (
        "the truncation test failed to detect full-sample normalisation, so it would not detect "
        "a real leak")


def test_the_truncation_test_reach_is_bounded_and_the_audit_records_it() -> None:
    """A boundary-only leak hides where the truncated series has no value at all.

    A centred window leaks only in the final `half` bars before the cut -- and there the
    truncated computation is NaN, so the difference never enters the overlap. The truncation
    comparison alone cannot see it; what exposes it is the count of values finite ONLY in the
    full run, which the audit's compare() records as finite_only_in_full. Pinning this so the
    limitation stays visible rather than being mistaken for coverage.
    """
    close = _series()
    cut = 3000
    half = 50

    def centred(c: np.ndarray) -> np.ndarray:
        out = np.full(c.shape, np.nan)
        for t in range(half, c.shape[0] - half):
            out[t] = c[t - half:t + half].mean(axis=0)
        return out

    full = centred(close)[:cut]
    part = centred(close[:cut])
    both = np.isfinite(full) & np.isfinite(part)
    assert np.array_equal(full[both], part[both]), "expected the overlap to look clean"
    only_full = int((np.isfinite(full) & ~np.isfinite(part)).sum())
    assert only_full >= half, (
        "the boundary signal must be present, since it is the only thing that reveals this leak")
    result = M.compare(full, part, "centred_window")
    assert result["verdict"] == "INVARIANT"
    assert result["finite_only_in_full"] == only_full


def test_history_length_changes_values_only_within_float_tolerance() -> None:
    """D-051: origin movement perturbs values at the 1e-5 level, never more."""
    close = _series(n=6000)
    offset = 1200
    sig_full, z_full = M.sigma_and_z(close, M.K_BARS)
    sig_part, z_part = M.sigma_and_z(close[offset:], M.K_BARS)
    first = offset + VOL_WINDOW + M.K_BARS
    a = slice(first, close.shape[0])
    b = slice(first - offset, close.shape[0] - offset)
    for full, part, tol, name in ((sig_full[a], sig_part[b], M.FLOAT_TOLERANCE_SIGMA, "sigma"),
                                  (z_full[a], z_part[b], M.FLOAT_TOLERANCE_Z, "z")):
        both = np.isfinite(full) & np.isfinite(part)
        if both.sum() == 0:
            continue
        assert np.abs(full[both] - part[both]).max() <= tol, (
            f"{name} moved more than the declared float tolerance when the origin shifted")


def test_the_cumsum_path_matches_a_direct_per_window_reference() -> None:
    """The evidence behind D-051: the implementation is numerically sound at a fixed origin."""
    close = _series(n=2500)[:, [0]]
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = np.full_like(close, np.nan)
        ret[1:] = np.log(close[1:] / close[:-1])
    ret[~np.isfinite(ret)] = np.nan
    fast = _rolling_std_excluding(ret, VOL_WINDOW, lag=M.K_BARS, min_count=VOL_MIN_COUNT)
    direct = np.full(ret.shape, np.nan)
    for t in range(VOL_WINDOW + M.K_BARS, ret.shape[0]):
        seg = ret[t - M.K_BARS - VOL_WINDOW:t - M.K_BARS, 0]
        good = seg[np.isfinite(seg)]
        if good.size >= VOL_MIN_COUNT:
            direct[t, 0] = good.std(ddof=0)
    both = np.isfinite(fast) & np.isfinite(direct)
    assert both.sum() > 100
    assert np.abs(fast[both] - direct[both]).max() < 1e-12, (
        "the cumulative-sum rolling std has drifted from a direct per-window computation")


def test_recomputing_at_the_same_origin_is_bit_identical() -> None:
    """Determinism: same input, same origin, same bits. D-051 rests on this."""
    close = _series(n=3000)
    first = M.sigma_and_z(close, M.K_BARS)
    second = M.sigma_and_z(close, M.K_BARS)
    for x, y in zip(first, second):
        both = np.isfinite(x) & np.isfinite(y)
        assert np.array_equal(x[both], y[both])


# ---------------------------------------------------------------- the recorded audit artifact

@pytest.mark.skipif(not AUDIT.exists(), reason="the invariance audit has not been run")
def test_recorded_audit_still_states_what_the_decisions_rest_on() -> None:
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["overall"] == "PASS"
    assert audit["test_a_truncation_invariance"]["verdict"] == "INVARIANT"
    for row in audit["test_a_truncation_invariance"]["arrays"]:
        assert row["max_abs_diff"] == 0.0, "D-050 claims bit-exactness; the artifact must show it"
    b = audit["test_b_history_length_invariance"]
    assert b["decision_invariant"] is True
    assert b["bitwise_invariant"] is False, (
        "D-051 records that bitwise invariance FAILS; if it now passes, the decision record is stale")
    for row in b["rows"]:
        assert row["event_flips"] == 0
    assert audit["test_b2_eligibility_declared_exception"]["verdict"] == "NOT_INVARIANT_AS_EXPECTED"


@pytest.mark.skipif(not AUDIT.exists(), reason="the invariance audit has not been run")
def test_the_gpl_source_is_recorded_as_concepts_only() -> None:
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    prov = audit["external_provenance"]
    assert prov["license"] == "GPL-3.0"
    assert "CONCEPTS ONLY" in prov["handling"]
    assert "No code copied" in prov["handling"]
    assert len(prov["commit_sha"]) == 40


# --------------------------------------------------------------- the mission's own provenance

def test_every_mission11_source_has_sha_licence_and_a_decision() -> None:
    audit = json.loads(SOURCE_AUDIT.read_text(encoding="utf-8"))
    ids = {s["id"] for s in audit["sources"]}
    assert ids == {"freqtrade", "ccxt", "hummingbot", "tradingagents"}
    for src in audit["sources"]:
        assert len(src["commit_sha"]) == 40
        assert src["license"]
        assert src["decision"]
        assert src["what_it_actually_is"], "each source needs a plain statement of what it IS"


def test_the_gpl_gate_is_explicit_and_the_untrusted_content_was_checked() -> None:
    audit = json.loads(SOURCE_AUDIT.read_text(encoding="utf-8"))
    ft = next(s for s in audit["sources"] if s["id"] == "freqtrade")
    assert "GPL" in ft["license"]
    assert "INCOMPATIBLE" in ft["license_verdict"].upper()
    handling = audit["untrusted_content_handling"]
    assert "Inspect, never obey" in handling["rule"]
    assert "BENIGN" in handling["found"]["ccxt"]
    assert handling["found"]["tradingagents"]


def test_the_audit_rejects_things_and_names_what_we_already_surpass() -> None:
    matrix = json.loads(MATRIX.read_text(encoding="utf-8"))
    assert matrix["counts"]["REJECT"] >= 5, "an audit of four production systems that rejects little has not been adversarial"
    assert len(matrix["already_surpassed_by_our_system"]) >= 4
    assert len(matrix["new_hypotheses"]) >= 3
    # No external item may be classed as an alpha source.
    for row in matrix["rows"]:
        assert "alpha" not in str(row.get("bottleneck", "")).lower()


def test_the_positionbook_correction_is_recorded() -> None:
    """We were asked to compare against a component we do not have. The absence is the finding."""
    audit = json.loads(SOURCE_AUDIT.read_text(encoding="utf-8"))
    fix = audit["correction_to_the_users_framing"]
    assert "PositionBook" in fix["what_was_said"]
    assert "NO component called PositionBook" in fix["the_correction"]
    assert "reconcile_fills" in fix["the_correction"]
