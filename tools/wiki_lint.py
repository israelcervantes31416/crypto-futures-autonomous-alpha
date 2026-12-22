"""Small deterministic lint for the repository-backed Obsidian wiki.

Two jobs. The original one is graph hygiene: broken wikilinks, ambiguous basenames,
missing frontmatter, orphans, versioned `.obsidian`.

The second, added by MISSION-08, is **drift**. The wiki decayed in a specific,
reproducible way: current state got copied into permanent contracts, into the router
and into historical pages, and the copies went stale at different rates. Every check
below encodes one instance of that failure that actually happened. They are cheap and
literal on purpose -- a semantic system would be a second thing to maintain, and the
observed drift does not need one.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path


WIKILINK_RE = re.compile(r"\[\[([^\]]+)\]\]")
MD_LINK_RE = re.compile(r"\]\(([^)]+)\)")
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
    "wiki/Economic State.md",
    "wiki/Alpha Memory.md",
    "wiki/Quant Methods.md",
    "wiki/Data and Signals.md",
    "wiki/Execution and Runtime.md",
    "DATA_CATALOG.json",
)
FRONTMATTER_FIELDS = ("id", "type", "status", "updated", "sources")

STATE_AUTHORITY = "PROJECT_STATE.md"
CONTRACTS = ("CLAUDE.md", "AGENTS.md")
ROUTING_SURFACE = ("index.md", "README.md", "PROJECT_STATE.md")

# Append-only by Schema: they grow monotonically and rewriting them is forbidden, so
# they cannot act on a size warning.
APPEND_ONLY = {"log.md", "DECISIONS.md"}

# Pages with their own budget, checked separately below.
OWN_SIZE_BUDGET = {"PROJECT_STATE.md": 24_000, "index.md": 8_000}
GENERIC_PAGE_BUDGET = 12_000

# A candidate *role* is current state and belongs to one file. A lineage *verdict* is
# permanent and belongs to its page. These markers assert a role.
ROLE_MARKERS = (
    "candidato vigente",
    "candidato operativo vigente",
    "candidato live-eligible vigente",
    "standing candidate",
    "STANDING_CANDIDATE",
)

# Evidence and immutable history may say whatever was true when they were written.
EVIDENCE_PREFIXES = ("artifacts/", "docs/", "fixtures/", "experiment_registry/", "tests/")
HISTORY_FILES = {"log.md"}

CANTRADE_TRUE_RE = re.compile(r"canTrade`?\s*[:=]\s*`?\s*true", re.IGNORECASE)
CANTRADE_FALSE_RE = re.compile(r"canTrade`?\s*[:=]\s*`?\s*false", re.IGNORECASE)
RETRACTION_MARKERS = ("retirad", "withdraw", "bug", "~~", "supersed", "corregid", "corrected")

EIGHTY_K_RE = re.compile(r"\$?~?\$?80[,.]?000|\$80k", re.IGNORECASE)
EIGHTY_K_QUALIFIERS = ("16 slice", "16-slice", "dieciseis", "dieciséis", "routing")

HEX64_RE = re.compile(r"\b[0-9a-f]{64}\b")
LINEAGE_RE = re.compile(r"Lineage-0\d\d|\bL0[23]\d\b")
PERCENT_RE = re.compile(r"\d+\.\d+\s*%")
PR_RE = re.compile(r"PR\s*#\d+|/pull/\d+")
SEALED_STATE_RE = re.compile(r"SEALED_UN\w+|CONSUMED_NO_PASS")

DATASET_PATH_RE = re.compile(r"\b(?:data|artifacts/forward)[/\\][A-Za-z0-9_][A-Za-z0-9_./\\-]*")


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


def _is_noncanonical(text: str) -> bool:
    """Archived material declares itself out of the graph.

    Without this, an archived copy of the state file would inject hundreds of
    incoming edges and would compete with the live authority it was archived from.
    """
    frontmatter = _frontmatter(text)
    if frontmatter is None:
        return False
    return re.search(r"(?m)^exclude_from_context\s*:\s*true\s*$", frontmatter) is not None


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


def _git(root: Path, *args: str) -> str | None:
    if not (root / ".git").exists():
        return None
    process = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, check=False
    )
    return process.stdout.strip() if process.returncode == 0 else None


def _normalise_contract(text: str) -> str:
    """Strip the only differences the two contracts are allowed to have."""
    text = text.replace("CLAUDE.md", "@CONTRACT@").replace("AGENTS.md", "@CONTRACT@")
    text = text.replace("Claude Code", "@AGENT@").replace("Codex", "@AGENT@")
    # The hierarchy line names the reader's own contract first; order is not a difference.
    text = re.sub(
        r"\(`@CONTRACT@` para @AGENT@, `@CONTRACT@` para @AGENT@\)",
        "(@CONTRACTS@)",
        text,
    )
    return text


def lint(root: Path) -> dict[str, object]:
    root = root.resolve()
    all_paths = _markdown_files(root)
    all_texts = {path: path.read_text(encoding="utf-8") for path in all_paths}

    noncanonical = [path for path in all_paths if _is_noncanonical(all_texts[path])]
    paths = [path for path in all_paths if path not in set(noncanonical)]
    texts = {path: all_texts[path] for path in paths}
    relative = {path: path.relative_to(root).as_posix() for path in all_paths}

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
        if not (root / required).is_file():
            errors.append({"code": "MISSING_REQUIRED_PAGE", "path": required})

    durable = [
        path
        for path in paths
        if (path.parent == root and path.name in {"index.md", "log.md", "PROJECT_STATE.md", "DECISIONS.md"})
        or root / "wiki" in path.parents
    ]
    for path in durable:
        name = relative[path]
        frontmatter = _frontmatter(texts[path])
        if frontmatter is None:
            errors.append({"code": "MISSING_FRONTMATTER", "path": name})
            continue
        for field in FRONTMATTER_FIELDS:
            if re.search(rf"(?m)^{re.escape(field)}\s*:", frontmatter) is None:
                errors.append(
                    {"code": "MISSING_FRONTMATTER_FIELD", "path": name, "field": field}
                )
        size = path.stat().st_size
        if name in OWN_SIZE_BUDGET:
            if size > OWN_SIZE_BUDGET[name]:
                warnings.append(
                    {
                        "code": "NARRATIVE_DRIFT",
                        "path": name,
                        "bytes": size,
                        "budget": OWN_SIZE_BUDGET[name],
                        "note": "state and router must stay compact; move detail to a semantic page or log.md",
                    }
                )
        elif name not in APPEND_ONLY and size > GENERIC_PAGE_BUDGET:
            warnings.append({"code": "LARGE_WIKI_PAGE", "path": name, "bytes": size})
        if path.name not in {"index.md", "log.md"} and incoming[path] == 0:
            errors.append({"code": "ORPHAN_WIKI_PAGE", "path": name})

    tracked_obsidian = _tracked_obsidian(root)
    if tracked_obsidian:
        errors.append({"code": "TRACKED_OBSIDIAN_CONFIG", "paths": tracked_obsidian})

    # ---------------------------------------------------------------- drift checks

    def active_surface() -> list[Path]:
        out = []
        for path in paths:
            name = relative[path]
            if name in HISTORY_FILES:
                continue
            if name.startswith(EVIDENCE_PREFIXES):
                continue
            out.append(path)
        return out

    active = active_surface()
    state_path = root / STATE_AUTHORITY
    state_text = texts.get(state_path, "")

    # 1. A candidate role declared anywhere but the state file.
    for path in active:
        name = relative[path]
        if name == STATE_AUTHORITY:
            continue
        lowered = texts[path].casefold()
        for marker in ROLE_MARKERS:
            if marker.casefold() in lowered:
                errors.append(
                    {
                        "code": "CANDIDATE_ROLE_OUTSIDE_STATE",
                        "path": name,
                        "marker": marker,
                        "note": "a lineage verdict is permanent and belongs here; a role is current state and belongs only in PROJECT_STATE.md",
                    }
                )

    # 2. Exactly one operational candidate and one benchmark, machine readable.
    state_frontmatter = _frontmatter(state_text) or ""
    for field in ("operational_candidate", "scientific_benchmark", "active_branch"):
        declared = re.findall(rf"(?m)^{field}\s*:\s*(\S.*)$", state_frontmatter)
        if not declared:
            errors.append({"code": "STATE_FIELD_NOT_DECLARED", "field": field})
        elif len(declared) > 1:
            errors.append(
                {
                    "code": "MULTIPLE_OPERATIONAL_CANDIDATES"
                    if field == "operational_candidate"
                    else "DUPLICATE_STATE_FIELD",
                    "field": field,
                    "values": declared,
                }
            )

    # 3. canTrade asserted both ways on the routing surface.
    for name in ROUTING_SURFACE:
        path = root / name
        if path not in texts:
            continue
        true_lines = [
            line for line in texts[path].splitlines() if CANTRADE_TRUE_RE.search(line)
        ]
        false_lines = [
            line
            for line in texts[path].splitlines()
            if CANTRADE_FALSE_RE.search(line)
            and not any(mark in line.casefold() for mark in RETRACTION_MARKERS)
        ]
        if true_lines and false_lines:
            errors.append(
                {
                    "code": "CANTRADE_CONTRADICTION",
                    "path": name,
                    "false_claim": false_lines[0].strip()[:160],
                }
            )

    # 4. $80,000 described without saying it is the 16-slice routing requirement.
    for path in active:
        for number, line in enumerate(texts[path].splitlines(), start=1):
            if not EIGHTY_K_RE.search(line):
                continue
            if not any(q in line.casefold() for q in EIGHTY_K_QUALIFIERS):
                errors.append(
                    {
                        "code": "EIGHTY_K_AS_GENERAL_FLOOR",
                        "path": relative[path],
                        "line": number,
                        "text": line.strip()[:160],
                        "note": "it is the full 16-slice routing requirement, not a floor for any validation",
                    }
                )

    # 5. Archived material linked from the live graph.
    for path in active:
        for match in list(WIKILINK_RE.finditer(texts[path])) + list(
            MD_LINK_RE.finditer(texts[path])
        ):
            target = match.group(1).replace("\\", "/").casefold()
            if ".previous" in target or "docs/archive" in target:
                errors.append(
                    {
                        "code": "ARCHIVE_LINKED_FROM_ACTIVE_WIKI",
                        "path": relative[path],
                        "target": match.group(1),
                    }
                )

    # 6. Contracts carrying state, or drifting apart.
    for name in CONTRACTS:
        path = root / name
        if path not in texts:
            errors.append({"code": "MISSING_REQUIRED_PAGE", "path": name})
            continue
        text = texts[path]
        for code, pattern in (
            ("CONTRACT_CARRIES_LINEAGE", LINEAGE_RE),
            ("CONTRACT_CARRIES_METRIC", PERCENT_RE),
            ("CONTRACT_CARRIES_HASH", HEX64_RE),
            ("CONTRACT_CARRIES_PR", PR_RE),
            ("CONTRACT_CARRIES_SPLIT_STATE", SEALED_STATE_RE),
            ("CONTRACT_CARRIES_ACCOUNT_PERMISSION", CANTRADE_TRUE_RE),
        ):
            found = pattern.search(text)
            if found:
                errors.append(
                    {"code": code, "path": name, "match": found.group(0)[:80]}
                )
        if STATE_AUTHORITY not in text:
            errors.append({"code": "CONTRACT_OMITS_STATE_AUTHORITY", "path": name})

    if all((root / name) in texts for name in CONTRACTS):
        left = _normalise_contract(texts[root / CONTRACTS[0]])
        right = _normalise_contract(texts[root / CONTRACTS[1]])
        if left != right:
            left_lines, right_lines = left.splitlines(), right.splitlines()
            first = next(
                (
                    index
                    for index, (a, b) in enumerate(zip(left_lines, right_lines))
                    if a != b
                ),
                min(len(left_lines), len(right_lines)),
            )
            errors.append(
                {
                    "code": "CONTRACTS_NOT_SYMMETRIC",
                    "first_divergent_line": first + 1,
                    "claude": left_lines[first] if first < len(left_lines) else "<eof>",
                    "codex": right_lines[first] if first < len(right_lines) else "<eof>",
                }
            )

    # 7. README duplicating changing state.
    readme = texts.get(root / "README.md", "")
    for code, pattern in (
        ("README_CARRIES_LINEAGE", LINEAGE_RE),
        ("README_CARRIES_METRIC", PERCENT_RE),
        ("README_CARRIES_HASH", HEX64_RE),
        ("README_CARRIES_PR", PR_RE),
        ("README_CARRIES_SPLIT_STATE", SEALED_STATE_RE),
    ):
        found = pattern.search(readme)
        if found:
            errors.append({"code": code, "match": found.group(0)[:80]})
    for stale in (
        "BLOCKED_BY_DATA",
        "sin candidato congelado",
        "usuario declaró la SELECTION cerrada",
    ):
        if stale in readme:
            errors.append({"code": "STALE_README_STATE", "claim": stale})

    # 8. Datasets mentioned by the live wiki but absent from the master catalog.
    catalog_path = root / "DATA_CATALOG.json"
    catalog_text = (
        catalog_path.read_text(encoding="utf-8").replace("\\\\", "/").replace("\\", "/")
        if catalog_path.is_file()
        else ""
    )
    for path in active:
        for match in DATASET_PATH_RE.finditer(texts[path]):
            candidate = match.group(0).replace("\\", "/").rstrip("`.,;:)")
            if candidate.count("/") < 2 and not candidate.endswith(
                (".npz", ".json", ".jsonl")
            ):
                continue
            if candidate not in catalog_text:
                # A parent directory registered in the catalog covers its children.
                parent = candidate.rsplit("/", 1)[0]
                if parent and parent in catalog_text:
                    continue
                errors.append(
                    {
                        "code": "UNCATALOGUED_DATASET",
                        "path": relative[path],
                        "dataset": candidate,
                    }
                )

    # 9. Unmerged work must be reachable: branch and PR named in the state.
    #
    # Corrected after the MISSION-08 merge exposed the flaw. The PR clause used to fire on any
    # non-main branch, but a branch freshly cut from main has no unmerged work and therefore
    # nothing for a PR to describe -- demanding one would have forced a stale or invented
    # reference into the state, which is the exact drift these invariants exist to prevent. The
    # branch must always be named; a PR is required only once the branch is actually ahead.
    #
    # An archived project has no active branch. Maintenance and contributor branches come and
    # go, and naming each one in the state would again record something that expires.
    archived = re.search(r"(?m)^status\s*:\s*ARCHIVED_", state_frontmatter) is not None
    branch = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
    if branch and branch not in {"main", "HEAD"} and not archived:
        if branch not in state_text:
            errors.append({"code": "ACTIVE_BRANCH_MISSING_FROM_STATE", "branch": branch})
        ahead = _git(root, "rev-list", "--count", f"main..{branch}")
        try:
            commits_ahead = int(ahead) if ahead is not None else 0
        except ValueError:
            commits_ahead = 0
        if commits_ahead > 0 and not PR_RE.search(state_text):
            errors.append({"code": "ACTIVE_PR_MISSING_FROM_STATE", "branch": branch,
                           "commits_ahead_of_main": commits_ahead})

    # 10. Archived files must carry all three marks, or they still compete.
    archive_dir = root / "docs" / "archive"
    if archive_dir.is_dir():
        for path in sorted(archive_dir.rglob("*.md")):
            frontmatter = _frontmatter(all_texts.get(path, "")) or ""
            missing = [
                mark
                for mark, pattern in (
                    ("status: archived-noncanonical", r"(?m)^status\s*:\s*archived-noncanonical\s*$"),
                    ("authority: none", r"(?m)^authority\s*:\s*none\s*$"),
                    ("exclude_from_context: true", r"(?m)^exclude_from_context\s*:\s*true\s*$"),
                )
                if re.search(pattern, frontmatter) is None
            ]
            if missing:
                errors.append(
                    {
                        "code": "ARCHIVE_FILE_NOT_MARKED",
                        "path": relative[path],
                        "missing": missing,
                    }
                )

    # 11. Durable governance facts that must never silently vanish from the state.
    if not re.search(r"docs/missions/MISSION_\d+_[A-Z0-9_]+\.md", state_text):
        errors.append({"code": "ACTIVE_MISSION_NOT_NAMED_IN_STATE"})
    for match in re.finditer(r"docs/missions/(MISSION_\d+_[A-Z0-9_]+)\.md", state_text):
        if not (root / "docs" / "missions" / f"{match.group(1)}.md").is_file():
            errors.append(
                {"code": "MISSION_REFERENCE_UNRESOLVABLE", "mission": match.group(1)}
            )
    if "CONSUMED_NO_PASS_LINEAGE_CLOSED" not in state_text:
        errors.append({"code": "SELECTION_CONSUMED_STATE_NOT_RECORDED"})
    if "230ee092da8b72ec31b81e9126ce1f954856594cca87fb2274873779bfabc1ff" not in state_text:
        errors.append({"code": "SELECTION_RESULT_HASH_NOT_RECORDED"})
    if "SELECTION 2025:** `SEALED_UNACQUIRED" in state_text:
        errors.append({"code": "STALE_SELECTION_SEALED_STATE"})
    if "CLOSED_BY_USER" in state_text:
        errors.append({"code": "STALE_SELECTION_CLOSURE_STATE"})

    raw_without_links = sum(
        1
        for path, text in texts.items()
        if path not in durable and not WIKILINK_RE.search(text)
    )
    return {
        "schema_version": "2.0",
        "markdown_files": len(paths),
        "noncanonical_excluded": [relative[path] for path in noncanonical],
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
