from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

import claude_l021_independent_replay as rep  # noqa: E402
from runtime import ORDER_SUBMISSION_ENABLED, SEAL_END_EXCLUSIVE  # noqa: E402
from runtime import ledger, marketdata, orders, policy, venue  # noqa: E402

L029_CONTRACT = REPO / "artifacts" / "freezes" / \
    "m03_lineage_029_dispersion_conditional_overlay_development_contract.json"


class SealGuardTests(unittest.TestCase):
    """The seal is enforced by code that raises, not by a comment or a default."""

    def test_pre_seal_date_is_refused(self) -> None:
        for day in (date(2026, 6, 30), date(2026, 1, 1), date(2025, 7, 1), date(2024, 12, 31)):
            with self.assertRaises(marketdata.SealViolation):
                marketdata.guard(day)

    def test_seal_floor_is_the_exclusive_end_of_the_sealed_scope(self) -> None:
        self.assertEqual(SEAL_END_EXCLUSIVE, "2026-07-01")
        self.assertEqual(marketdata.guard(date(2026, 7, 1)), date(2026, 7, 1))

    def test_acquire_and_build_panel_both_guard_their_range(self) -> None:
        with self.assertRaises(marketdata.SealViolation):
            marketdata.acquire(["BTCUSDT"], date(2026, 6, 1), date(2026, 7, 5))
        with self.assertRaises(marketdata.SealViolation):
            marketdata.build_panel(["BTCUSDT"], date(2026, 6, 1), date(2026, 7, 5))


class OrderGateTests(unittest.TestCase):
    """Nothing may be sent. The gate is explicit so it can be tested rather than trusted."""

    def test_gate_is_closed(self) -> None:
        self.assertFalse(ORDER_SUBMISSION_ENABLED)
        self.assertFalse(venue.gate_status()["order_submission_enabled"])

    def test_submit_order_raises_unconditionally(self) -> None:
        client = venue.DemoReadOnlyClient()
        with self.assertRaises(venue.OrderSubmissionDisabled):
            client.submit_order("BTCUSDT", "BUY", 0.001)

    def test_only_get_paths_on_the_allowlist_are_reachable(self) -> None:
        client = venue.DemoReadOnlyClient()
        for path in ("/fapi/v1/order", "/fapi/v1/allOpenOrders", "/fapi/v1/leverage"):
            with self.assertRaises(venue.VenueUnavailable):
                client._get(path, signed=True)
        self.assertEqual(venue.gate_status()["methods"], ["GET"])

    def test_mainnet_hosts_are_not_allowlisted(self) -> None:
        for host in ("https://fapi.binance.com", "https://api.binance.com"):
            self.assertNotIn(host, venue.ALLOWED_BASES)

    def test_redacted_status_never_returns_a_credential_value(self) -> None:
        blob = json.dumps(venue.redacted_status())
        self.assertNotIn("BINANCE_DEMO_API_KEY", blob)
        self.assertEqual(json.loads(blob)["values_exposed"], "none")


