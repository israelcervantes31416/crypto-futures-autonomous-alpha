"""MISSION-08 section 5 -- clean resumption test, as a re-runnable harness.

The question the mission asks is whether an agent with no prior context can resume from
a handful of files. A prose claim that it can is worth nothing: it decays the moment the
files change. So this encodes the test mechanically.

For each of the twelve questions MISSION-08 requires, it declares a machine-checkable
marker and asserts the marker is present **inside the allowed disclosure path** -- contract,
index.md, up to four focal pages, and canonical state only for questions that require it.
It also reports which file supplies each answer, so a question answered only by a file
outside the budget fails loudly.

What this proves: the answers are findable within the budget, and stay findable as the
files evolve. What it does not prove: that a model reasons correctly from them. That is
not something a lint can assert, and pretending otherwise would be the kind of
reassuring noise this project keeps refusing to produce.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

# Minimal initial context, followed by focal disclosure and state on demand.
CONTRACT = "CLAUDE.md"
STATE = "PROJECT_STATE.md"
ROUTER = "index.md"
FOCAL = (
    "wiki/Economic State.md",
    "wiki/Alpha Memory.md",
    "wiki/Execution and Runtime.md",
    "wiki/Splits and Gates.md",
)

# Question -> one or more regexes, any of which counts as the answer being present.
QUESTIONS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "objetivo economico",
        (r"netamente\s+rentable", r"net-?profitable"),
    ),
    (
        "autoridad y jerarquia",
        (r"unica\s+autoridad\s+externa\s+vinculante", r"única autoridad externa vinculante"),
    ),
    (
        "candidato operativo",
        (r"(?m)^operational_candidate\s*:\s*LINEAGE_\d+",),
    ),
    (
        "benchmark cientifico",
        (r"(?m)^scientific_benchmark\s*:\s*LINEAGE_\d+",),
    ),
    (
        "que esta demostrado y que no",
        (r"TRAIN-informed", r"TRAIN-selected"),
    ),
    (
        "estado del runtime",
        (r"CryptoFuturesShadowRuntime",),
    ),
    (
        "estado del canary",
        (r"claude_canary_execute\.py",),
    ),
    (
        "splits consumidos",
        (r"CONSUMED_NO_PASS",),
    ),
    (
        "splits sellados",
        (r"SEALED_UNOPENED", r"SEALED_UNACQUIRED"),
    ),
    (
        "que puede hacer autonomamente",
        (r"MISSION-06\s+§7", r"MISSION-06 .7"),
    ),
    (
        "que exige gate humano",
        (r"autorizaci.n\s+humana\s+expl.cita",),
    ),
    (
        "rama autoritativa",
        (r"(?m)^active_branch\s*:\s*\S+",),
    ),
    (
        "PR autoritativo",
        (r"(?m)^active_pr\s*:\s*\d+", r"/pull/\d+"),
    ),
    (
        # Reframed after the MISSION-08 merge, and the reason matters more than the regex.
        # This used to ask whether `main` was BEHIND, matching "commits por detras" and
        # "No empieces desde main" -- true while the work sat in two unmerged stacked PRs. Once
        # they merged, `main` became the authority and those phrases were correctly removed from
        # the state, so the check failed on a state that had become MORE accurate. The durable
        # need it was protecting is not "is main behind" but "which base is authoritative", and
        # that is what it now asserts. Re-inserting the old wording to make the test pass would
        # have put a false claim back into the state file.
        "cual es la base autoritativa",
        (r"Empieza desde .main", r"contiene .ntegramente", r"base correcta"),
    ),
    (
        "siguiente accion exacta",
        (r"claude_runtime_tick\.py",),
    ),
    (
        "ubicacion de la evidencia primaria",
        (r"artifacts/freezes", r"artifacts/results"),
    ),
    (
        "riesgo de composicion del universo declarado",
        (r"survivorship", r"composici.n"),
    ),
    (
        "Demo no demuestra rentabilidad",
        (r"no\s+demuestra\s+rentabilidad", r"not\s+evidence\s+of\s+profitability"),
    ),
)


def _git_show(root: Path, ref: str, path: str) -> int:
    process = subprocess.run(
        ["git", "show", f"{ref}:{path}"],
        cwd=root,
        capture_output=True,
        check=False,
    )
    return len(process.stdout) if process.returncode == 0 else 0


def run(root: Path, baseline_ref: str) -> dict[str, object]:
    root = root.resolve()
    initial = [CONTRACT, ROUTER]
    budget = [*initial, *FOCAL, STATE]
    missing = [name for name in budget if not (root / name).is_file()]
    texts = {
        name: (root / name).read_text(encoding="utf-8")
        for name in budget
        if (root / name).is_file()
    }
    sizes = {name: len(text.encode("utf-8")) for name, text in texts.items()}

    answers = []
    for question, patterns in QUESTIONS:
        found_in = []
        for name, text in texts.items():
            if any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns):
                found_in.append(name)
        answers.append(
            {
                "question": question,
                "answered": bool(found_in),
                "supplied_by": found_in,
            }
        )

    unanswered = [entry["question"] for entry in answers if not entry["answered"]]

    # Initial context cost excludes canonical state: it is disclosed only on demand.
    before = {
        name: _git_show(root, baseline_ref, name)
        for name in initial
    }
    after = {name: sizes.get(name, 0) for name in initial}

    return {
        "test": "m08_cold_start_resumption",
        "baseline_ref": baseline_ref,
        "budget_files": budget,
        "initial_files": initial,
        "budget_files_missing": missing,
        "budget_bytes": sizes,
        "budget_bytes_total": sum(sizes.values()),
        "core_context_bytes_before": before,
        "core_context_bytes_before_total": sum(before.values()),
        "core_context_bytes_after": after,
        "core_context_bytes_after_total": sum(after.values()),
        "core_context_reduction_fraction": (
            round(1 - sum(after.values()) / sum(before.values()), 4)
            if sum(before.values())
            else None
        ),
        "questions_total": len(QUESTIONS),
        "questions_answered": len(QUESTIONS) - len(unanswered),
        "unanswered": unanswered,
        "answers": answers,
        "scope": (
            "verifies that each required answer is FINDABLE inside the allowed budget and "
            "reports which file supplies it. It does not and cannot verify that a model "
            "reasons correctly from those files."
        ),
        "passed": not missing and not unanswered,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--baseline-ref",
        default="HEAD",
        help="git ref to measure the pre-reconciliation context cost against",
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = run(args.root, args.baseline_ref)
    rendered = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8", newline="\n")
    print(rendered, end="")
    raise SystemExit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
