from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.wiki_lint import lint


def _codes(root: Path) -> set[str]:
    return {row["code"] for row in lint(root)["errors"]}


class WikiLintTests(unittest.TestCase):
    def test_canonical_wiki_passes(self) -> None:
        root = Path(__file__).resolve().parents[1]
        report = lint(root)
        self.assertEqual(report["errors"], [])
        self.assertTrue(report["passed"])

    def test_broken_wikilink_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "note.md").write_text("[[Missing]]\n", encoding="utf-8")
            self.assertIn("BROKEN_WIKILINK", _codes(root))

    def test_stale_selection_closure_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "PROJECT_STATE.md").write_text(
                "MISSION_05_AUTONOMOUS_LLM_WIKI_IMPLEMENTATION_AND_REPAIR.md\n"
                "CLOSED_BY_USER_RESULT_UNINGESTED\n",
                encoding="utf-8",
            )
            self.assertIn("STALE_SELECTION_CLOSURE_STATE", _codes(root))

    def test_stale_selection_sealed_state_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "PROJECT_STATE.md").write_text(
                "MISSION_05_AUTONOMOUS_LLM_WIKI_IMPLEMENTATION_AND_REPAIR.md\n"
                "SELECTION 2025:** `SEALED_UNACQUIRED_AWAITING_AUTHORIZATION\n",
                encoding="utf-8",
            )
            self.assertIn("STALE_SELECTION_SEALED_STATE", _codes(root))


