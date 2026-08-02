from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.wiki_lint import lint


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
            report = lint(root)
            codes = {row["code"] for row in report["errors"]}
            self.assertIn("BROKEN_WIKILINK", codes)

    def test_stale_selection_closure_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "PROJECT_STATE.md").write_text(
                "MISSION_05_AUTONOMOUS_LLM_WIKI_IMPLEMENTATION_AND_REPAIR.md\n"
                "CLOSED_BY_USER_RESULT_UNINGESTED\n",
                encoding="utf-8",
            )
            report = lint(root)
            codes = {row["code"] for row in report["errors"]}
            self.assertIn("STALE_SELECTION_CLOSURE_STATE", codes)

    def test_stale_selection_sealed_state_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "PROJECT_STATE.md").write_text(
                "MISSION_05_AUTONOMOUS_LLM_WIKI_IMPLEMENTATION_AND_REPAIR.md\n"
                "SELECTION 2025:** `SEALED_UNACQUIRED_AWAITING_AUTHORIZATION\n",
                encoding="utf-8",
            )
            report = lint(root)
            codes = {row["code"] for row in report["errors"]}
            self.assertIn("STALE_SELECTION_SEALED_STATE", codes)


if __name__ == "__main__":
    unittest.main()
