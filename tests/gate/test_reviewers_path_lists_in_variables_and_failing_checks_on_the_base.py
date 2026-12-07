"""Both reviewers forbid a path list in a shell variable for any command (the test runner included) and judge a failing
check against the base commit before blaming the branch.

R132 (AC243), rows 506 and 581 of internal-docs/skills-gaps.md. Contract: tests/S12z/CONTRACT.md.

Each rule counts when ONE line (a paragraph, a bullet or a table row) of the reviewer's agent file carries it by its
operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_reviewers_path_lists_in_variables_and_failing_checks_on_the_base.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402

PATH_LIST = (r"path lists?", r"shell variables?|\bvariables?\b", r"\bnever\b", r"test runner", r"\bcommands?\b")
PATH_LIST_LABEL = "never pass a path list through a shell variable to any command, the test runner included"
BASE = (r"\bbase commit\b", r"failing (check|test)s?|\bred (check|test)s?\b|check (that )?fails", r"\bblam\w+", r"\bbefore\b")
BASE_LABEL = "judge a failing check against the base commit before blaming the branch"


class TheReviewersShellAndBaseRules(unittest.TestCase):
    """R132, AC243 (rows 506, 581)."""

    def test_the_reviewer_never_passes_a_path_list_through_a_shell_variable(self):
        line_in(self, agent(self, "laravel-reviewer"), *PATH_LIST, label=PATH_LIST_LABEL)

    def test_the_deep_reviewer_never_passes_a_path_list_through_a_shell_variable(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), *PATH_LIST, label=PATH_LIST_LABEL)

    def test_the_reviewer_judges_a_failing_check_against_the_base_commit_before_blaming_the_branch(self):
        line_in(self, agent(self, "laravel-reviewer"), *BASE, label=BASE_LABEL)

    def test_the_deep_reviewer_judges_a_failing_check_against_the_base_commit_before_blaming_the_branch(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), *BASE, label=BASE_LABEL)


if __name__ == "__main__":
    unittest.main()
