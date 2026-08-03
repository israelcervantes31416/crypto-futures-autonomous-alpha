"""Small deterministic lint for the repository-backed Obsidian wiki."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path


WIKILINK_RE = re.compile(r"\[\[([^\]]+)\]\]")
REQUIRED_PAGES = (
    "index.md",
    "log.md",
    "PROJECT_STATE.md",
    "wiki/Schema.md",
    "wiki/Missions.md",
    "wiki/Lineages.md",
    "wiki/Mechanisms.md",
    "wiki/Risks.md",
    "wiki/Datasets.md",
    "wiki/Sources.md",
    "DECISIONS.md",
    "wiki/Open Questions.md",
)
FRONTMATTER_FIELDS = ("id", "type", "status", "updated", "sources")


def _markdown_files(root: Path) -> list[Path]:
    """Markdown the vault owns.

    Every dot-directory is skipped, not just .git and .obsidian: tool caches such
    as .pytest_cache and .ruff_cache ship their own README.md and would otherwise
    collide with a canonical page under DUPLICATE_BASENAME.
    """
    return sorted(
        path
        for path in root.rglob("*.md")
        if not any(part.startswith(".") for part in path.relative_to(root).parts)
    )


def _frontmatter(text: str) -> str | None:
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    return None if end < 0 else text[4:end]


def _link_target(raw: str) -> str:
    target = raw.split("|", 1)[0].split("#", 1)[0].strip().replace("\\", "/")
    return target[:-3] if target.lower().endswith(".md") else target


def _resolve(
    root: Path,
    source: Path,
    target: str,
    by_stem: dict[str, list[Path]],
) -> Path | None:
    if not target:
        return source
    if "/" in target:
        for base in (root, source.parent):
            candidate = (base / f"{target}.md").resolve()
            if candidate.is_file() and root in candidate.parents:
                return candidate
        return None
    matches = by_stem.get(target.casefold(), [])
    return matches[0] if len(matches) == 1 else None


def _tracked_obsidian(root: Path) -> list[str]:
    if not (root / ".git").exists():
        return []
    process = subprocess.run(
        ["git", "ls-files", ".obsidian"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return [line for line in process.stdout.splitlines() if line]


def lint(root: Path) -> dict[str, object]:
    root = root.resolve()
    paths = _markdown_files(root)
    relative = {path: path.relative_to(root).as_posix() for path in paths}
    texts = {path: path.read_text(encoding="utf-8") for path in paths}
    by_stem: dict[str, list[Path]] = defaultdict(list)
    for path in paths:
        by_stem[path.stem.casefold()].append(path)

    errors: list[dict[str, object]] = []
    warnings: list[dict[str, object]] = []
    incoming: Counter[Path] = Counter()
    link_count = 0

    for stem, matches in sorted(by_stem.items()):
        if len(matches) > 1:
            errors.append(
                {
                    "code": "DUPLICATE_BASENAME",
                    "stem": stem,
                    "paths": [relative[path] for path in matches],
                }
            )

    for path, text in texts.items():
        for match in WIKILINK_RE.finditer(text):
            link_count += 1
            target = _link_target(match.group(1))
            resolved = _resolve(root, path, target, by_stem)
            if resolved is None:
                errors.append(
                    {
                        "code": "BROKEN_WIKILINK",
                        "path": relative[path],
                        "target": target,
                    }
                )
            else:
                incoming[resolved] += 1

    for required in REQUIRED_PAGES:
        path = root / required
        if not path.is_file():
            errors.append({"code": "MISSING_REQUIRED_PAGE", "path": required})

    durable = [
        path
        for path in paths
        if path.parent == root and path.name in {"index.md", "log.md"}
        or root / "wiki" in path.parents
    ]
    for path in durable:
        frontmatter = _frontmatter(texts[path])
        if frontmatter is None:
            errors.append({"code": "MISSING_FRONTMATTER", "path": relative[path]})
            continue
        for field in FRONTMATTER_FIELDS:
            if re.search(rf"(?m)^{re.escape(field)}\s*:", frontmatter) is None:
                errors.append(
                    {
                        "code": "MISSING_FRONTMATTER_FIELD",
                        "path": relative[path],
                        "field": field,
                    }
                )
        # The size warning exists to catch bloated semantic pages that should be
        # split or trimmed. log.md is append-only by Schema and grows monotonically,
        # and rewriting its history is forbidden, so it cannot act on the warning.
        # It is already special-cased for ORPHAN_WIKI_PAGE below for the same reason.
        if path.name != "log.md" and path.stat().st_size > 12_000:
            warnings.append(
                {
                    "code": "LARGE_WIKI_PAGE",
                    "path": relative[path],
                    "bytes": path.stat().st_size,
                }
            )
        if path.name not in {"index.md", "log.md"} and incoming[path] == 0:
            errors.append({"code": "ORPHAN_WIKI_PAGE", "path": relative[path]})

    tracked_obsidian = _tracked_obsidian(root)
    if tracked_obsidian:
        errors.append({"code": "TRACKED_OBSIDIAN_CONFIG", "paths": tracked_obsidian})

    state = texts.get(root / "PROJECT_STATE.md", "")
    if "MISSION_05_AUTONOMOUS_LLM_WIKI_IMPLEMENTATION_AND_REPAIR.md" not in state:
        errors.append({"code": "MISSION_05_NOT_ACTIVE_IN_STATE"})
    if "CONSUMED_NO_PASS_LINEAGE_CLOSED" not in state:
        errors.append({"code": "SELECTION_CONSUMED_STATE_NOT_RECORDED"})
    if "230ee092da8b72ec31b81e9126ce1f954856594cca87fb2274873779bfabc1ff" not in state:
        errors.append({"code": "SELECTION_RESULT_HASH_NOT_RECORDED"})
    if "SELECTION 2025:** `SEALED_UNACQUIRED" in state:
        errors.append({"code": "STALE_SELECTION_SEALED_STATE"})
    if "CLOSED_BY_USER" in state:
        errors.append({"code": "STALE_SELECTION_CLOSURE_STATE"})
    readme = texts.get(root / "README.md", "")
    for stale in (
        "BLOCKED_BY_DATA",
        "sin candidato congelado",
        "usuario declaró la SELECTION cerrada",
    ):
        if stale in readme:
            errors.append({"code": "STALE_README_STATE", "claim": stale})

    raw_without_links = sum(
        1
        for path, text in texts.items()
        if path not in durable and not WIKILINK_RE.search(text)
    )
    return {
        "schema_version": "1.0",
        "markdown_files": len(paths),
        "wiki_pages": len(durable),
        "wikilinks": link_count,
        "raw_markdown_without_wikilinks": raw_without_links,
        "errors": errors,
        "warnings": warnings,
        "passed": not errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = lint(args.root)
    rendered = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8", newline="\n")
    print(rendered, end="")
    raise SystemExit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
