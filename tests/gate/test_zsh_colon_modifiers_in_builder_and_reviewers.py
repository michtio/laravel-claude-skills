"""A zsh rule from a package's S11 review: the agents' zsh notes cover word splitting but not history modifiers. In
zsh `git show $H:src/...` reads `$H` followed by the `:s` modifier, not `$H` then `:src/...`, so the command shows the
wrong object or fails; a variable followed by a colon is braced, `${H}:path`.

Requirement R56 (AC105, AC106); R43 (AC68, the builder's startup budget) still holds. Gaps row 414.
Contract: tests/S12l/CONTRACT.md, section 4.

A rule counts only when one paragraph or bullet of the agent file carries it by its operative words (the first such
line): the builder's file, and each of the reviewer's and the deep reviewer's files. The builder has 4 bytes of
startup free on the gate tip, so its line is paid for by a cut (tests/S12l/CONTRACT.md section 7);
tests/gate/test_builder_startup_headroom.py (AC68) must stay green.

Run: python3 -m unittest discover -s tests/gate -p 'test_zsh_colon_modifiers_in_builder_and_reviewers.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402

BRACED = r"\$\{[A-Za-z_][A-Za-z0-9_]*\}:"  # ${H}: written out in the rule


def assert_colon_rule(test: unittest.TestCase, stem: str) -> None:
    line = line_in(test, agent(test, stem), r"\bzsh\b", BRACED, r"\bcolon\b",
                   label=f"{stem}: under zsh a variable followed by a colon is braced (${{H}}:path), since $H:s reads "
                         f"as a modifier")
    test.assertRegex(line, r"(?i)\bmodifier", f"{stem}: the reason, an unbraced $H: reads as a zsh modifier")


class BuilderBracesVariablesBeforeAColon(unittest.TestCase):
    """R56, AC105 (row 414): the builder braces a zsh variable followed by a colon."""

    def test_the_builder_braces_a_variable_before_a_colon(self):
        assert_colon_rule(self, "laravel-builder")


class ReviewersBraceVariablesBeforeAColon(unittest.TestCase):
    """R56, AC106 (row 414): the reviewer and the deep reviewer brace a zsh variable followed by a colon."""

    def test_the_reviewer_braces_a_variable_before_a_colon(self):
        assert_colon_rule(self, "laravel-reviewer")

    def test_the_deep_reviewer_braces_a_variable_before_a_colon(self):
        assert_colon_rule(self, "laravel-reviewer-deep")


if __name__ == "__main__":
    unittest.main()
