"""Gate writer rules from a package's gate round, as R134 leaves them: a Testbench package is probed in the checkout, so
the gate writer no longer copies the checkout's git-ignored composer.lock and Testbench skeleton .env into a worktree (the
worktree is forbidden), and two suites never share the pinned test database at once (each run writes its own output
file, after a check for leftover runs).

Requirement R40 (AC63, AC64). Gaps rows 393 and 394.
Contract: tests/S12i/CONTRACT.md, section 2.
Amended by R134 (tests/S12aa/CONTRACT.md, Round 2): the two worktree rules are replaced by their negative forms.

A rule counts only when one paragraph or bullet of agents/laravel-gate-writer.md carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_testbench_worktrees_and_shared_test_databases.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


def gate_writer(test: unittest.TestCase) -> str:
    return agent(test, "laravel-gate-writer")


class TestbenchProbeNeedsNoWorktreeFiles(unittest.TestCase):
    """R40, AC63 (row 393); R134: no worktree, so no ignored lock file or skeleton .env is copied into one."""

    def test_a_testbench_package_is_probed_in_the_checkout_and_no_line_copies_the_ignored_files_into_a_worktree(self):
        text = gate_writer(self)
        line_in(self, text, r"\bpassab\w+", r"\bcheckout\b", r"\bnever\b", r"worktree",
                label="the probe runs in the checkout itself, never in a worktree")
        offenders = [line.strip()[:100] for line in text.splitlines()
                     if re.search(r"testbench-core/laravel/\.env|\bcomposer\.lock\b[^.;]{0,80}\bbefore\b[^.;]{0,40}\binstall", line, re.I)]
        self.assertEqual([], offenders, "a line still tells the writer to copy the checkout's ignored composer.lock or "
                                        "the skeleton .env into a probe copy")


class OneSuiteOnTheSharedTestDatabase(unittest.TestCase):
    """R40, AC64 (row 394); R134: with no worktree suite, a leftover run on the shared test database is what is checked."""

    def test_a_leftover_run_on_the_same_test_database_is_checked_before_a_suite_run(self):
        line = line_in(self, gate_writer(self), r"\bleftover\b", r"same test database", r"\bsuite run\b", r"own output file",
                       label="each suite run writes its own output file, after a check for leftover runs: a leftover "
                             "run on the same test database drops tables under the next one")
        self.assertRegex(line, r"(?i)\bdrops?\b", "the harm named: tables dropped under the next run")


if __name__ == "__main__":
    unittest.main()
