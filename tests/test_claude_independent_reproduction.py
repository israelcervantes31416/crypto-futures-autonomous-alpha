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
