"""The builder's small rules: its own tests fail first in a fix round too, key-shaped fixtures are built from pieces at
run time, each push is confirmed landed with `git status -sb`, and no failure artifacts are committed; the startup stays
at least 2 KB under its cap and the budget check passes.

R132 (AC242), rows 507, 537 and 587 of internal-docs/skills-gaps.md. Contract: tests/S12z/CONTRACT.md.

Each rule counts when ONE line (a paragraph, a bullet or a table row) of the builder's rules carries it by its operative
words; "the builder's rules" are agents/laravel-builder.md followed by its on-demand reference (builder-procedures.md),
as in the earlier builder gates. The startup room is read as the earlier room gate read it
(tests/gate/test_builder_room_and_moved_procedures.py): at most 40960 bytes, 2 KB under the 43008 byte cap.

Run: python3 -m unittest discover -s tests/gate -p 'test_builder_fix_round_tests_key_fixtures_pushes_and_artifacts.py'
"""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from builder_procedures import builder_rules  # noqa: E402
from skill_content import REPO, line_in  # noqa: E402
from test_builder_startup_headroom import budget_module, startup  # noqa: E402

STARTUP_CAP = 43008  # the builder's startup cap (48 KB less 6 KB)
REQUIRED_ROOM = 2048  # the room the criterion asks under that cap
BUILDER = REPO / "agents/laravel-builder.md"


class TheBuilderRules(unittest.TestCase):
    """R132, AC242 (rows 507, 537, 587)."""

    def test_the_builders_own_tests_fail_first_in_a_fix_round_too(self):
        line_in(self, builder_rules(self), r"\bfix rounds?\b", r"\bown tests?\b", r"fail\w* first|red first|first fail\w*|first run (is )?red",
                label="the builder's own tests fail first in a fix round too")

    def test_key_shaped_fixtures_are_built_from_pieces_at_run_time(self):
        line_in(self, builder_rules(self), r"key-shaped", r"\bfixtures?\b", r"\bpieces\b|\bparts\b|concatenat\w*|assembl\w*",
                r"run[- ]?time", label="key-shaped fixtures are built from pieces at run time")

    def test_each_push_is_confirmed_landed_with_git_status_sb(self):
        line_in(self, builder_rules(self), r"git status -sb", r"\bpush\w*", r"\bahead\b|\blanded\b",
                label="each push is confirmed landed: `git status -sb` shows nothing ahead")

    def test_no_failure_artifacts_are_committed(self):
        line_in(self, builder_rules(self), r"failure artifacts?", r"\bscreenshots?\b", r"\bcommit\w*", r"\bnever\b|\bno\b|\bnot\b",
                label="no failure artifacts (screenshots, runner output folders) are committed")

    def test_the_builder_startup_stays_at_least_2_kb_under_its_cap(self):
        total, budget = startup(budget_module(), BUILDER)
        self.assertEqual(budget, 48 * 1024, "the builder is counted against the 48 KB agent budget")
        self.assertLessEqual(total, STARTUP_CAP - REQUIRED_ROOM,
                             f"builder startup is {total} bytes, {STARTUP_CAP - total} under its {STARTUP_CAP} byte "
                             f"cap; at least {REQUIRED_ROOM} bytes must stay free")

    def test_the_budget_check_passes_for_every_agent(self):
        run = subprocess.run([sys.executable, str(REPO / "scripts/agent_budget.py")], capture_output=True, text=True,
                             cwd=REPO)
        self.assertEqual(run.returncode, 0, "scripts/agent_budget.py fails\n" + run.stdout + run.stderr)


if __name__ == "__main__":
    unittest.main()