class LedgerChainTests(unittest.TestCase):
    """The record is the deliverable, so tampering must be detectable from the file alone."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name) / "ledger.jsonl"
        self._patch = mock.patch.object(ledger, "LEDGER", self.path)
        self._patch.start()

    def tearDown(self) -> None:
        self._patch.stop()
        self._tmp.cleanup()

    def test_empty_chain_verifies(self) -> None:
        self.assertEqual(ledger.verify(self.path)["entries"], 0)

    def test_appended_entries_chain_and_verify(self) -> None:
        a = ledger.append("INTENT", {"candidate": "X", "as_of_utc": "2026-08-04"})
        b = ledger.append("HEALTH", {"ok": True})
        self.assertEqual(b["prev_sha256"], a["entry_sha256"])
        report = ledger.verify(self.path)
        self.assertEqual(report["entries"], 2)
        self.assertEqual(report["head"], b["entry_sha256"])

    def test_editing_a_committed_entry_breaks_the_chain(self) -> None:
        ledger.append("INTENT", {"candidate": "X", "as_of_utc": "2026-08-04"})
        ledger.append("HEALTH", {"ok": True})
        rows = [json.loads(x) for x in self.path.read_text(encoding="utf-8").splitlines() if x.strip()]
        rows[0]["payload"]["candidate"] = "Y"
        self.path.write_text("\n".join(json.dumps(r, sort_keys=True) for r in rows) + "\n",
                             encoding="utf-8")
        with self.assertRaises(ledger.ChainBroken):
            ledger.verify(self.path)

    def test_deleting_an_entry_breaks_the_chain(self) -> None:
        ledger.append("INTENT", {"candidate": "X", "as_of_utc": "2026-08-04"})
        ledger.append("HEALTH", {"ok": True})
        ledger.append("HEALTH", {"ok": True, "n": 2})
        rows = [x for x in self.path.read_text(encoding="utf-8").splitlines() if x.strip()]
        self.path.write_text(rows[0] + "\n" + rows[2] + "\n", encoding="utf-8")
        with self.assertRaises(ledger.ChainBroken):
            ledger.verify(self.path)

    def test_bulky_trace_lives_outside_the_ledger_but_is_bound_in_by_digest(self) -> None:
        fat = [{"symbol": f"S{i}USDT", "slice": s, "qty": 1.0 * i, "price": 100.0 + s}
               for i in range(40) for s in range(16)]
        with mock.patch.object(ledger, "BLOBS", Path(self._tmp.name) / "traces"):
            rec = ledger.append_with_blob("SETTLEMENT", {"candidate": "L024", "days": ["2026-08-01"]},
                                          fat, "s1")
        self.assertIn("trace_sha256", rec["payload"])
        # 640 fills would be tens of kilobytes inline; the entry stays small.
        self.assertLess(len(json.dumps(rec)), 1000)
        self.assertGreater(len(json.dumps(fat)), 20_000)
        self.assertEqual(ledger.verify(self.path)["entries"], 1)

    def test_tampering_with_an_external_trace_is_detected(self) -> None:
        blobs = Path(self._tmp.name) / "traces"
        with mock.patch.object(ledger, "BLOBS", blobs), \
             mock.patch.object(ledger, "REPO", Path(self._tmp.name)):
            rec = ledger.append_with_blob("SETTLEMENT", {"candidate": "L024", "days": ["2026-08-01"]},
                                          [{"symbol": "BTCUSDT", "qty": 1.0}], "s1")
            self.assertTrue(ledger.verify_blobs(self.path)["ok"])
            target = Path(self._tmp.name) / rec["payload"]["trace_path"]
            target.write_text('[{"symbol":"BTCUSDT","qty":999.0}]', encoding="utf-8")
            report = ledger.verify_blobs(self.path)
            self.assertFalse(report["ok"])
            self.assertEqual(len(report["mismatched"]), 1)
            # The chain itself stays verifiable: the ledger does not depend on the blob.
            self.assertEqual(ledger.verify(self.path)["entries"], 1)

    def test_a_missing_trace_does_not_break_the_chain(self) -> None:
        blobs = Path(self._tmp.name) / "traces"
        with mock.patch.object(ledger, "BLOBS", blobs), \
             mock.patch.object(ledger, "REPO", Path(self._tmp.name)):
            rec = ledger.append_with_blob("SETTLEMENT", {"candidate": "L024", "days": ["2026-08-01"]},
                                          [{"a": 1}], "s1")
            (Path(self._tmp.name) / rec["payload"]["trace_path"]).unlink()
            report = ledger.verify_blobs(self.path)
            self.assertTrue(report["ok"])
            self.assertEqual(len(report["missing"]), 1)
            self.assertEqual(ledger.verify(self.path)["entries"], 1)

    def test_duplicate_intent_is_detectable(self) -> None:
        ledger.append("INTENT", {"candidate": "L024", "as_of_utc": "2026-08-04"})
        self.assertIn(("L024", "2026-08-04"), ledger.committed_intents())
        self.assertNotIn(("L024", "2026-08-05"), ledger.committed_intents())

    def test_settled_days_and_restart_state_come_from_the_ledger(self) -> None:
        ledger.append("SETTLEMENT", {"candidate": "L024", "days": ["2026-07-25", "2026-07-26"]})
        ledger.append("RECONCILIATION", {"candidate": "L024", "modeled_gross_notional": 1234.5})
        self.assertEqual(ledger.settled_days("L024"), {"2026-07-25", "2026-07-26"})
        self.assertEqual(ledger.last_state("L024")["modeled_gross_notional"], 1234.5)
        self.assertIsNone(ledger.last_state("L028"))


class GuardTests(unittest.TestCase):
    """Exposure limits fail closed: a breach halts and arms the switch, it does not clamp."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.switch = Path(self._tmp.name) / "KILL_SWITCH"
        self._patch = mock.patch.object(ledger, "KILL_SWITCH", self.switch)
        self._patch.start()

    def tearDown(self) -> None:
        self._patch.stop()
        self._tmp.cleanup()

    def test_normal_book_passes(self) -> None:
        g = ledger.Guard(100_000.0)
        report = g.check_exposure({"BTCUSDT": 6_000.0, "ETHUSDT": -6_000.0})
        self.assertTrue(report["ok"])
        self.assertFalse(self.switch.exists())

    def test_gross_breach_halts_and_arms_the_switch(self) -> None:
        g = ledger.Guard(100_000.0)
        with self.assertRaises(ledger.Halted):
            g.check_exposure({f"S{i}USDT": 10_000.0 for i in range(8)})
        self.assertTrue(self.switch.exists())

    def test_single_symbol_breach_halts(self) -> None:
        g = ledger.Guard(100_000.0)
        with self.assertRaises(ledger.Halted):
            g.check_exposure({"BTCUSDT": 20_000.0})

    def test_present_kill_switch_stops_the_tick(self) -> None:
        self.switch.write_text("manual stop", encoding="utf-8")
        with self.assertRaises(ledger.Halted):
            ledger.Guard(100_000.0).check_kill_switch()


