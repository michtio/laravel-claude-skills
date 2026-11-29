"""Builder and deep reviewer rules from a package's build and deep review: `git rm` and `git mv` stage at once, against
the builder's nothing-staged-until-commit rule; a brief against a draft plan block is refused, a review follow-up cites its approved block; and
the deep reviewer's `arch(` grep matches `array_search(` unless it is anchored on a word boundary.

Requirement R38 (AC57 to AC59). Gaps rows 388, 389 and 390.
Contract: tests/S12h/CONTRACT.md, section 3.

A rule counts only when one paragraph or bullet of the agent's own file (of its named section, where one is named)
carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_builder_staging_draft_plans_and_arch_grep.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in, section  # noqa: E402


def builder(test: unittest.TestCase) -> str:
    return agent(test, "laravel-builder")


class DeletesAndMovesUnderTheStagingRule(unittest.TestCase):
    """R38, AC57 (row 388): deletes and renames are plain file operations, staged at commit time."""

    def test_deletes_and_renames_use_plain_rm_and_mv_and_stage_at_commit_time(self):
        line = line_in(self, builder(self), r"`?git rm`?", r"`?git mv`?", r"\bstag", r"\b(plain|bare|ordinary) `?rm\b",
                       r"git add (-A|--all) -- ",
                       label="git rm and git mv stage at once: delete or move with plain rm and mv during the build, "
                             "stage at commit time with git add -A -- <paths>")
        self.assertRegex(line, r"git diff --cached --name-status", "the staged deletions and moves are checked by status")
        self.assertRegex(line, r"(?i)\bmv\b", "a rename is a plain mv as well")


class BriefStandingInForADraftPlan(unittest.TestCase):
    """R38, AC58 (row 389): a brief against a draft plan block is refused; a review follow-up cites its approved block."""

    def test_the_spec_gate_refuses_a_brief_against_a_draft_plan_block_and_follow_ups_cite_the_approved_block(self):
        body = section(builder(self), "Spec gate")
        self.assertTrue(body, "agents/laravel-builder.md has no `## Spec gate` section")
        line = line_in(self, body, r"\bdraft\b", r"plan block", r"\bbrief\b", r"\brefuse",
                       label="a brief pointing at a draft plan block is refused, and the builder says so instead of "
                             "building; a review follow-up is briefed against the approved slice's block and cites it")
        self.assertRegex(line, r"(?i)follow-up", "a review follow-up of an approved slice is named")
        self.assertRegex(line, r"(?i)approved slice", "the follow-up is briefed against the approved slice's block")
        self.assertRegex(line, r"(?i)\bcit(e|es|ing)\b", "the brief cites the approved block it builds against")
        self.assertRegex(line, r"(?i)instead of building", "the builder reports the refusal instead of building")
        self.assertNotRegex(body, r"(?i)\bstands? in\b", "no Spec gate line lets a brief stand in for a plan block")


class ArchGrepOnAWordBoundary(unittest.TestCase):
    """R38, AC59 (row 390): the deep reviewer finds architecture tests with a word-boundary pattern."""

    def test_the_architecture_test_check_greps_arch_on_a_word_boundary(self):
        text = agent(self, "laravel-reviewer-deep")
        line = line_in(self, text, r"architecture tests?", r"\bgrep\b",
                       r"(\(\^\|\[\^_\[:alnum:\]\]\)arch\\\(|\\barch\\\()",
                       label="the architecture tests are found with a word-boundary grep for arch(, never a plain "
                             "substring")
        self.assertRegex(line, r"array_search\(", "the false positive the boundary avoids: array_search(")
        self.assertNotRegex(text, r"`arch\(`", "a bare `arch(` substring check is still in the file")


if __name__ == "__main__":
    unittest.main()
