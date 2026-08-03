from __future__ import annotations

import ast
import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

import claude_l021_independent_replay as rep  # noqa: E402

CONTRACT = REPO / "artifacts" / "freezes" / "m03_lineage_021_volatility_overlay_development_contract.json"
FREEZE = REPO / "artifacts" / "freezes" / "m03_lineage_021_selection_2026h1_freeze.json"


class IndependentReplayContractTests(unittest.TestCase):
    """The independent engine is only evidence while it matches the frozen contract.

    These guard against silent parameter drift in the reproduction: if anyone
    edits the engine away from contract 2abc5d76..., the corroboration recorded
    in PROJECT_STATE stops being true and this fails loudly.
    """

    def setUp(self) -> None:
        self.contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
        self.freeze = json.loads(FREEZE.read_text(encoding="utf-8"))

    def test_candidate_parameters_match_contract(self) -> None:
        candidate = self.contract["candidate"]
        self.assertEqual(rep.LOOKBACK_DAYS, candidate["lookback_days"])
        self.assertEqual(rep.HOLD_DAYS, candidate["hold_days"])
        self.assertEqual(rep.LEGS_PER_SIDE, candidate["legs_per_side"])
        self.assertEqual(rep.GROSS_FRACTION_RISK_ON, candidate["gross_fraction_risk_on"])
        self.assertEqual(rep.LIQUIDITY_SIZING_FRACTION, candidate["liquidity_sizing_fraction"])

    def test_risk_overlay_matches_contract(self) -> None:
        overlay = self.contract["risk_overlay"]
        self.assertEqual(rep.RISK_WINDOW_DAYS, overlay["window_days"])
        self.assertEqual(rep.RISK_THRESHOLD_ANNUAL_VOL, overlay["threshold_annualized_volatility"])
        self.assertEqual(rep.RISK_OFF_MULTIPLIER, overlay["risk_off_gross_multiplier"])
        self.assertEqual(rep.RISK_ON_MULTIPLIER, overlay["risk_on_gross_multiplier"])
        self.assertEqual(rep.ANNUALIZATION_DAYS, overlay["annualization_days"])

    def test_execution_parameters_match_contract(self) -> None:
        execution = self.contract["execution"]
        self.assertEqual(rep.HARD_PARTICIPATION_PER_SLICE, execution["hard_realized_participation_per_slice"])
        self.assertEqual(rep.SIZING_WINDOWS, execution["sizing_history_execution_windows"])
        self.assertEqual(rep.SIZING_QUANTILE, execution["sizing_history_quantile"])
        self.assertIn("16X15M", execution["execution_bars"])
        self.assertEqual(rep.N_SLICES, 16)

    def test_cost_profiles_match_contract(self) -> None:
        self.assertEqual(rep.BASELINE_COSTS, self.contract["costs"]["baseline"])
        self.assertEqual(rep.ADVERSE_COSTS, self.contract["costs"]["adverse"])

    def test_cache_pointer_matches_contract(self) -> None:
        self.assertEqual(rep.CACHE_SHA256, self.contract["data"]["cache_sha256"])
        self.assertEqual(rep.CACHE.relative_to(REPO).as_posix(), self.contract["data"]["cache_path"])

    def test_scenarios_match_frozen_scenario_set(self) -> None:
        self.assertEqual([s.name for s in rep.SCENARIOS], self.contract["scenarios"])
        self.assertEqual([s.name for s in rep.SCENARIOS], self.freeze["selection_scenarios"])

    def test_every_underdetermined_clause_is_declared(self) -> None:
        """Clauses the contract prose does not pin down must stay disclosed."""
        for key in ("impact", "leg_notional", "overlay_scope", "funding", "close_alignment"):
            self.assertIn(key, rep.INTERPRETATIONS)
            self.assertTrue(rep.INTERPRETATIONS[key].strip())

    def test_2026_selection_remains_sealed_and_unacquired(self) -> None:
        self.assertEqual(self.freeze["phase"], "AWAITING_HUMAN_SELECTION_AUTHORIZATION")
        self.assertEqual(
            self.freeze["split_state"]["binance_2026_selection"],
            "SEALED_UNACQUIRED_AWAITING_HUMAN_AUTHORIZATION",
        )
        self.assertEqual(self.freeze["split_state"]["test"], "SEALED_UNOPENED")
        self.assertEqual(self.freeze["split_state"]["confirmation"], "SEALED_UNOPENED")
        self.assertTrue(self.freeze["data_contract"]["acquire_only_after_explicit_human_authorization"])

    def test_lineage_022_contract_deletes_legs_per_side(self) -> None:
        contract = json.loads(
            (REPO / "artifacts" / "freezes" / "m03_lineage_022_maximum_breadth_development_contract.json")
            .read_text(encoding="utf-8")
        )
        self.assertIsNone(contract["candidate"]["legs_per_side"])
        self.assertEqual(
            contract["candidate"]["weighting"],
            "LINEAR_RANK_DEMEANED_NORMALIZED_TO_UNIT_ABSOLUTE_SUM",
        )
        self.assertFalse(contract["liquidity_sizing"]["shortfall_redistribution"])
        self.assertFalse(contract["provenance"]["parameters_selected_on_train"])
        self.assertTrue(contract["provenance"]["no_grid_or_fallback_rule"])
        self.assertTrue(contract["promotion_rule"]["partial_improvement_is_failure"])
        # Everything the parent lineage froze must carry over untouched.
        self.assertEqual(contract["risk_overlay"]["window_days"], 28)
        self.assertEqual(contract["risk_overlay"]["threshold_annualized_volatility"], 0.6)
        self.assertEqual(contract["risk_overlay"]["risk_off_gross_multiplier"], 0.25)
        self.assertEqual(contract["costs"], self.contract["costs"])
        self.assertEqual(contract["data"]["cache_sha256"], rep.CACHE_SHA256)
        self.assertEqual(
            contract["sealed"]["lineage_021_selection_freeze_untouched"],
            "cb5fe635a970ffcc237a6b64637e1f607d4c947c95f88baee2c34b6ff0081899",
        )

    def test_linear_rank_weights_are_cash_neutral_and_unit_gross(self) -> None:
        """The Lineage-022 weighting must add no net directional exposure."""
        import numpy as np

        for n in (8, 9, 17, 18, 40):
            w = np.arange(n, dtype=float) - (n - 1) / 2.0
            w /= np.abs(w).sum()
            self.assertAlmostEqual(float(w.sum()), 0.0, places=12, msg=f"n={n} not cash neutral")
            self.assertAlmostEqual(float(np.abs(w).sum()), 1.0, places=12, msg=f"n={n} gross != 1")
            self.assertTrue((np.diff(w) > 0).all(), f"n={n} weights not monotone in rank")
            self.assertEqual(int(np.argmax(w)), n - 1, "top-ranked symbol must be the largest long")

    def test_lineage_024_changes_only_two_integers(self) -> None:
        """The ridge candidate must differ from Lineage-021 in lookback and hold only."""
        c = json.loads(
            (REPO / "artifacts" / "freezes" / "m03_lineage_024_horizon_ridge_development_contract.json")
            .read_text(encoding="utf-8")
        )
        self.assertEqual(c["candidate"]["lookback_days"], 14)
        self.assertEqual(c["candidate"]["hold_days"], 5)
        parent = self.contract["candidate"]
        for shared in ("gross_fraction_risk_on", "legs_per_side", "liquidity_sizing_fraction", "signal"):
            self.assertEqual(c["candidate"][shared], parent[shared], shared)
        self.assertEqual(c["costs"], self.contract["costs"])
        self.assertEqual(c["floors"], self.contract["floors"])
        for k in ("window_days", "threshold_annualized_volatility",
                  "risk_off_gross_multiplier", "risk_on_gross_multiplier"):
            self.assertEqual(c["risk_overlay"][k], self.contract["risk_overlay"][k], k)
        self.assertEqual(c["data"]["cache_sha256"], rep.CACHE_SHA256)

    def test_lineage_024_discloses_its_selection_status(self) -> None:
        """A TRAIN-selected candidate must say so, with its search accounting attached."""
        c = json.loads(
            (REPO / "artifacts" / "freezes" / "m03_lineage_024_horizon_ridge_development_contract.json")
            .read_text(encoding="utf-8")
        )
        prov = c["provenance"]
        self.assertIn("TRAIN-SELECTED", prov["honest_status"])
        sel = prov["selection_accounting"]
        self.assertEqual(sel["grid_cells_searched"], 144)
        self.assertLess(sel["effective_independent_tries"], sel["grid_cells_searched"])
        self.assertGreater(sel["p_white_reality_check"], sel["p_single_configuration"])
        self.assertEqual(
            c["sealed"]["lineage_021_selection_freeze_untouched"],
            "cb5fe635a970ffcc237a6b64637e1f607d4c947c95f88baee2c34b6ff0081899",
        )

    def test_engine_defaults_preserve_lineage_021(self) -> None:
        """Parameterising the engine must not move the reproduced Lineage-021 path."""
        import inspect

        sig = inspect.signature(rep.run)
        self.assertEqual(sig.parameters["lookback_days"].default, rep.LOOKBACK_DAYS)
        self.assertEqual(sig.parameters["hold_days"].default, rep.HOLD_DAYS)
        self.assertIs(sig.parameters["overlay"].default, True)
        self.assertEqual(sig.parameters["weighting"].default, rep.WEIGHTING_TOP_K)
        self.assertIsNone(sig.parameters["mechanisms"].default)

    def test_causal_volume_sizing_is_available_and_default_off(self) -> None:
        """The look-ahead fix must stay reachable and must not silently alter the frozen path."""
        import inspect

        self.assertIs(inspect.signature(rep.run).parameters["causal_volume"].default, False)
        self.assertTrue(callable(rep.causal_slice_volume))

    def test_causal_slice_volume_uses_only_prior_days(self) -> None:
        """A slice volume estimate must never see the day it is used on."""
        import numpy as np

        rng = np.random.default_rng(0)
        days, syms, slices = 40, 3, 16
        eqv = rng.uniform(1.0, 2.0, size=(days, syms, slices))
        panel = {"execution_quote_volume": eqv}
        out = rep.causal_slice_volume(panel, window=5)

        # Warm-up rows carry no estimate at all.
        self.assertTrue(np.isnan(out[:5]).all())
        # Each estimate equals the median of the PRIOR window only.
        for t in (10, 25, 39):
            expected = np.median(eqv[t - 5:t], axis=0)
            np.testing.assert_allclose(out[t], expected)
        # Perturbing a day must not change that day's own estimate.
        eqv2 = eqv.copy()
        eqv2[25] *= 100.0
        out2 = rep.causal_slice_volume({"execution_quote_volume": eqv2}, window=5)
        np.testing.assert_allclose(out[25], out2[25])

    def test_forward_prediction_log_chain_detects_tampering(self) -> None:
        """The forward log is only evidence if a rewritten entry breaks the chain."""
        import importlib
        import json
        import tempfile

        fpl = importlib.import_module("claude_forward_prediction_log")
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "chain.jsonl"
            original, fpl.LOG = fpl.LOG, log
            try:
                prev = fpl.GENESIS
                for day in ("2024-12-20", "2024-12-23"):
                    body = {"prev_sha256": prev, "committed_at_utc": "2026-08-02T00:00:00+00:00",
                            "candidate": fpl.CANDIDATE, "book": {"as_of_utc": day, "long": ["BTCUSDT"]}}
                    rec = {**body, "entry_sha256": fpl.entry_hash(body)}
                    with log.open("a", encoding="utf-8") as fh:
                        fh.write(json.dumps(rec, sort_keys=True) + "\n")
                    prev = rec["entry_sha256"]

                sys.argv = ["x", "--verify-only"]
                fpl.main()  # intact chain must not raise

                lines = log.read_text(encoding="utf-8").splitlines()
                rec = json.loads(lines[0])
                rec["book"]["long"] = ["DOGEUSDT"]
                lines[0] = json.dumps(rec, sort_keys=True)
                log.write_text("\n".join(lines) + "\n", encoding="utf-8")

                with self.assertRaises(SystemExit) as caught:
                    fpl.main()
                self.assertIn("CHAIN BROKEN", str(caught.exception))
            finally:
                fpl.LOG = original

    def test_forward_prediction_log_targets_the_standing_candidate(self) -> None:
        import importlib

        fpl = importlib.import_module("claude_forward_prediction_log")
        c = fpl.CANDIDATE
        contract = json.loads(
            (REPO / "artifacts" / "freezes" / "m03_lineage_024_horizon_ridge_development_contract.json")
            .read_text(encoding="utf-8")
        )
        self.assertEqual(c["contract_sha256"],
                         "0ba606fd37cfa2c89ff8c1e921e14f313cbf25afecee0c714f2bf957ad838e09")
        self.assertEqual(c["lookback_days"], contract["candidate"]["lookback_days"])
        self.assertEqual(c["hold_days"], contract["candidate"]["hold_days"])
        self.assertEqual(c["legs_per_side"], contract["candidate"]["legs_per_side"])

    def test_universe_acquisition_survives_a_single_bad_symbol(self) -> None:
        """One unfetchable ticker must not end a fifty-thousand-file acquisition.

        The archive carries three tickers written in Chinese characters. The first
        run died on them after twenty minutes because the path was not
        percent-encoded and the exception escaped the worker.
        """
        import importlib

        acq = importlib.import_module("claude_universe_acquire")
        original = acq.fetch
        try:
            acq.fetch = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("network"))
            sym, month, rows, status = acq.one("龙虾USDT", "2023-06")
            self.assertEqual(status, "absent")
            self.assertEqual(rows, [])
            self.assertEqual(sym, "龙虾USDT")

            # A published checksum that disagrees must reject the file outright.
            acq.fetch = lambda *a, **k: b"not a zip archive at all"
            _, _, rows, status = acq.one("BTCUSDT", "2023-06")
            self.assertEqual(status, "MISMATCH")
            self.assertEqual(rows, [])

            # No published checksum plus a corrupt archive must degrade, not raise.
            def corrupt(url, *a, **k):
                if url.endswith(".CHECKSUM"):
                    raise RuntimeError("no checksum published")
                return b"not a zip archive at all"
            acq.fetch = corrupt
            _, _, rows, status = acq.one("BTCUSDT", "2023-06")
            self.assertEqual(status, "error")
            self.assertEqual(rows, [])
        finally:
            acq.fetch = original

    def test_universe_acquisition_percent_encodes_symbol_paths(self) -> None:
        import importlib
        import urllib.parse

        acq = importlib.import_module("claude_universe_acquire")
        seen = []
        original = acq.fetch
        try:
            def capture(url, *a, **k):
                seen.append(url)
                raise RuntimeError("stop after capturing the url")
            acq.fetch = capture
            acq.one("龙虾USDT", "2023-06")
        finally:
            acq.fetch = original
        self.assertTrue(seen, "no request was attempted")
        self.assertTrue(seen[0].isascii(), f"unencoded path would fail: {seen[0]!r}")
        self.assertIn(urllib.parse.quote("龙虾USDT", safe=""), seen[0])

    def test_state_dependent_hold_expires_each_vintage_on_its_own_clock(self) -> None:
        """A variable hold is only correct if each vintage expires on the hold it entered with."""
        import inspect

        sig = inspect.signature(rep.run)
        self.assertIsNone(sig.parameters["state_hold"].default)
        src = inspect.getsource(rep.run)
        # Fixed-hold path must survive untouched alongside the variable one.
        self.assertIn("if t - e < hold_days", src)
        self.assertIn("if t - e < h", src)
        # A variable hold makes the active count fluctuate, so gross must be renormalised.
        self.assertIn("GROSS_FRACTION_RISK_ON) / total", src)

    def test_lineage_028_contract_records_its_three_rounds_of_selection(self) -> None:
        c = json.loads(
            (REPO / "artifacts" / "freezes"
             / "m03_lineage_028_state_hold_turnover_balanced_development_contract.json")
            .read_text(encoding="utf-8")
        )
        self.assertEqual(c["candidate"]["state_hold_mapping"],
                         {"high_tercile": 3, "low_tercile": 0, "mid_tercile": 10})
        self.assertIn("three rounds", c["provenance"]["honest_status"])
        self.assertIn("CLOSED_NO_PASS", c["provenance"]["lineage_027_verdict"])
        # The scale risk that killed the predecessor must stay on the record.
        self.assertIn("15.44%", c["risks"]["one_million_adverse_drawdown"])
        self.assertEqual(c["data"]["cache_sha256"], rep.CACHE_SHA256)
        self.assertEqual(c["floors"], self.contract["floors"])
        self.assertEqual(
            c["sealed"]["binance_2026_selection"],
            "SEALED_UNACQUIRED_HUMAN_DECLINED_RELEASE_2026_08_02",
        )

    def test_reproduction_reads_only_the_train_execution_cache(self) -> None:
        """The engine must have exactly one data ingress, and it must be the TRAIN cache."""
        path = REPO / "tools" / "claude_l021_independent_replay.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))

        loads = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "load"
        ]
        self.assertEqual(len(loads), 1, "exactly one np.load ingress expected")
        self.assertIsInstance(loads[0].args[0], ast.Name)
        self.assertEqual(loads[0].args[0].id, "CACHE")

        self.assertEqual(rep.CACHE.parent.name, "b24")
        self.assertEqual(rep.CACHE.name, "train_execution_4h.npz")

        # No executable string literal may address a sealed split. Docstrings are
        # exempt: they cite the freeze artefacts the engine was written from.
        docstrings = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                body = getattr(node, "body", [])
                if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                    docstrings.add(id(body[0].value))

        sealed = ("b33", "selection", "confirmation", "2025", "2026")
        for node in ast.walk(tree):
            if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
                continue
            if id(node) in docstrings:
                continue
            if "/" in node.value or "\\" in node.value or node.value.endswith(".npz"):
                lowered = node.value.lower()
                for token in sealed:
                    self.assertNotIn(token, lowered, f"path literal {node.value!r} touches sealed data")


if __name__ == "__main__":
    unittest.main()