class VenueFilterTests(unittest.TestCase):
    """Quantisation must model rejection, not silent shrinkage."""

    def setUp(self) -> None:
        self.f = venue.SymbolFilters("BTCUSDT", tick_size=0.1, step_size=0.001,
                                     min_qty=0.001, min_notional=50.0)

    def test_quantity_is_floored_to_the_step(self) -> None:
        qty, reason = self.f.quantise(0.0019, 100_000.0)
        self.assertIsNone(reason)
        self.assertAlmostEqual(qty, 0.001, places=9)

    def test_short_side_keeps_its_sign(self) -> None:
        qty, reason = self.f.quantise(-0.0019, 100_000.0)
        self.assertIsNone(reason)
        self.assertLess(qty, 0)

    def test_below_minimum_quantity_is_rejected_not_shrunk(self) -> None:
        qty, reason = self.f.quantise(0.0004, 100_000.0)
        self.assertEqual(qty, 0.0)
        self.assertEqual(reason, "below_min_qty")

    def test_below_minimum_notional_is_rejected(self) -> None:
        qty, reason = self.f.quantise(0.002, 1_000.0)
        self.assertEqual(qty, 0.0)
        self.assertEqual(reason, "below_min_notional")


class PolicyRegistryTests(unittest.TestCase):
    """Live eligibility is enforced by warmup, and a NO_PASS competitor never operates."""

    def test_the_promoted_candidate_operates_once_its_warmup_is_met(self) -> None:
        # L035 beats L024 by 22% at equal risk with the SAME warmup, so it must win the
        # selection at every history length where L024 would have been chosen.
        self.assertEqual(policy.operating_candidate(60).name, "L035_LEG_CONCENTRATION")
        self.assertEqual(policy.operating_candidate(280).name, "L035_LEG_CONCENTRATION")

    def test_promoted_candidate_carries_its_own_leg_count_and_gross(self) -> None:
        c = policy.BY_NAME["L035_LEG_CONCENTRATION"]
        self.assertEqual(c.legs_per_side, 8)
        self.assertEqual(c.gross_fraction, 0.50)
        self.assertEqual(c.warmup_days, policy.BASE_WARMUP_DAYS)
        # The superseded candidate is retained as a forward reference, not deleted.
        self.assertEqual(policy.BY_NAME["L024_HORIZON_RIDGE"].status, "SHADOW_WARMING")
        self.assertEqual(policy.BY_NAME["L024_HORIZON_RIDGE"].legs_per_side, 4)

    def test_state_candidate_takes_over_once_its_warmup_is_satisfied(self) -> None:
        self.assertEqual(policy.operating_candidate(281).name, "L028_STATE_HOLD")

    def test_no_candidate_before_the_base_warmup(self) -> None:
        for days in (10, 31, policy.BASE_WARMUP_DAYS - 1):
            with self.assertRaises(RuntimeError):
                policy.operating_candidate(days)

    def test_base_warmup_accounts_for_the_universe_rule_cascade(self) -> None:
        # The overlay needs 28 consecutive market returns, and those are medians over a
        # universe that cannot exist until 20 days of liquidity history do. Regressing
        # this to 29 would let the runtime commit books with the risk control inert.
        self.assertEqual(policy.BASE_WARMUP_DAYS, 49)
        self.assertGreater(policy.BASE_WARMUP_DAYS,
                           marketdata.POINT_IN_TIME_MIN_HISTORY + rep.RISK_WINDOW_DAYS)

    def test_a_no_pass_competitor_is_never_selected_to_operate(self) -> None:
        for days in (60, 281, 5000):
            self.assertNotEqual(policy.operating_candidate(days).status, "COMPETITOR_NO_PASS")

    def test_registry_uses_measured_risk_honest_gross(self) -> None:
        # Every registered gross must be a MEASURED risk-honest operating point, not the
        # inherited nominal. L035's 0.50 is risk-honest at eight legs (p95 drawdown 8.64%)
        # even though 0.50 at four legs was not -- the number is only meaningful with its
        # leg count, which is why they travel together on the Candidate.
        honest = {"L035_LEG_CONCENTRATION": 0.50, "L024_HORIZON_RIDGE": 0.30,
                  "L026_DISPERSION_GATE": 0.35, "L028_STATE_HOLD": 0.40,
                  "L029_S1_DISPERSION_CONDITIONAL": 0.30}
        for c in policy.REGISTRY:
            self.assertEqual(c.gross_fraction, honest[c.name])

    def test_state_dependent_candidates_declare_the_measured_warmup(self) -> None:
        for name in ("L026_DISPERSION_GATE", "L028_STATE_HOLD"):
            self.assertEqual(policy.BY_NAME[name].warmup_days, policy.STATE_WARMUP_DAYS)
        self.assertEqual(policy.BY_NAME["L024_HORIZON_RIDGE"].warmup_days, policy.BASE_WARMUP_DAYS)


