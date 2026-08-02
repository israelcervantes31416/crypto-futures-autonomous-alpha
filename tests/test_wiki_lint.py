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


if __name__ == "__main__":
    unittest.main()
