"""A mutation run proves a red only with a `Tests:` line that shows failures; the builder names the redirected gate command.

R107 (AC212), rows 555 and 557 of internal-docs/skills-gaps.md. Contract: tests/S12w/CONTRACT.md.

The builder and both reviewers (laravel-reviewer, laravel-reviewer-deep) require, for each mutation run, the `Tests:`
result line with a failed count above 0: a filter that matches no test ends with no result line and is never a red.
The builder also names the one gate command run inside DDEV as `ddev exec "composer test > <file> 2>&1"`, then reading
the file, because `ddev composer test` can hide the runner's output. The criterion reads "the builder and reviewer
files", so the agent files themselves are read, not the references of laravel-gated-build.

Each rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_mutation_runs_show_failed_tests_and_composer_test_form.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402

MUTATION_RED = (r"\bmutat\w+|revert[- ]to[- ]prove", r"`?Tests:`?", r"\bfail\w*",
                r"(above|more than|greater than|over|>)\s*0\b|at least (one|1)\b|non-?zero",
                r"\bfilters?\b", r"(match\w*|finds?)\s+(no|nothing|zero)\b")
MUTATION_RED_LABEL = ("a mutation run shows its `Tests:` line with a failed count above 0; a filter that matches "
                      "nothing is not a red")


class AMutationRunShowsFailedTests(unittest.TestCase):
    """R107, AC212 (row 557)."""

    def test_the_builder_requires_the_tests_line_with_failures_for_a_mutation_run(self):
        line_in(self, agent(self, "laravel-builder"), *MUTATION_RED, label=MUTATION_RED_LABEL)

    def test_the_reviewer_requires_the_tests_line_with_failures_for_a_mutation_run(self):
        line_in(self, agent(self, "laravel-reviewer"), *MUTATION_RED, label=MUTATION_RED_LABEL)

    def test_the_deep_reviewer_requires_the_tests_line_with_failures_for_a_mutation_run(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), *MUTATION_RED, label=MUTATION_RED_LABEL)


class TheOneGateCommandInsideDdevIsRedirectedToAFile(unittest.TestCase):
    """R107, AC212 (row 555)."""

    def test_the_builder_names_the_redirected_composer_test_form_and_reading_the_file(self):
        line_in(self, agent(self, "laravel-builder"), r"\bddev exec\b", r"composer test\s*>\s*\S+\s+2>&1",
                r"\bhid(e|es|den|ing)\b", r"\bread\w*\b", r"\bfile\b",
                label="inside DDEV the one gate command is `ddev exec \"composer test > <file> 2>&1\"`, then read the "
                      "file, since `ddev composer test` can hide the runner's output")


if __name__ == "__main__":
    unittest.main()
