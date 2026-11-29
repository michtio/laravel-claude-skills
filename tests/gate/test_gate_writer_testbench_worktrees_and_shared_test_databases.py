"""Gate writer rules from a package's gate round: a scratch worktree of a Testbench package with its own vendor/ needs
the checkout's git-ignored composer.lock (to install the same versions) and the Testbench skeleton's .env (its APP_KEY),
or every test fails with MissingAppKeyException; and the worktree's suite and the checkout's suite share the pinned
test database, so the two never run at the same time.

Requirement R40 (AC63, AC64). Gaps rows 393 and 394.
Contract: tests/S12i/CONTRACT.md, section 2.

A rule counts only when one paragraph or bullet of agents/laravel-gate-writer.md carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_testbench_worktrees_and_shared_test_databases.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


def gate_writer(test: unittest.TestCase) -> str:
    return agent(test, "laravel-gate-writer")


class TestbenchWorktreeIgnoredFiles(unittest.TestCase):
    """R40, AC63 (row 393): the worktree gets the ignored lock file and the Testbench skeleton's .env."""

    def test_a_testbench_worktree_copies_the_ignored_lock_file_and_the_skeleton_env(self):
        line = line_in(self, gate_writer(self), r"Testbench", r"worktree", r"composer\.lock",
                       r"vendor/orchestra/testbench-core/laravel/\.env",
                       label="a Testbench package's scratch worktree gets the checkout's ignored composer.lock before "
                             "the install and vendor/orchestra/testbench-core/laravel/.env (its APP_KEY) after it")
        self.assertRegex(line, r"(APP_KEY|MissingAppKeyException)", "the .env carries the app key the boot needs")
        self.assertRegex(line, r"(?i)\bignored\b", "both files are git-ignored, so the worktree does not have them")
        self.assertRegex(line, r"(?i)\bbefore\b", "the lock file is copied before the install, to install the same "
                                                  "versions")


class OneSuiteOnTheSharedTestDatabase(unittest.TestCase):
    """R40, AC64 (row 394): the worktree's suite and the checkout's suite never run at the same time."""

    def test_the_worktree_suite_never_runs_while_a_checkout_suite_uses_the_same_test_database(self):
        line = line_in(self, gate_writer(self), r"worktree", r"checkout", r"test database",
                       r"(same time|at once|concurrent|in parallel|overlap)",
                       label="the scratch worktree's suite and the checkout's suite share the pinned test database: "
                             "never run them at the same time")
        self.assertRegex(line, r"(?i)\bnever\b", "the overlap is forbidden, not discouraged")
        self.assertRegex(line, r"(?i)\bpinned\b", "both runs use the one pinned test database")


if __name__ == "__main__":
    unittest.main()
