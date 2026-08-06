"""Pin the greenfield flow-state primitives, and prove the signal side cannot see forward.

The economic claim rests on two things being true: the flow/move pair is computed from
quantities published with the closing bar, and every trailing statistic ends strictly before
the bar it labels. The second is asserted everywhere and is worth exactly nothing until it
is tested, so the truncation-invariance test below recomputes over a shortened series and
demands bit-identical values on the shared range -- the same standard D-050 established.

`forward_return` deliberately looks forward: it is the label, not the signal. The leakage
tests therefore target sigma, thresholds and cell membership, which are the signal.
"""

from __future__ import annotations

import json
import pathlib

import numpy as np
import pytest

from greenfield.flow_state import (
    BARS_PER_DAY, QUANTILE_MIN_COUNT, SIGMA_MIN_COUNT, SIGMA_WINDOW, bar_move, classify,
    flow_imbalance, forward_return, load_panels, magnitude_bands, tercile_thresholds,
    trailing_sigma,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "artifacts" / "freezes" / "g001_absorption_impact_contract.json"
RESULT = ROOT / "artifacts" / "results" / "g001_absorption_screen.json"


def synthetic(t: int = 4000, n: int = 3, seed: int = 7) -> dict:
    rng = np.random.default_rng(seed)
    ret = rng.normal(0, 0.004, size=(t, n))
    close = 100.0 * np.exp(np.cumsum(ret, axis=0))
    open_ = close * np.exp(-ret)
    qv = rng.uniform(1e5, 1e6, size=(t, n))
    tbq = qv * rng.uniform(0.2, 0.8, size=(t, n))
    return {"open": open_, "close": close, "quote_volume": qv, "taker_buy_quote": tbq}


# --- flow imbalance ---------------------------------------------------------------------

def test_flow_imbalance_endpoints_and_midpoint():
    qv = np.array([[1000.0, 1000.0, 1000.0, 0.0]])
    tbq = np.array([[1000.0, 0.0, 500.0, 0.0]])
    ofi = flow_imbalance(qv, tbq)
    assert ofi[0, 0] == pytest.approx(1.0)      # every trade an aggressive buy
    assert ofi[0, 1] == pytest.approx(-1.0)     # every trade an aggressive sell
    assert ofi[0, 2] == pytest.approx(0.0)      # balanced
    assert np.isnan(ofi[0, 3])                  # nothing traded, undefined not zero


def test_flow_imbalance_stays_in_range():
    d = synthetic()
    ofi = flow_imbalance(d["quote_volume"], d["taker_buy_quote"])
    f = ofi[np.isfinite(ofi)]
    assert f.min() >= -1.0 - 1e-12 and f.max() <= 1.0 + 1e-12


def test_bar_move_is_log_close_over_open():
    r = bar_move(np.array([[100.0]]), np.array([[110.0]]))
    assert r[0, 0] == pytest.approx(np.log(1.1))


# --- causality of the trailing statistics -----------------------------------------------

def test_trailing_sigma_ignores_the_current_bar_and_the_future():
    """Perturbing bar t and everything after it must not change sigma at t."""
    d = synthetic()
    move = bar_move(d["open"], d["close"])
    base = trailing_sigma(move)
    t = 3000
    hacked = move.copy()
    hacked[t:] *= 50.0                        # violent change from t onward
    after = trailing_sigma(hacked)
    assert np.allclose(base[:t + 1], after[:t + 1], equal_nan=True), \
        "sigma at or before t moved when only t and later changed"


def test_tercile_thresholds_ignore_the_current_day_and_the_future():
    d = synthetic()
    x = np.abs(bar_move(d["open"], d["close"]))
    lo, hi = tercile_thresholds(x)
    day_start = (3000 // BARS_PER_DAY) * BARS_PER_DAY
    hacked = x.copy()
    hacked[day_start:] *= 100.0
    lo2, hi2 = tercile_thresholds(hacked)
    end = day_start + BARS_PER_DAY            # thresholds hold across the whole day
    assert np.allclose(lo[:end], lo2[:end], equal_nan=True)
    assert np.allclose(hi[:end], hi2[:end], equal_nan=True)


def test_truncation_invariance_of_the_signal_side():
    """Recompute over a truncated series; shared bars must be bit-identical.

    This is the whole-pipeline leakage test, applied to the greenfield signal rather than
    asserted about it. If a value at time t changed because later data existed, it leaks.
    """
    d = synthetic(t=6000)
    cut = 4500
    move_full = bar_move(d["open"], d["close"])
    ofi_full = flow_imbalance(d["quote_volume"], d["taker_buy_quote"])
    sig_full = trailing_sigma(move_full)
    with np.errstate(invalid="ignore", divide="ignore"):
        z_full = move_full / sig_full
    cells_full = classify(ofi_full, z_full)

    move_cut = bar_move(d["open"][:cut], d["close"][:cut])
    ofi_cut = flow_imbalance(d["quote_volume"][:cut], d["taker_buy_quote"][:cut])
    sig_cut = trailing_sigma(move_cut)
    with np.errstate(invalid="ignore", divide="ignore"):
        z_cut = move_cut / sig_cut
    cells_cut = classify(ofi_cut, z_cut)

    assert np.array_equal(sig_full[:cut], sig_cut, equal_nan=True), "sigma leaks"
    assert np.array_equal(z_full[:cut], z_cut, equal_nan=True), "z_move leaks"
    for name in ("ABSORPTION", "VACUUM", "MOVE_WITHOUT_FLOW", "QUIET"):
        assert np.array_equal(cells_full[name]["mask"][:cut], cells_cut[name]["mask"]), \
            f"cell membership leaks for {name}"


# --- the grid ---------------------------------------------------------------------------

def test_magnitude_bands_split_roughly_into_terciles():
    rng = np.random.default_rng(3)
    x = rng.uniform(-1, 1, size=(20000, 2))
    hi, lo = magnitude_bands(x)
    valid = np.isfinite(x) & (np.arange(x.shape[0])[:, None] >= QUANTILE_MIN_COUNT + BARS_PER_DAY)
    assert 0.28 < hi[valid].mean() < 0.40
    assert 0.28 < lo[valid].mean() < 0.40
    assert not (hi & lo).any(), "a bar cannot be in both the top and bottom tercile"


def test_declared_sides_match_the_contract():
    """The side of every cell is fixed by the contract, not chosen in code."""
    c = json.loads(CONTRACT.read_text(encoding="utf-8"))["cells_declared_in_advance"]
    assert "AGAINST the aggressor" in c["ABSORPTION"]["declared_side"]
    assert "WITH the aggressor" in c["VACUUM"]["declared_side"]
    assert "AGAINST the move" in c["MOVE_WITHOUT_FLOW"]["declared_side"]
    assert c["QUIET"]["declared_side"] == "FLAT, reported as a null cell"

    ofi = np.array([[0.9, -0.9]])
    z = np.array([[0.01, 0.01]])
    cells = classify(ofi, z)
    # sides are sign functions of the state, independent of whether the mask fired here
    assert cells["ABSORPTION"]["side"][0, 0] == -1.0   # heavy buying -> take the other side
    assert cells["ABSORPTION"]["side"][0, 1] == +1.0
    assert cells["VACUUM"]["side"][0, 0] == +1.0       # go with the aggressor
    assert (cells["QUIET"]["side"] == 0).all()         # declared FLAT


def test_cells_are_mutually_exclusive():
    d = synthetic(t=8000)
    move = bar_move(d["open"], d["close"])
    ofi = flow_imbalance(d["quote_volume"], d["taker_buy_quote"])
    with np.errstate(invalid="ignore", divide="ignore"):
        z = move / trailing_sigma(move)
    cells = classify(ofi, z)
    stack = np.stack([cells[k]["mask"] for k in
                      ("ABSORPTION", "VACUUM", "MOVE_WITHOUT_FLOW", "QUIET")])
    assert stack.sum(axis=0).max() <= 1, "the four corner cells overlap"


# --- entry and exit ---------------------------------------------------------------------

def test_forward_return_enters_at_the_next_open():
    """A decision at the close of t is filled at the open of t+1, exited h bars later."""
    open_ = np.array([[100.0], [101.0], [102.0], [103.0], [104.0]])
    r1 = forward_return(open_, 1)
    assert r1[0, 0] == pytest.approx(np.log(102.0 / 101.0))   # from open[1] to open[2]
    r2 = forward_return(open_, 2)
    assert r2[0, 0] == pytest.approx(np.log(103.0 / 101.0))
    assert np.isnan(r1[-1, 0]) and np.isnan(r2[-2, 0])        # no exit price available


def test_forward_return_never_uses_the_decision_bar_price():
    open_ = np.arange(1, 51, dtype=float).reshape(-1, 1)
    base = forward_return(open_, 4)
    hacked = open_.copy()
    hacked[10] = 9999.0                # the decision bar's own open
    after = forward_return(hacked, 4)
    # index 9 enters at open[10], so it MUST change; index 10 enters at open[11] and must not
    assert not np.isclose(base[9, 0], after[9, 0])
    assert np.isclose(base[10, 0], after[10, 0])


# --- panel assembly ---------------------------------------------------------------------

def test_load_panels_flattens_day_major_into_contiguous_time(tmp_path):
    days, syms, bars = 3, 2, BARS_PER_DAY
    close = np.arange(days * syms * bars, dtype=np.float32).reshape(days, syms, bars)
    kw = {f: close for f in ("open", "high", "low", "quote_volume", "taker_buy_quote")}
    p = tmp_path / "panel.npz"
    np.savez(p, day_ms=np.arange(days) * 86_400_000,
             symbols=np.array(["AAA", "BBB"]), bars_per_day=bars, close=close, **kw)
    panel = load_panels([p])
    assert panel["close"].shape == (days * bars, syms)
    assert panel["symbols"] == ["AAA", "BBB"]
    # bar 0 of day 1 must follow bar 95 of day 0 for symbol 0
    assert panel["close"][bars - 1, 0] == close[0, 0, bars - 1]
    assert panel["close"][bars, 0] == close[1, 0, 0]
    assert panel["day_index"][bars] == 1


def test_load_panels_refuses_to_splice_mismatched_day_axes(tmp_path):
    def write(path, days, name):
        a = np.zeros((days, 1, BARS_PER_DAY), dtype=np.float32)
        kw = {f: a for f in ("open", "high", "low", "close", "quote_volume", "taker_buy_quote")}
        np.savez(path, day_ms=np.arange(days), symbols=np.array([name]),
                 bars_per_day=BARS_PER_DAY, **kw)
    write(tmp_path / "a.npz", 3, "AAA")
    write(tmp_path / "b.npz", 4, "BBB")
    with pytest.raises(ValueError, match="day axis"):
        load_panels([tmp_path / "a.npz", tmp_path / "b.npz"])


def test_frozen_windows_are_not_silently_editable():
    assert SIGMA_WINDOW == 672 and SIGMA_MIN_COUNT == 480
    c = json.loads(CONTRACT.read_text(encoding="utf-8"))["definitions_frozen_now"]
    assert "672" in c["trailing_sigma"] and "5760" in c["causal_quantiles"]
    assert c["entry"].startswith("the OPEN of bar t+1")


# --- the result, once it exists ---------------------------------------------------------

@pytest.mark.skipif(not RESULT.exists(), reason="G001 screen not run yet")
def test_screen_reads_its_verdict_against_the_conservative_cost():
    d = json.loads(RESULT.read_text(encoding="utf-8"))
    assert d["primary_cost_bp"] == 42.0, "the decision number must be the conservative cost"
    assert "not extrapolated" in d["cost_rule"].lower()
    assert d["split"].startswith("TRAIN")
    for cell, horizons in d["primary"].items():
        for h, s in horizons.items():
            if s.get("n"):
                assert s["net_bp"] == pytest.approx(s["gross_bp"] - 42.0, abs=1e-9)
