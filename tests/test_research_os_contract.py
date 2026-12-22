from __future__ import annotations

import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OLD_STATE = (
    r"C:\Users\israe\Desktop\Trading\01_KNOWLEDGE\PROJECTS"
    r"\crypto-futures-autonomous-alpha\PROJECT_STATE.md"
)
VAULT_ID = "d9259a688e9cf941"


class ResearchOSContractTests(unittest.TestCase):
    def test_agent_routers_use_canonical_root_state(self) -> None:
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        claude = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
        for content in (agents, claude):
            self.assertIn("PROJECT_STATE.md", content)
            self.assertIn(VAULT_ID, content)
            self.assertNotIn(OLD_STATE, content)

    def test_state_and_active_missions_share_vault_contract(self) -> None:
        state = (ROOT / "PROJECT_STATE.md").read_text(encoding="utf-8")
        mission_03 = (
            ROOT
            / "docs/missions/MISSION_03_AUTONOMOUS_ALPHA_TO_PROFITABLE_BINANCE_FUTURES_OPERATION.md"
        ).read_text(encoding="utf-8")
        mission_04 = (
            ROOT
            / "docs/missions/MISSION_04_AUTONOMOUS_RESEARCH_OS_AND_CANONICAL_VAULT_RECONCILIATION.md"
        ).read_text(encoding="utf-8")
        for content in (state, mission_03, mission_04):
            self.assertIn(VAULT_ID, content)
        self.assertIn("canonical_vault_root", state)
        # The invariant is that the state records these two splits as sealed. It used to
        # be asserted as one exact sentence, which coupled a governance fact to a
        # paragraph's wording; the MISSION-08 reconciliation moved the fact into a table
        # and the assertion failed while nothing about the fact had changed. Assert the
        # fact, and require it on a single line so an unrelated pair of mentions cannot
        # satisfy it by accident.
        sealed = [
            line
            for line in state.splitlines()
            if "B24/B10 TEST y CONFIRMATION" in line and "SEALED_UNOPENED" in line
        ]
        self.assertTrue(
            sealed, "PROJECT_STATE.md must record B24/B10 TEST and CONFIRMATION as SEALED_UNOPENED"
        )

    def test_obsidian_configuration_is_local_and_ignored(self) -> None:
        tracked = subprocess.check_output(
            ["git", "ls-files", "--", ".obsidian"], cwd=ROOT, text=True
        ).strip()
        self.assertEqual(tracked, "")
        # A path inside the folder: the rule only matches a directory, and a fresh clone has none.
        ignored = subprocess.run(
            ["git", "check-ignore", "-q", ".obsidian/app.json"], cwd=ROOT, check=False
        )
        self.assertEqual(ignored.returncode, 0)


if __name__ == "__main__":
    unittest.main()
