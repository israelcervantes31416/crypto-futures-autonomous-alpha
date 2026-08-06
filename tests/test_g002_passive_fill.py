"""Pin the passive-fill simulator, especially the three ways a maker backtest lies.

Each is closed by construction in the module, so each gets a test that would catch its
return: filling on a touch, dropping the signals that never filled, and assuming the exit
limit always fills. A fourth test pins the adverse same-bar resolution.

Values are hand-computed. With sigma = 1% and k = m = 0.5, the entry sits 50bp below the
close for a long and the target 50bp above the entry, so a completed maker round trip earns
exactly 50bp gross and 46bp net after two 2bp maker fees.
"""

from __future__ import annotations

import json
import pathlib

import numpy as np
import pytest

from greenfield.passive_fill import (
    HALF_SPREAD_FLOOR_BP, MAKER_FEE_BP, TAKER_FEE_BP, _first_penetration, _forward_extreme,
    aggregate, simulate_symbol,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "artifacts" / "freezes" / "g002_passive_execution_contract.json"
RESULT = ROOT / "artifacts" / "results" / "g002_passive_execution.json"

SIG = 0.01          # 1% trailing sigma
K = M = 0.5         # entry 50bp below close, target 50bp above entry
T = 20


def series(**over):
    o = np.full(T, 100.0)
    h = np.full(T, 100.0)
    l = np.full(T, 100.0)
    c = np.full(T, 100.0)
    for name, (idx, val) in over.items():
        {"o": o, "h": h, "l": l, "c": c}[name[0]][idx] = val
    return o, h, l, c


def run_one(h_over=None, l_over=None, c_over=None, hold=2, force=False, side=+1):
    o = np.full(T, 100.0)
    h = np.full(T, 100.0)
    l = np.full(T, 100.0)
    c = np.full(T, 100.0)
    for arr, over in ((h, h_over), (l, l_over), (c, c_over)):
        for i, v in (over or {}).items():
            arr[i] = v
    sides = np.zeros(T)
    sides[0] = side
    sigma = np.full(T, SIG)
    return simulate_symbol(o, h, l, c, sigma, sides, K, M, 1, hold,
                           HALF_SPREAD_FLOOR_BP, force_taker_exit=force)


# --- the arithmetic ---------------------------------------------------------------------

def test_completed_maker_round_trip_earns_fifty_gross_and_fortysix_net():
    """Filled at 50bp below the close, exited at the 50bp target, two maker fees."""
    entry = 100.0 * np.exp(-K * SIG)
    target = entry * np.exp(+M * SIG)
    r = run_one(l_over={1: entry - 0.5}, h_over={2: target + 0.5})
    assert r["filled"][0]
    assert not r["forced"][0]
    assert r["net_bp"][0] == pytest.approx(50.0 - 2 * MAKER_FEE_BP, abs=1e-6)


def test_short_side_is_symmetric():
    entry = 100.0 * np.exp(+K * SIG)
    target = entry * np.exp(-M * SIG)
    r = run_one(h_over={1: entry + 0.5}, l_over={2: target - 0.5}, side=-1)
    assert r["filled"][0]
    assert r["net_bp"][0] == pytest.approx(50.0 - 2 * MAKER_FEE_BP, abs=1e-6)


# --- lie 1: filling on a touch ----------------------------------------------------------

def test_a_touch_is_not_a_fill():
    """Price reaching the level exactly must not fill: a resting order can be behind."""
    entry = 100.0 * np.exp(-K * SIG)
    r = run_one(l_over={1: entry})               # exactly at the level, not through it
    assert not r["filled"][0]
    assert r["net_bp"][0] == 0.0


def test_penetration_by_any_amount_does_fill():
    entry = 100.0 * np.exp(-K * SIG)
    r = run_one(l_over={1: entry - 1e-9}, h_over={2: 1e6})
    assert r["filled"][0]


def test_fill_only_inside_the_declared_window():
    """The fill window is one bar, so a penetration two bars later must not count."""
    entry = 100.0 * np.exp(-K * SIG)
    r = run_one(l_over={2: entry - 0.5}, h_over={3: 1e6})
    assert not r["filled"][0]


# --- lie 2: dropping the misses ---------------------------------------------------------

def test_a_missing_exit_price_is_excluded_and_counted_never_zeroed():
    """A symbol that stops trading mid-position cannot be scored.

    The first run of this study returned NaN everywhere because such trades were scored
    anyway, and the NaN poisoned every mean. Zeroing them would be worse than excluding
    them: it would assert a flat outcome for a delisting. So they are dropped from both
    numerator and denominator, and counted.
    """
    entry = 100.0 * np.exp(-K * SIG)
    o = np.full(T, 100.0)
    h = np.full(T, 99.0)                        # target never reached -> forced close
    l = np.full(T, 100.0)
    c = np.full(T, 100.0)
    l[1] = entry - 0.5                          # fills
    c[3] = np.nan                               # the forced-exit bar has no price
    sides = np.zeros(T)
    sides[0] = +1
    r = simulate_symbol(o, h, l, c, np.full(T, SIG), sides, K, M, 1, 2,
                        HALF_SPREAD_FLOOR_BP)
    assert r["unevaluable"][0], "a trade with no exit price was scored anyway"
    assert not r["filled"][0]
    agg = aggregate([r], np.zeros(T, dtype=int))
    assert agg["signals"] == 0 and agg["unevaluable"] == 1


def test_aggregate_refuses_to_report_a_non_finite_mean():
    """The guard that would have caught the first broken run."""
    bad = {"active": np.array([True]), "filled": np.array([True]),
           "net_bp": np.array([np.nan]), "forced": np.array([False]),
           "unevaluable": np.array([False])}
    with pytest.raises(ValueError, match="non-finite"):
        aggregate([bad], np.zeros(1, dtype=int))


def test_misses_are_counted_as_zero_not_dropped():
    """A signal that never filled is a real outcome and must dilute the expectancy."""
    win = run_one(l_over={1: 100.0 * np.exp(-K * SIG) - 0.5},
                  h_over={2: 1e6})               # +46bp
    miss = run_one()                             # never filled
    agg = aggregate([win, miss], np.zeros(T, dtype=int))
    assert agg["signals"] == 2 and agg["filled"] == 1
    assert agg["fill_rate"] == pytest.approx(0.5)
    assert agg["net_bp_per_filled"] == pytest.approx(46.0, abs=1e-6)
    # per SIGNAL halves it, because the miss is carried rather than discarded
    assert agg["net_bp_per_signal"] == pytest.approx(23.0, abs=1e-6)


# --- lie 3: assuming the exit limit fills -----------------------------------------------

def test_unfilled_exit_is_force_closed_as_a_taker():
    """With hold = 2 the position is closed at c[fb + 2], which is bar 3, not bar 2."""
    entry = 100.0 * np.exp(-K * SIG)
    r = run_one(l_over={1: entry - 0.5},
                h_over={2: 99.0, 3: 99.0},        # target never reached
                c_over={3: 99.0}, hold=2)
    assert r["filled"][0] and r["forced"][0]
    expected_gross = np.log(99.0 / entry) * 1e4   # a loss, and it must be charged as one
    expected_cost = MAKER_FEE_BP + TAKER_FEE_BP + HALF_SPREAD_FLOOR_BP
    assert expected_gross < 0
    assert r["net_bp"][0] == pytest.approx(expected_gross - expected_cost, abs=1e-6)


def test_force_taker_exit_flag_removes_every_favourable_exit():
    """P5 of the contract: assume the exit limit never fills."""
    entry = 100.0 * np.exp(-K * SIG)
    target = entry * np.exp(+M * SIG)
    free = run_one(l_over={1: entry - 0.5}, h_over={2: target + 0.5}, hold=2)
    forced = run_one(l_over={1: entry - 0.5}, h_over={2: target + 0.5}, hold=2, force=True)
    assert free["net_bp"][0] > forced["net_bp"][0]
    assert forced["forced"][0]


# --- adverse same-bar resolution --------------------------------------------------------

def test_a_favourable_same_bar_exit_is_refused():
    """If the entry bar also reaches the target, the exit is assumed not to have filled."""
    entry = 100.0 * np.exp(-K * SIG)
    target = entry * np.exp(+M * SIG)
    r = run_one(l_over={1: entry - 0.5},
                h_over={1: target + 5.0},        # target reached IN the entry bar
                c_over={3: 100.0}, hold=2)
    assert r["filled"][0]
    assert r["forced"][0], "a same-bar exit was granted; that is the optimistic assumption"


# --- window helpers ---------------------------------------------------------------------

def test_forward_extreme_looks_strictly_ahead():
    x = np.array([0.0, 5.0, 1.0, 9.0, 2.0, 3.0, 4.0])
    mx = _forward_extreme(x, 2, "max")
    assert mx[0] == 5.0          # max of x[1:3]
    assert mx[1] == 9.0          # max of x[2:4]
    assert mx[2] == 9.0          # max of x[3:5]
    mn = _forward_extreme(x, 2, "min")
    assert mn[0] == 1.0


def test_first_penetration_returns_the_earliest_bar():
    level = np.full(6, 10.0)
    lows = np.array([99.0, 9.0, 8.0, 99.0, 99.0, 99.0])
    hit = _first_penetration(level, lows, 2, "below")
    assert hit[0] == 1           # lows[1] is the first strictly below
    assert hit[1] == 1           # lows[2]
    assert hit[2] == -1          # lows[3], lows[4] are above


# --- contract wiring --------------------------------------------------------------------

def test_fees_match_the_contract():
    c = json.loads(CONTRACT.read_text(encoding="utf-8"))["cost_model_frozen"]
    assert c["maker_fee_bp_per_side"] == MAKER_FEE_BP
    assert c["taker_fee_bp_per_side"] == TAKER_FEE_BP
    assert "42bp stays the conservative taker assumption" in c["why_this_is_not_a_softened_cost"]


def test_contract_makes_the_null_the_primary_object():
    c = json.loads(CONTRACT.read_text(encoding="utf-8"))
    assert "RANDOM" in c["signals_declared_in_advance"]
    assert "bid-ask bounce" in c["why_the_null_is_the_point"]
    assert "C1" in c["closure_criteria_frozen"] and "C2" in c["closure_criteria_frozen"]
    assert "not reopened" in c["closed_verdicts_are_not_reopened"].lower() or \
        "remain closed" in c["closed_verdicts_are_not_reopened"]


@pytest.mark.skipif(not RESULT.exists(), reason="G002 not run yet")
def test_result_reports_the_increment_over_random():
    d = json.loads(RESULT.read_text(encoding="utf-8"))
    assert "RANDOM" in d["primary"]
    assert d["verdict"] != "VOID_NON_FINITE_STATISTIC", "the study is broken, not negative"
    for name, r in d["primary"].items():
        if r.get("signals"):
            assert np.isfinite(r["net_bp_per_signal"]), f"{name} reported a non-finite mean"
    assert d["random_baseline_net_bp_per_signal"] == \
        pytest.approx(d["primary"]["RANDOM"]["net_bp_per_signal"])
    assert d["split"].startswith("TRAIN")
