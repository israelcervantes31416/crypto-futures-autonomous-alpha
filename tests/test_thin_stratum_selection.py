"""The thin-stratum selection rule, tested for the ways it could silently cheat.

Two failure modes matter more than the rest, and both have precedent in this project:

  LOOKAHEAD   ranking on volume that includes the decision month would be a peek. The rule must
              use only data strictly before each month start.
  SURVIVAL    filtering to names that lived long enough is exactly what biased the earlier
              80-symbol extension. The rule must keep delisted names, and the acquired panel
              must actually show them terminating.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

import claude_thin_stratum_acquire as acq  # noqa: E402

MANIFEST = REPO / "artifacts" / "results" / "m09_thin_stratum_acquisition_manifest.json"
CONTRACT = (REPO / "artifacts" / "freezes"
            / "m09_lineage_044_thin_stratum_cascade_development_contract.json")


def test_seal_and_consumed_split_are_refused_in_code() -> None:
    """Convention is not a guard. The 2025 split and the 2026H1 seal must raise."""
    with pytest.raises(SystemExit):
        acq.guard(date(2025, 1, 1))
    with pytest.raises(SystemExit):
        acq.guard(date(2026, 3, 1))
    acq.guard(date(2024, 12, 31))          # inside DEVELOPMENT, must not raise


def test_no_survival_filter_constant_exists_anywhere() -> None:
    """A minimum-live-days constant is the defect that biased the 80-symbol extension."""
    source = (REPO / "tools" / "claude_thin_stratum_acquire.py").read_text(encoding="utf-8")
    for forbidden in ("MIN_LIVE_DAYS", "min_live_days", "alive_at_end", "MIN_HISTORY_DAYS"):
        assert forbidden not in source, f"{forbidden!r} would be a survival filter"


def test_ranking_never_touches_an_outcome() -> None:
    """The selector may read volume and listing dates. It may not read prices as returns."""
    source = (REPO / "tools" / "claude_thin_stratum_acquire.py").read_text(encoding="utf-8")
    body = source.split("def select_stratum")[1].split("def _fetch")[0]
    for forbidden in ("return_", "pnl", "sharpe", "np.log(close", "/ close["):
        assert forbidden not in body, f"select_stratum must not compute {forbidden!r}"


def test_declared_constants_match_the_contract() -> None:
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    rule = contract["part_1_acquisition"]["point_in_time_selection_rule"]
    assert rule["declared_stratum"] == "ranks 21 to 60"
    assert acq.STRATUM_FIRST_RANK == 21
    assert acq.STRATUM_LAST_RANK == 60
    assert acq.MIN_LISTING_AGE_DAYS == 90
    assert acq.MIN_MEDIAN_DAILY_QUOTE == 5_000_000.0
    assert acq.LIQUIDITY_WINDOW_DAYS == 30


def test_the_contract_records_its_own_cost_correction() -> None:
    """The 0.176 misstatement must stay visible, with the replacement named."""
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    corrections = contract["corrections_after_declaration"]
    assert len(corrections) >= 1
    fix = corrections[0]
    assert "0.176" in fix["what_was_wrong"]
    assert "0.6555" in fix["what_replaces_it"], "the replacement slope must be named"
    assert "liquidity" in fix["what_replaces_it"].lower()
    assert fix["made_before_any_economic_result"] is True
    # The original wrong clause is deliberately NOT edited out.
    original = contract["part_2_experiment"]["cost_model_must_be_harsher_here_and_here_is_how"]
    assert "0.176" in original["declared_solution"]


@pytest.mark.skipif(not MANIFEST.exists(), reason="acquisition has not run")
def test_manifest_records_a_clean_checksum_verified_acquisition() -> None:
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    by_status = man["acquisition"]["by_status"]
    assert by_status.get("checksum_mismatch", 0) == 0
    assert by_status.get("no_checksum", 0) == 0
    assert by_status.get("verified", 0) > 4000
    assert man["selection_rule"]["survival_filter"].startswith("NONE")


@pytest.mark.skipif(not MANIFEST.exists(), reason="acquisition has not run")
def test_delisted_names_are_present_and_actually_terminate() -> None:
    """The survivorship claim has to be true in the data, not just in the prose."""
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    kept = man["selected"]["terminated_inside_window_and_kept"]
    assert len(kept) >= 15, "a point-in-time stratum over five years must contain delistings"
    acquired = set(man["selected"]["acquired"])
    assert set(kept) <= acquired, "every terminated name must have been acquired, not skipped"
    panel = REPO / man["panel"]["path"]
    if not panel.exists():
        pytest.skip("panel not built")
    with np.load(panel, allow_pickle=True) as source:
        symbols = [str(s) for s in source["symbols"]]
        close = source["close"]
    n_days = close.shape[0]
    checked = 0
    for name in ("BZRXUSDT", "BTTUSDT", "DODOUSDT"):
        if name not in symbols:
            continue
        printed = np.isfinite(close[:, symbols.index(name), :]).any(axis=1)
        last = int(np.flatnonzero(printed)[-1])
        assert last < n_days - 200, f"{name} should terminate well before the window end"
        checked += 1
    assert checked >= 2, "expected at least two known delistings in the panel"


@pytest.mark.skipif(not MANIFEST.exists(), reason="acquisition has not run")
def test_point_in_time_membership_is_stored_and_non_trivial() -> None:
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    panel = REPO / man["panel"]["path"]
    if not panel.exists():
        pytest.skip("panel not built")
    with np.load(panel, allow_pickle=True) as source:
        membership = source["stratum_membership"]
    assert membership.dtype == bool
    fraction = membership.mean()
    assert 0.0 < fraction < 1.0, "membership must be neither empty nor everything"
    per_day = membership.sum(axis=1)
    width = acq.STRATUM_LAST_RANK - acq.STRATUM_FIRST_RANK + 1
    assert per_day.max() <= width, "the band cannot hold more names than its own width"
    # The measured shortfall that made A1 fail is a property worth pinning down.
    assert per_day.mean() < width, "the band is known to run partly empty; see D-045"
