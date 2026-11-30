"""Builder rules from a package's build and review rounds, both on the revert-to-prove mutation script: a pattern that
matches twice mutates the wrong copy while "the file changed" still passes, so the script counts the pattern's
matches first and stops unless there is exactly one; and a test-file list passed through a zsh variable arrives as
one argument, Pest runs nothing and prints no result line, so the script takes the test files as an array (or
literal arguments) and fails when Pest prints no `Tests:` line.

Requirement R52 (AC98, AC99); R43 (AC68, the builder's startup budget) still holds. Gaps rows 408 and 411.
Contract: tests/S12k/CONTRACT.md, section 7.

A rule counts only when one paragraph or bullet of the Revert-to-prove section of agents/laravel-builder.md carries it
by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_builder_mutation_script_matches_and_test_lists.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in, section  # noqa: E402
from builder_procedures import builder_rules, builder_rules_section  # noqa: E402  (S12n amendment)


def revert_to_prove(test: unittest.TestCase) -> str:
    body = builder_rules_section(test, "Revert-to-prove")  # S12n amendment: agent file plus reference
    test.assertTrue(body.strip(), "laravel-builder.md has no Revert-to-prove section")
    return body


class MutationPatternMatchesOnce(unittest.TestCase):
    """R52, AC98 (row 411): the mutation script counts the pattern's matches and stops unless exactly one."""

    def test_the_mutation_script_counts_the_patterns_matches_before_substituting(self):
        line = line_in(self, revert_to_prove(self), r"mutat", r"\bcount", r"(exactly (once|one)|one match)",
                       label="the mutation script counts the pattern's matches before substituting and stops unless "
                             "it matches exactly once")
        self.assertRegex(line, r"(?i)\bbefore\b|\bfirst\b", "the count runs before the substitution")
        self.assertRegex(line, r"(?i)\b(exit|stop|fail)", "any other count stops the script")


class MutationTestListsAndResultLine(unittest.TestCase):
    """R52, AC99 (row 408): test files go in as an array, and no Tests: line fails the script."""

    def test_the_mutation_script_takes_the_test_files_as_an_array_and_fails_without_a_result_line(self):
        line = line_in(self, revert_to_prove(self), r"mutat", r"\barray\b", r"Tests:",
                       label="the mutation script takes the test files as an array (or literal arguments), never a "
                             "variable, and fails when Pest prints no Tests: line")
        self.assertRegex(line, r"(?i)\btest files?\b", "the array holds the test files")
        self.assertRegex(line, r"(?i)\b(no|without)\b.{0,40}Tests:", "a run that prints no Tests: line")
        self.assertRegex(line, r"(?i)\b(exit|exits|fail|fails)\b", "fails the script")


if __name__ == "__main__":
    unittest.main()