class EngineRegressionTests(unittest.TestCase):
    """Every parameter added for MISSION-07 defaults to the frozen behaviour."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.panel = rep.load_panel()
        cls.idio = rep.idio_share_rank(cls.panel)

    def _l028(self, **over):
        kwargs = dict(lookback_days=14, hold_days=5, causal_volume=True,
                      state_hold={"terciles": [1 / 3, 2 / 3], "low": 0, "mid": 10, "high": 3},
                      idio_rank_cache=self.idio)
        kwargs.update(over)
        return rep.run(self.panel, rep.Scenario("BASELINE_100K"), **kwargs)

    def test_lineage_028_reproduces_its_contract(self) -> None:
        r = self._l028()
        self.assertAlmostEqual(r["annualized_return"], 0.1154, places=4)
        self.assertAlmostEqual(r["daily_sharpe"], 1.532, places=3)
        self.assertAlmostEqual(r["max_drawdown_fraction"], 0.0877, places=4)
        self.assertEqual(r["state_hold_counts"], {"0": 734, "3": 594, "10": 498})

    def test_trace_does_not_change_the_economics(self) -> None:
        plain = self._l028()
        traced = self._l028(trace=True)
        self.assertEqual(plain["total_pnl"], traced["total_pnl"])
        self.assertEqual(len(traced["_trace"]), self.panel["close"].shape[0] - 1)

    def test_trace_fill_costs_reconcile_to_the_daily_cost_line(self) -> None:
        r = self._l028(trace=True)
        fill_costs = sum(f["cost"] for row in r["_trace"] for f in row["fills"])
        # The residual is the gap-exit charge, which is not routed through a slice.
        self.assertLessEqual(fill_costs, r["cost_pnl"] + 1e-6)
        self.assertGreater(fill_costs, 0.95 * r["cost_pnl"])

    def test_unconditional_overlay_is_the_default(self) -> None:
        self.assertEqual(rep.OVERLAY_UNCONDITIONAL, "UNCONDITIONAL")
        plain = self._l028()
        explicit = self._l028(overlay_mode=rep.OVERLAY_UNCONDITIONAL)
        self.assertEqual(plain["total_pnl"], explicit["total_pnl"])

    def test_overlay_fail_closed_defaults_off_and_changes_nothing_when_off(self) -> None:
        plain = self._l028()
        explicit = self._l028(overlay_fail_closed=False)
        self.assertEqual(plain["total_pnl"], explicit["total_pnl"])

    def test_overlay_fail_closed_stands_down_during_the_overlay_warmup(self) -> None:
        # Lineage-021's rule trades from day 20 while market volatility is undefined
        # until day 28, so the risk control is inert on those days unless it fails closed.
        base = rep.run(self.panel, rep.Scenario("BASELINE_100K"), lookback_days=7, hold_days=14)
        closed = rep.run(self.panel, rep.Scenario("BASELINE_100K"), lookback_days=7, hold_days=14,
                         overlay_fail_closed=True)
        self.assertNotEqual(base["total_pnl"], closed["total_pnl"])
        self.assertGreater(closed["risk_off_days"], base["risk_off_days"])

    def test_conditional_overlay_requires_a_dispersion_state(self) -> None:
        with self.assertRaises(ValueError):
            rep.run(self.panel, rep.Scenario("BASELINE_100K"), lookback_days=14,
                    overlay_mode=rep.OVERLAY_SKIP_TOP_DISPERSION)

    def test_dispersion_raw_and_rank_agree_on_ordering(self) -> None:
        raw = rep.idio_dispersion_raw(self.panel)
        rank = rep.idio_share_rank(self.panel)
        both = np.isfinite(raw) & np.isfinite(rank)
        self.assertGreater(both.sum(), 1000)
        # The rank is a monotone transform of the raw level within its own window, so a
        # refactor that swapped one for the other would show up as a broken correlation.
        self.assertGreater(float(np.corrcoef(raw[both], rank[both])[0, 1]), 0.8)


class Lineage029ContractTests(unittest.TestCase):
    """The predeclared contract and the recorded verdict must not drift apart."""

    def setUp(self) -> None:
        self.contract = json.loads(L029_CONTRACT.read_text(encoding="utf-8"))
        self.result = json.loads(
            (REPO / "artifacts" / "results"
             / "m03_lineage_029_dispersion_conditional_overlay.json").read_text(encoding="utf-8"))

    def test_contract_declares_zero_new_free_parameters(self) -> None:
        self.assertEqual(
            self.contract["specifications_declared_ex_ante"]["new_free_parameters_introduced"], 0)

    def test_boundary_used_is_the_one_lineage_028_already_uses(self) -> None:
        self.assertAlmostEqual(rep.OVERLAY_DISPERSION_BOUNDARY, 2.0 / 3.0, places=12)

    def test_verdict_is_no_pass_and_names_the_condition_that_failed(self) -> None:
        v = self.result["verdict"]
        self.assertEqual(v["lineage_029"], "CLOSED_NO_PASS")
        self.assertIn("walk-forward Sharpe", v["which_predeclared_condition_failed"])

    def test_placebo_is_not_promotable_and_lost(self) -> None:
        specs = self.result["specifications"]
        self.assertFalse(specs["S3_PLACEBO_ONLY_TOP_DISPERSION"]["promotable"])
        placebo = specs["S3_PLACEBO_ONLY_TOP_DISPERSION"]["operating_point"]["annualized_return"]
        control = specs["S0_UNCONDITIONAL_L028"]["operating_point"]["annualized_return"]
        self.assertLess(placebo, control)

    def test_removing_the_overlay_has_no_operating_point(self) -> None:
        self.assertIsNone(self.result["specifications"]["S2_OVERLAY_REMOVED"]["operating_point"])

    def test_no_sealed_scope_was_read(self) -> None:
        self.assertTrue(self.contract["sealed"]["nothing_sealed_is_read_by_this_lineage"])
        self.assertEqual(self.contract["data"]["split"], "TRAIN_ONLY")


if __name__ == "__main__":
    unittest.main()


class PointInTimeUniverseTests(unittest.TestCase):
    """The runtime's universe must be the candidate's universe, not everything that printed.

    Found by cross-validating the newly acquired intraday panel against the frozen
    execution cache: the frozen panel admits exactly twenty names a day, and the
    permissive rule this runtime previously used for settlement admits 35.3 whose median
    dollar volume is six times lower. That single difference is worth 2.41 points of
    annualised return and 0.61 of Sharpe, so it is not a cosmetic mismatch.
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.frozen = rep.load_panel()

    def test_rule_reproduces_the_frozen_universe(self) -> None:
        """Thresholds tightened after the rule-recovery work, and here is why they matter.

        93.6% cell agreement is NOT economic equivalence: the earlier liquidity-rank-only
        rebuild produced 5.78% annualised against the frozen array's 7.49% at the same cap and
        leg count, Sharpe 1.187 against 1.367. Adding the full-ranking-window availability
        condition lifts agreement to 0.947 and Jaccard to 0.892; adding the venue's listing-age
        gate reaches 0.978 and 0.953 and recovers 98.1% of the economic gap. These floors sit
        just under the full-window numbers so that removing that condition fails loudly.
        """
        rebuilt = marketdata.point_in_time_membership(
            self.frozen["quote_volume"], self.frozen["day_ms"])
        member = self.frozen["membership"]
        agreement = float((rebuilt == member).mean())
        jaccard = float((rebuilt & member).sum() / max((rebuilt | member).sum(), 1))
        self.assertGreater(agreement, 0.94)
        self.assertGreater(jaccard, 0.88)

    def test_listing_age_gate_narrows_the_universe_and_is_opt_in(self) -> None:
        """Supplying ages must bind; omitting them must not empty the universe."""
        qv, day_ms = self.frozen["quote_volume"], self.frozen["day_ms"]
        without = marketdata.point_in_time_membership(qv, day_ms)
        n_sym = qv.shape[1]
        young = np.zeros(n_sym)                      # every name below the threshold
        old = np.full(n_sym, 10_000.0)               # every name far above it
        gated_young = marketdata.point_in_time_membership(qv, day_ms, listing_age_days=young)
        gated_old = marketdata.point_in_time_membership(qv, day_ms, listing_age_days=old)
        self.assertEqual(int(gated_young.sum()), 0)
        self.assertEqual(int(gated_old.sum()), int(without.sum()))
        self.assertGreater(int(without.sum()), 0)

    def test_a_panel_shorter_than_the_age_threshold_would_empty_a_panel_relative_gate(self) -> None:
        """Why the gate reads the venue rather than counting printed days in the panel.

        Measured on the real 31-day forward panel: a panel-relative 90-day history count gives
        0.00 names per day. The venue's onboardDate is the only source that survives a short
        forward window, and this test pins the reason so nobody 'simplifies' it back.
        """
        qv = self.frozen["quote_volume"][:31]
        day_ms = self.frozen["day_ms"][:31]
        printed = np.isfinite(qv) & (qv > 0)
        panel_relative_age = printed.cumsum(axis=0)[-1].astype(float)
        self.assertLess(float(panel_relative_age.max()), marketdata.MIN_LISTING_AGE_DAYS)
        gated = marketdata.point_in_time_membership(
            qv, day_ms, listing_age_days=panel_relative_age)
        self.assertEqual(int(gated.sum()), 0)

    def test_universe_is_capped_at_twenty_names(self) -> None:
        rebuilt = marketdata.point_in_time_membership(
            self.frozen["quote_volume"], self.frozen["day_ms"])
        self.assertLessEqual(int(rebuilt.sum(axis=1).max()), marketdata.POINT_IN_TIME_SIZE)

    def test_selection_is_causal(self) -> None:
        """A month's universe may not depend on that month's own volume."""
        qv = self.frozen["quote_volume"].copy()
        day_ms = self.frozen["day_ms"]
        base = marketdata.point_in_time_membership(qv, day_ms)
        months = day_ms.astype("datetime64[ms]").astype("datetime64[M]")
        target = np.unique(months)[30]
        rows = np.nonzero(months == target)[0]
        # Detonate the volume inside the target month only. A causal rule cannot notice.
        qv[rows] = qv[rows] * 1e6
        after = marketdata.point_in_time_membership(qv, day_ms)
        self.assertTrue((base[rows] == after[rows]).all())

    def test_universe_narrows_the_permissive_rule(self) -> None:
        qv = self.frozen["quote_volume"]
        printed = np.isfinite(qv) & (qv > 0)
        rebuilt = marketdata.point_in_time_membership(qv, self.frozen["day_ms"]) & printed
        self.assertLess(rebuilt.sum(), printed.sum())
        self.assertLess(float(rebuilt.sum(axis=1).mean()), float(printed.sum(axis=1).mean()))