class DriftInvariantTests(unittest.TestCase):
    """MISSION-08 section 4.11.

    A lint that never fires is decoration. Each test below reproduces one drift the
    reconciliation actually had to repair, so the check is proven to bite.
    """

    def test_candidate_role_outside_state_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.md").write_text(
                "Lineage-042 es el candidato vigente.\n", encoding="utf-8"
            )
            self.assertIn("CANDIDATE_ROLE_OUTSIDE_STATE", _codes(root))

    def test_role_inside_state_is_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "PROJECT_STATE.md").write_text(
                "Lineage-042 es el candidato vigente.\n", encoding="utf-8"
            )
            self.assertNotIn("CANDIDATE_ROLE_OUTSIDE_STATE", _codes(root))

    def test_missing_and_duplicated_state_fields_are_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "PROJECT_STATE.md").write_text(
                "---\noperational_candidate: A\noperational_candidate: B\n---\n\nbody\n",
                encoding="utf-8",
            )
            codes = _codes(root)
            self.assertIn("MULTIPLE_OPERATIONAL_CANDIDATES", codes)
            self.assertIn("STATE_FIELD_NOT_DECLARED", codes)

    def test_cantrade_contradiction_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.md").write_text(
                "La cuenta reporta `canTrade: true`.\nPero antes canTrade=false.\n",
                encoding="utf-8",
            )
            self.assertIn("CANTRADE_CONTRADICTION", _codes(root))

    def test_cantrade_false_inside_a_retraction_is_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.md").write_text(
                "La cuenta reporta `canTrade: true`.\n"
                "El `canTrade: false` anterior era un bug propio y queda retirado.\n",
                encoding="utf-8",
            )
            self.assertNotIn("CANTRADE_CONTRADICTION", _codes(root))

    def test_eighty_k_without_its_qualifier_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.md").write_text(
                "Cualquier validacion en Demo exige $80,000.\n", encoding="utf-8"
            )
            self.assertIn("EIGHTY_K_AS_GENERAL_FLOOR", _codes(root))

    def test_eighty_k_with_its_qualifier_is_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.md").write_text(
                "El routing completo de 16 slices exige $80,000.\n", encoding="utf-8"
            )
            self.assertNotIn("EIGHTY_K_AS_GENERAL_FLOOR", _codes(root))

    def test_archive_linked_from_active_wiki_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.md").write_text(
                "[[docs/archive/PROJECT_STATE.20260803.superseded]]\n", encoding="utf-8"
            )
            self.assertIn("ARCHIVE_LINKED_FROM_ACTIVE_WIKI", _codes(root))

    def test_noncanonical_file_is_excluded_from_the_graph(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "docs" / "archive"
            archive.mkdir(parents=True)
            (archive / "old.md").write_text(
                "---\nstatus: archived-noncanonical\nauthority: none\n"
                "exclude_from_context: true\n---\n\n[[Nonexistent Target]]\n",
                encoding="utf-8",
            )
            report = lint(root)
            codes = {row["code"] for row in report["errors"]}
            self.assertNotIn("BROKEN_WIKILINK", codes)
            self.assertIn("docs/archive/old.md", report["noncanonical_excluded"])

    def test_unmarked_archive_file_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "docs" / "archive"
            archive.mkdir(parents=True)
            (archive / "old.md").write_text("no frontmatter\n", encoding="utf-8")
            self.assertIn("ARCHIVE_FILE_NOT_MARKED", _codes(root))

    def test_contract_carrying_state_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "CLAUDE.md").write_text(
                "PROJECT_STATE.md manda. Lineage-035 rinde 7.49% con canTrade: true.\n",
                encoding="utf-8",
            )
            codes = _codes(root)
            self.assertIn("CONTRACT_CARRIES_LINEAGE", codes)
            self.assertIn("CONTRACT_CARRIES_METRIC", codes)
            self.assertIn("CONTRACT_CARRIES_ACCOUNT_PERMISSION", codes)

    def test_asymmetric_contracts_are_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "CLAUDE.md").write_text(
                "Claude Code obedece PROJECT_STATE.md y nada mas.\n", encoding="utf-8"
            )
            (root / "AGENTS.md").write_text(
                "Codex obedece PROJECT_STATE.md, y ademas otra regla.\n", encoding="utf-8"
            )
            self.assertIn("CONTRACTS_NOT_SYMMETRIC", _codes(root))

    def test_symmetric_contracts_are_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "CLAUDE.md").write_text(
                "CLAUDE.md: Claude Code obedece PROJECT_STATE.md.\n", encoding="utf-8"
            )
            (root / "AGENTS.md").write_text(
                "AGENTS.md: Codex obedece PROJECT_STATE.md.\n", encoding="utf-8"
            )
            self.assertNotIn("CONTRACTS_NOT_SYMMETRIC", _codes(root))

    def test_readme_duplicating_state_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text(
                "Estado: Lineage-035 con Sharpe alto y 7.49% anual; 2026H1 SEALED_UNOPENED.\n",
                encoding="utf-8",
            )
            codes = _codes(root)
            self.assertIn("README_CARRIES_LINEAGE", codes)
            self.assertIn("README_CARRIES_METRIC", codes)
            self.assertIn("README_CARRIES_SPLIT_STATE", codes)

    def test_uncatalogued_dataset_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "DATA_CATALOG.json").write_text('{"datasets": []}\n', encoding="utf-8")
            (root / "index.md").write_text(
                "El panel vive en data/derived/ghost/panel.npz\n", encoding="utf-8"
            )
            report = lint(root)
            rows = [row for row in report["errors"] if row["code"] == "UNCATALOGUED_DATASET"]
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["dataset"], "data/derived/ghost/panel.npz")

    def test_pr_is_not_demanded_when_a_branch_is_level_with_main(self) -> None:
        """Corrected after the MISSION-08 merge exposed the flaw.

        The PR clause used to fire on any non-main branch. A branch freshly cut from main has
        no unmerged work, so demanding a PR reference would force a stale or invented one into
        the state -- the exact drift these invariants exist to prevent. Temp dirs have no git
        repo, so the branch lookup returns None and neither clause may fire.
        """
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "PROJECT_STATE.md").write_text("no branch, no PR\n", encoding="utf-8")
            codes = _codes(root)
            self.assertNotIn("ACTIVE_PR_MISSING_FROM_STATE", codes)
            self.assertNotIn("ACTIVE_BRANCH_MISSING_FROM_STATE", codes)

    def test_branch_name_is_required_only_while_the_project_is_active(self) -> None:
        """An archive has no active branch, so a contributor may work on any branch."""
        for status, reported in (("ACTIVE", True), ("ARCHIVED_PRECURSOR", False)):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / "PROJECT_STATE.md").write_text(
                    f"---\nstatus: {status}\n---\n\nno branch named here\n", encoding="utf-8"
                )
                subprocess.run(
                    ["git", "init", "--quiet", "--initial-branch=fix/typo"], cwd=root, check=True
                )
                subprocess.run(
                    ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                     "-c", "commit.gpgsign=false", "commit", "--quiet", "--allow-empty",
                     "-m", "x"],
                    cwd=root, check=True,
                )
                self.assertEqual("ACTIVE_BRANCH_MISSING_FROM_STATE" in _codes(root), reported)

    def test_catalogued_dataset_is_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "DATA_CATALOG.json").write_text(
                '{"datasets": [{"path": "data/derived/ghost/panel.npz"}]}\n', encoding="utf-8"
            )
            (root / "index.md").write_text(
                "El panel vive en data/derived/ghost/panel.npz\n", encoding="utf-8"
            )
            self.assertNotIn("UNCATALOGUED_DATASET", _codes(root))


if __name__ == "__main__":
    unittest.main()
