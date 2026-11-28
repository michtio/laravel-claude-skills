"""Lists that several agents restate stay whole in every copy: the database-wiping traits, the forbidden write
commands of the read-only agents, and the runner clause.

Requirements R15, R16, R17. Gaps row 280: S11c found each copy drifted (the debugger left out
LazilyRefreshDatabase and "ask or stop", the planner's runner rule did not name the profile, the review checker's
forbidden writes left out `cp`), fixed by hand in 63fc775 with nothing deterministic to keep them in step. This
gate is that check. It is green by design on 63fc775 and later; each case goes red when one item is dropped from
one agent's copy (checked by mutation when the gate was written).
Contract: tests/S11d/CONTRACT.md, section 7.

Run: python3 -m unittest discover -s tests/gate -p 'test_shared_agent_lists.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, read  # noqa: E402

AGENTS = sorted((REPO / "agents").glob("*.md"))

WIPING_TRAITS = ("RefreshDatabase", "DatabaseMigrations", "DatabaseTruncation", "LazilyRefreshDatabase")

# The forbidden file writes of a read-only agent, as each one spells them in backticks.
WRITE_FORMS = ("`>`", "`>>`", "`tee`", "`touch`", "`mkdir`", "`rm`", "`mv`", "`cp`", "`sed -i`", "`git diff --output=`")

# Agents that run commands themselves and so must ask or stop when no runner is known.
RUNS_COMMANDS = ("laravel-builder", "laravel-debugger")


class SharedLists(unittest.TestCase):
    def test_the_agents_exist(self):
        self.assertGreaterEqual(len(AGENTS), 7, "agents/ holds fewer than the seven agents")

    def test_every_agent_naming_a_wiping_trait_names_all_four(self):
        for path in AGENTS:
            text = read(path)
            named = [t for t in WIPING_TRAITS if re.search(rf"\b{t}\b", text)]
            if named:
                with self.subTest(agent=path.stem):
                    self.assertEqual(named, list(WIPING_TRAITS), f"{path.name} names only {named} of the wiping traits")

    def test_every_forbidden_write_list_is_whole(self):
        lists = 0
        for path in AGENTS:
            text = read(path)
            for line in text.splitlines():
                if "file writes of any kind" not in line:
                    continue
                lists += 1
                with self.subTest(agent=path.stem):
                    missing = [w for w in WRITE_FORMS if w not in line]
                    self.assertEqual(missing, [], f"{path.name}: the forbidden write list leaves out {missing}")
        self.assertGreaterEqual(lists, 4, "fewer than four agents carry a forbidden write list (planner, checker, both reviewers)")

    def test_every_runner_clause_names_the_profile(self):
        for path in AGENTS:
            text = read(path)
            if '"runner"' in text or "`runner`" in text:
                with self.subTest(agent=path.stem):
                    self.assertIn(".ai/skills-profile.json", text, f"{path.name} has a runner clause that does not name .ai/skills-profile.json")

    def test_agents_that_run_commands_ask_or_stop_without_a_runner(self):
        for stem in RUNS_COMMANDS:
            with self.subTest(agent=stem):
                self.assertRegex(read(REPO / "agents" / f"{stem}.md"), r"(?i)ask or stop",
                                 f"{stem}.md has no 'ask or stop' when no runner is known")


if __name__ == "__main__":
    unittest.main()