class EligibilityHeadroomTests(unittest.TestCase):
    """Eligible-names-per-day is the first-order driver of this book's economics.

    Measured, not assumed: across 40 random attrition draws on the frozen panel, retention
    correlates +0.919 with mean eligible names per day, and draws falling below the
    2 * legs_per_side floor retain 0.323 against 0.898 for draws that stay above it. TRAIN
    itself averaged 18.17 eligible against a 16-name demand -- barely two names of margin.

    So the headroom to that floor is a risk number and must be on every intent. These tests
    exist because the failure it guards is silent: a shrinking universe degrades the book
    long before it stops it, and nothing in the ledger used to show that.
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.panel = rep.load_panel()
        cls.candidate = policy.operating_candidate(cls.panel["day_ms"].size)
        last = cls.panel["day_ms"][-1].astype("datetime64[ms]").astype("datetime64[D]")
        cls.book = policy.intent(
            cls.panel, cls.candidate, date.fromisoformat(str(last)), 100_000.0
        )

    def setUp(self) -> None:
        if not self.book.get("available"):
            self.skipTest(f"intent unavailable: {self.book.get('reason')}")

    def test_intent_records_headroom_against_the_floor(self) -> None:
        self.assertEqual(
            self.book["eligible_floor_required"], 2 * self.candidate.legs_per_side
        )
        self.assertEqual(
            self.book["eligible_headroom_names"],
            self.book["eligible_before_universe_cap"] - self.book["eligible_floor_required"],
        )
        # An available intent cannot be below its own floor; the builder refuses first.
        self.assertGreaterEqual(self.book["eligible_headroom_names"], 0)

    def test_pre_cap_count_is_at_least_the_capped_universe(self) -> None:
        self.assertGreaterEqual(
            self.book["eligible_before_universe_cap"], self.book["eligible_universe"]
        )

    def test_riding_the_floor_flag_matches_the_threshold(self) -> None:
        self.assertEqual(
            self.book["riding_the_eligibility_floor"],
            self.book["eligible_headroom_names"] <= policy.ELIGIBILITY_HEADROOM_WARNING,
        )

    def test_a_thin_universe_refuses_instead_of_committing_a_book(self) -> None:
        """The floor is a refusal, not a warning. Below it, no intent is produced."""
        thin = dict(self.panel)
        member = self.panel["membership"].copy()
        keep = np.zeros(member.shape[1], dtype=bool)
        keep[: 2 * self.candidate.legs_per_side - 1] = True
        thin["membership"] = member & keep[None, :]
        last = self.panel["day_ms"][-1].astype("datetime64[ms]").astype("datetime64[D]")
        book = policy.intent(
            thin, self.candidate, date.fromisoformat(str(last)), 100_000.0
        )
        self.assertFalse(book.get("available"))
        self.assertIn("eligible", book.get("reason", ""))


class OrderLifecycleTests(unittest.TestCase):
    """The order path must be complete and safe without a venue, because the venue is closed.

    Three things block real Demo fills and only the last is the gate: the account reports
    canTrade false, its $4,996 balance puts child orders under the minimum notional on every
    panel symbol, and ORDER_SUBMISSION_ENABLED is False.
    """

    def setUp(self) -> None:
        self.filters = {
            "BTCUSDT": venue.SymbolFilters("BTCUSDT", 0.1, 0.001, 0.001, 50.0),
            "ADAUSDT": venue.SymbolFilters("ADAUSDT", 0.0001, 1.0, 1.0, 5.0),
        }
        self.px = {"BTCUSDT": 60_000.0, "ADAUSDT": 0.50}

    def _children(self, notional, slices=16, capital=100_000.0):
        return orders.build_children("L028", "2026-08-04", notional, self.px,
                                     self.filters, capital, slices)

    def test_client_order_id_is_deterministic_and_venue_legal(self) -> None:
        a = orders.client_order_id("L028", "2026-08-04", "BTCUSDT", 3, False)
        b = orders.client_order_id("L028", "2026-08-04", "BTCUSDT", 3, False)
        self.assertEqual(a, b)
        self.assertLessEqual(len(a), 36)
        self.assertTrue(a.isalnum())

    def test_client_order_id_separates_every_dimension(self) -> None:
        base = ("L028", "2026-08-04", "BTCUSDT", 3, False)
        variants = [("L024",) + base[1:], base[:1] + ("2026-08-05",) + base[2:],
                    base[:2] + ("ETHUSDT",) + base[3:], base[:3] + (4, False),
                    base[:4] + (True,)]
        ids = {orders.client_order_id(*base)} | {orders.client_order_id(*v) for v in variants}
        self.assertEqual(len(ids), 6)

    def test_a_retry_cannot_double_fill(self) -> None:
        first = self._children({"BTCUSDT": 8000.0})
        second = self._children({"BTCUSDT": 8000.0})
        self.assertEqual([c.client_order_id for c in first],
                         [c.client_order_id for c in second])

    def test_children_are_quantised_to_the_venue_step(self) -> None:
        for c in self._children({"ADAUSDT": 8000.0}):
            if c.submittable:
                self.assertAlmostEqual(c.quantity % 1.0, 0.0, places=9)

    def test_a_child_below_the_venue_minimum_is_rejected_not_shrunk(self) -> None:
        # For BTCUSDT minQty binds first: 0.001 BTC is $60 at a $60k price, above the $50
        # minimum notional. Either rejection is the venue refusing, which is the point.
        ch = self._children({"BTCUSDT": 50.0})
        self.assertTrue(all(not c.submittable for c in ch))
        self.assertTrue(all(c.reject in (orders.Reject.BELOW_MIN_QTY,
                                         orders.Reject.BELOW_MIN_NOTIONAL) for c in ch))

    def test_minimum_notional_is_the_binding_filter_when_step_is_coarse(self) -> None:
        # ADAUSDT step is 1 unit at $0.50, so a $2 child clears minQty and fails notional.
        ch = self._children({"ADAUSDT": 32.0})
        self.assertTrue(all(not c.submittable for c in ch))
        self.assertIn(orders.Reject.BELOW_MIN_NOTIONAL, {c.reject for c in ch})

    def test_exposure_limit_rejects_an_oversized_leg(self) -> None:
        ch = self._children({"BTCUSDT": 90_000.0})
        self.assertTrue(any(c.reject is orders.Reject.EXPOSURE_LIMIT for c in ch))

    def test_short_leg_becomes_a_sell(self) -> None:
        ch = self._children({"BTCUSDT": -8000.0})
        self.assertTrue(all(c.side is orders.Side.SELL for c in ch))
        self.assertTrue(all(c.quantity >= 0 for c in ch))

    def test_wire_params_are_market_and_carry_the_client_id(self) -> None:
        ch = [c for c in self._children({"BTCUSDT": 8000.0}) if c.submittable]
        p = ch[0].to_params()
        self.assertEqual(p["type"], "MARKET")
        self.assertEqual(p["side"], "BUY")
        self.assertEqual(p["newClientOrderId"], ch[0].client_order_id)
        self.assertNotIn("reduceOnly", p)

    def test_rejected_order_refuses_to_produce_wire_params(self) -> None:
        with self.assertRaises(ValueError):
            self._children({"BTCUSDT": 50.0})[0].to_params()

    def test_exit_orders_are_reduce_only_and_flatten(self) -> None:
        ex = orders.build_exit("L028", "2026-08-04", {"ADAUSDT": 20_000.0}, self.px,
                               self.filters, 100_000.0)
        self.assertTrue(ex)
        for c in ex:
            self.assertTrue(c.reduce_only)
            self.assertIs(c.side, orders.Side.SELL)
            if c.submittable:
                self.assertEqual(c.to_params()["reduceOnly"], "true")

    def test_reconciliation_detects_position_drift(self) -> None:
        ch = [c for c in self._children({"ADAUSDT": 8000.0}) if c.submittable]
        fills = {c.client_order_id: c.quantity for c in ch}
        total = sum(fills.values())
        self.assertTrue(orders.reconcile_fills(ch, fills, {"ADAUSDT": total})["reconciled"])
        drifted = orders.reconcile_fills(ch, fills, {"ADAUSDT": total * 2})
        self.assertFalse(drifted["reconciled"])
        self.assertIn("ADAUSDT", drifted["position_drift"])

    def test_reconciliation_flags_unknown_client_order_ids(self) -> None:
        ch = [c for c in self._children({"ADAUSDT": 8000.0}) if c.submittable]
        r = orders.reconcile_fills(ch, {"cfaSOMETHINGELSE": 5.0}, {})
        self.assertFalse(r["reconciled"])
        self.assertEqual(r["unknown_client_order_ids"], ["cfaSOMETHINGELSE"])

    def test_partial_fills_are_reported_as_unfilled_remainder(self) -> None:
        ch = [c for c in self._children({"ADAUSDT": 8000.0}) if c.submittable]
        half = {c.client_order_id: c.quantity for c in ch[:len(ch) // 2]}
        r = orders.reconcile_fills(ch, half, {"ADAUSDT": sum(half.values())})
        self.assertIn("ADAUSDT", r["unfilled"])
        self.assertGreater(r["unfilled"]["ADAUSDT"], 0)

    def test_preflight_runs_every_guard_without_a_venue(self) -> None:
        ch = self._children({"ADAUSDT": 8000.0})
        s = orders.Submitter(ledger.Guard(100_000.0), self.filters)
        report = s.preflight(ch, {"ADAUSDT": 8000.0})
        self.assertGreater(report["submittable"], 0)
        self.assertEqual(report["duplicate_client_order_ids"], [])
        self.assertFalse(report["order_submission_enabled"])

    def test_preflight_halts_when_the_kill_switch_is_present(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sw = Path(tmp) / "KILL_SWITCH"
            sw.write_text("stop", encoding="utf-8")
            with mock.patch.object(ledger, "KILL_SWITCH", sw):
                s = orders.Submitter(ledger.Guard(100_000.0), self.filters)
                with self.assertRaises(ledger.Halted):
                    s.preflight([], {})

    def test_submit_raises_and_sends_nothing(self) -> None:
        ch = [c for c in self._children({"ADAUSDT": 8000.0}) if c.submittable]
        s = orders.Submitter(ledger.Guard(100_000.0), self.filters)
        with self.assertRaises(venue.OrderSubmissionDisabled):
            s.submit(ch[0])
        self.assertEqual(s.submitted, [])
