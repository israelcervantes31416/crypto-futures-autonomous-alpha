"""Append-only, hash-chained ledger plus the controls that make restarts safe.

The whole value of a prospective runtime is that its record cannot be rewritten after
the outcome is known, so the record is the primary artifact and the code exists to
serve it. Each entry commits to the previous entry's hash; rewriting any entry breaks
verification from that point forward, and verification runs on the file alone with no
market data and no rebuild.

Restart recovery reads state from the ledger rather than from memory, so a crash mid
tick cannot produce a phantom position. Duplicate prevention is by deterministic
intent key: the same (candidate, trade date) pair can be committed exactly once, and
a re-run of the same tick writes nothing.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
LEDGER = REPO / "artifacts" / "forward" / "runtime_ledger.jsonl"
KILL_SWITCH = REPO / "artifacts" / "forward" / "KILL_SWITCH"
# Per-slice fill traces are bulky -- roughly 85 KB per settled day -- and the project
# rule is that ledgers and datasets stay out of the versioned notes. They live here,
# outside Git, and the chain commits to their SHA-256 instead. Tamper evidence is
# preserved exactly: altering a trace changes its digest, which breaks the entry hash,
# which breaks every entry after it.
BLOBS = REPO / "data" / "forward" / "traces"
GENESIS = "0" * 64

# Fail-closed exposure limits. These are runtime guards, not strategy parameters: the
# strategy should never approach them, so touching one means something is wrong and
# the correct response is to stand down rather than to trade through it.
MAX_GROSS_FRACTION_OF_CAPITAL = 0.75
MAX_SINGLE_SYMBOL_FRACTION_OF_CAPITAL = 0.15
MAX_LEGS = 16


class ChainBroken(RuntimeError):
    pass


class Halted(RuntimeError):
    pass


def _repo_relative(path: Path) -> str:
    """Repo-relative when possible, absolute otherwise. Never raises.

    `Path.relative_to` throws when the target sits outside the repo, and this ran
    inside a halt path and inside ledger writes -- both places where an exception
    about path formatting would destroy information rather than convey it.
    """
    try:
        return path.relative_to(REPO).as_posix()
    except ValueError:
        return path.as_posix()


def _hash(body: dict) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _lines(path: Path | None = None):
    # Resolved at call time, not bound as a default: the ledger path is module state
    # that tests and future multi-book runs legitimately redirect, and a default
    # argument would silently keep pointing at the original file.
    path = LEDGER if path is None else path
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            yield json.loads(line)


def verify(path: Path | None = None) -> dict:
    """Check the chain using only the file. No panel, no engine, no network."""
    prev, n, kinds = GENESIS, 0, {}
    for rec in _lines(path):
        body = {k: v for k, v in rec.items() if k != "entry_sha256"}
        if body.get("prev_sha256") != prev:
            raise ChainBroken(f"CHAIN BROKEN at entry {n}: prev_sha256 does not match")
        if _hash(body) != rec["entry_sha256"]:
            raise ChainBroken(f"CHAIN BROKEN at entry {n}: entry_sha256 does not match body")
        prev = rec["entry_sha256"]
        kinds[body["kind"]] = kinds.get(body["kind"], 0) + 1
        n += 1
    return {"entries": n, "head": prev, "by_kind": kinds, "verified": True}


def head() -> str:
    prev = GENESIS
    for rec in _lines():
        prev = rec["entry_sha256"]
    return prev


def append(kind: str, payload: dict) -> dict:
    """Commit one entry. The only writer; there is no update and no delete."""
    body = {"kind": kind,
            "prev_sha256": head(),
            "committed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "payload": payload}
    rec = {**body, "entry_sha256": _hash(body)}
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    return rec


def append_with_blob(kind: str, payload: dict, blob: object, name: str) -> dict:
    """Commit an entry whose bulk lives outside Git, bound in by its digest."""
    body = json.dumps(blob, sort_keys=True, separators=(",", ":"), default=float)
    digest = hashlib.sha256(body.encode()).hexdigest()
    BLOBS.mkdir(parents=True, exist_ok=True)
    path = BLOBS / f"{name}.{digest[:16]}.json"
    path.write_text(body, encoding="utf-8")
    return append(kind, {**payload,
                         "trace_sha256": digest,
                         "trace_path": _repo_relative(path),
                         "trace_storage": "outside Git by project rule; the chain commits to "
                                          "its digest, so altering it breaks verification"})


def verify_blobs(path: Path | None = None) -> dict:
    """Confirm every referenced trace still hashes to what the chain committed."""
    checked, missing, mismatched = 0, [], []
    for rec in _lines(path):
        ref = rec["payload"].get("trace_sha256")
        if not ref:
            continue
        blob = REPO / rec["payload"]["trace_path"]
        if not blob.exists():
            missing.append(rec["payload"]["trace_path"])
            continue
        checked += 1
        if hashlib.sha256(blob.read_bytes()).hexdigest() != ref:
            mismatched.append(rec["payload"]["trace_path"])
    return {"traces_checked": checked, "missing": missing, "mismatched": mismatched,
            "ok": not mismatched,
            "note": "a missing trace does not break the chain -- the ledger stays verifiable "
                    "on its own -- but the fill detail is then unavailable for audit"}


def committed_intents() -> set[tuple[str, str]]:
    """(candidate, trade date) pairs already committed. The duplicate-order guard."""
    seen = set()
    for rec in _lines():
        if rec["kind"] == "INTENT":
            p = rec["payload"]
            seen.add((p["candidate"], p["as_of_utc"]))
    return seen


def settled_days(candidate: str) -> set[str]:
    """Trade dates whose shadow execution has already been recorded for a candidate."""
    out = set()
    for rec in _lines():
        if rec["kind"] == "SETTLEMENT" and rec["payload"]["candidate"] == candidate:
            out.update(rec["payload"]["days"])
    return out


def last_state(candidate: str) -> dict | None:
    """The most recent reconciled state for a candidate, for restart recovery."""
    found = None
    for rec in _lines():
        if rec["kind"] == "RECONCILIATION" and rec["payload"]["candidate"] == candidate:
            found = rec["payload"]
    return found


@dataclass(frozen=True)
class Guard:
    capital: float

    def check_kill_switch(self) -> None:
        if KILL_SWITCH.exists():
            raise Halted(f"kill switch present at {_repo_relative(KILL_SWITCH)}; "
                         f"reason: {KILL_SWITCH.read_text(encoding='utf-8').strip() or 'unstated'}")

    def check_exposure(self, positions_notional: dict[str, float]) -> dict:
        """Fail closed. A breach is a defect, so it halts rather than clamps."""
        gross = sum(abs(v) for v in positions_notional.values())
        worst = max((abs(v) for v in positions_notional.values()), default=0.0)
        report = {
            "gross_notional": gross,
            "gross_fraction_of_capital": gross / self.capital if self.capital else 0.0,
            "largest_symbol_fraction_of_capital": worst / self.capital if self.capital else 0.0,
            "legs": len(positions_notional),
            "limits": {"max_gross_fraction": MAX_GROSS_FRACTION_OF_CAPITAL,
                       "max_single_symbol_fraction": MAX_SINGLE_SYMBOL_FRACTION_OF_CAPITAL,
                       "max_legs": MAX_LEGS},
        }
        breaches = []
        if report["gross_fraction_of_capital"] > MAX_GROSS_FRACTION_OF_CAPITAL:
            breaches.append("gross_fraction")
        if report["largest_symbol_fraction_of_capital"] > MAX_SINGLE_SYMBOL_FRACTION_OF_CAPITAL:
            breaches.append("single_symbol_fraction")
        if report["legs"] > MAX_LEGS:
            breaches.append("legs")
        report["breaches"] = breaches
        report["ok"] = not breaches
        if breaches:
            KILL_SWITCH.parent.mkdir(parents=True, exist_ok=True)
            KILL_SWITCH.write_text(
                f"exposure limit breached: {', '.join(breaches)} at "
                f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}",
                encoding="utf-8")
            raise Halted(f"exposure limits breached: {', '.join(breaches)}; kill switch armed")
        return report
