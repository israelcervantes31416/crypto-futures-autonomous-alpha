"""The public pages, their figure and their quoted outputs agree with the code."""

from __future__ import annotations

import contextlib
import io
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from pathlib import Path
from unittest import mock
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alpha_engine import fixture_runner  # noqa: E402
from examples import intrabar_ambiguity, portfolio_accounting  # noqa: E402
from tools import render_public_figure as figure  # noqa: E402

PUBLIC_PAGES = (
    "README.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "THIRD_PARTY_NOTICES.md",
    "index.md",
    "docs/PUBLIC_QUICKSTART.md",
    "docs/PUBLIC_RELEASE_PROVENANCE.md",
    "docs/REPOSITORY_MAP.md",
)
SVG = "{http://www.w3.org/2000/svg}"
FENCE = re.compile(r"^```.*?^```", re.MULTILINE | re.DOTALL)
LINK = re.compile(r"\]\((?:<([^>]+)>|([^()\s]+))\)")
HEADING = re.compile(r"^#{1,6} +(.+?) *$", re.MULTILINE)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def anchors(text: str) -> set[str]:
    """GitHub heading anchors for the plain, unrepeated headings used in these pages."""
    return {
        re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        for title in HEADING.findall(FENCE.sub("", text))
    }


def output_of(main) -> str:
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        main()
    return output.getvalue()


class PublicPageTests(unittest.TestCase):
    def test_relative_links_and_anchors_resolve(self) -> None:
        broken = []
        for page in PUBLIC_PAGES:
            source = ROOT / page
            for bracketed, plain in LINK.findall(FENCE.sub("", read(source))):
                target = bracketed or plain
                if re.match(r"[a-z][a-z+.-]*:", target):
                    continue
                path, _, anchor = unquote(target).partition("#")
                resolved = (source.parent / path).resolve() if path else source
                if not resolved.is_relative_to(ROOT) or not resolved.exists():
                    broken.append(f"{page}: {target}")
                elif anchor and anchor not in anchors(read(resolved)):
                    broken.append(f"{page}: {target} (anchor)")
        self.assertEqual(broken, [])

    def test_quickstart_quotes_the_real_output(self) -> None:
        quickstart = read(ROOT / "docs/PUBLIC_QUICKSTART.md")
        for example in (portfolio_accounting, intrabar_ambiguity):
            with self.subTest(example=example.__name__):
                self.assertIn(f"```text\n{output_of(example.main)}```", quickstart)
        manifest = str(ROOT / "fixtures/economic/manifest.json")
        with mock.patch.object(sys, "argv", ["fixture_runner", manifest]):
            report = output_of(fixture_runner.main)
        opening = "".join(report.splitlines(keepends=True)[:4])
        self.assertIn(f"```text\n{opening}```", quickstart)


class FigureTests(unittest.TestCase):
    def test_published_figure_matches_the_examples(self) -> None:
        self.assertTrue(
            figure.is_current(figure.FIGURE), "run: python tools/render_public_figure.py"
        )

    def test_check_detects_a_changed_value(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "figure.svg"
            text = figure.render()
            self.assertIn(">+57.82<", text)
            copy.write_bytes(text.replace(">+57.82<", ">+57.92<").encode("utf-8"))
            command = [sys.executable, "-B", figure.__file__, "--check", str(copy)]
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)
            output_of(lambda: figure.main([str(copy)]))
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)

    def test_svg_assets_are_static_and_described(self) -> None:
        forbidden = {f"{SVG}{name}" for name in ("script", "foreignObject", "image")}
        for path in sorted((ROOT / "docs/assets").glob("*.svg")):
            with self.subTest(asset=path.name):
                root = ElementTree.fromstring(path.read_bytes())
                self.assertTrue(root.findtext(f"{SVG}title"))
                self.assertTrue(root.findtext(f"{SVG}desc"))
                for node in root.iter():
                    self.assertNotIn(node.tag, forbidden)
                    for name, value in node.attrib.items():
                        name = name.rpartition("}")[2].lower()
                        self.assertFalse(name.startswith("on"), name)
                        self.assertFalse(name == "href" and not value.startswith("#"), value)


if __name__ == "__main__":
    unittest.main()
