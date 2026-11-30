"""Builder rules from a package's build: revert-to-prove checks each reverted file against its saved copy, because
`git status` stays empty when the base's file equals HEAD (gate commits that touch only tests/ and a fix not yet
committed); and a fix that removes a mechanism leaves locked tests green whose names and headers describe it, which
the builder lists under Open for a gate writer amendment, a vacuous one counting as a defect to fix before merge.

Requirement R41 (AC65, AC66). Gaps rows 395 and 396.
Contract: tests/S12i/CONTRACT.md, section 3.

A rule counts only when one paragraph or bullet of agents/laravel-builder.md (of its named section, where one is
named) carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_builder_revert_checks_and_stale_locked_tests.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in, section  # noqa: E402
from builder_procedures import builder_rules, builder_rules_section  # noqa: E402  (S12n amendment)


def builder(test: unittest.TestCase) -> str:
    return agent(test, "laravel-builder")


class RevertCheckedAgainstTheCopies(unittest.TestCase):
    """R41, AC65 (row 395): each reverted file differs from its saved copy, checked with cmp, never git status."""

    def test_the_revert_is_checked_file_by_file_against_the_saved_copies(self):
        body = builder_rules_section(self, "Revert-to-prove")  # S12n amendment: agent file plus reference
        self.assertTrue(body.strip(), "agents/laravel-builder.md has no `## Revert-to-prove` section")
        line = line_in(self, body, r"\bbash\b", r"\barray", r"!\s*cmp -s", r"\bcop(y|ies)\b",
                       label="before the red is read, each reverted file differs from its saved copy "
                             "(! cmp -s <copy> <path>), never a git status check")
        self.assertRegex(line, r"git status", "the line names git status as the check it replaces")
        self.assertRegex(line, r"(?i)\bempty\b", "git status stays empty although the fix is out of the tree")
        self.assertRegex(line, r"(?i)\bHEAD\b", "the base's file equals HEAD")
        self.assertRegex(line, r"tests/", "the case: gate commits that touch only tests/")
        self.assertNotRegex(body, r"(?i)`?git status`? must show", "a line still requires git status to show the "
                                                                    "tree changed")


class StaleLockedTestText(unittest.TestCase):
    """R41, AC66 (row 396): locked tests describing a removed mechanism go under Open for a gate writer amendment."""

    def test_locked_tests_naming_a_removed_mechanism_go_under_open_and_a_vacuous_one_is_a_defect(self):
        line = line_in(self, builder(self), r"\blocked\b", r"\bremov", r"\b(names?|descriptions?)\b",
                       r"\bheaders?\b", r"\bOpen\b", r"\bamendment\b",
                       label="a fix that removes a mechanism leaves locked tests whose names and headers describe "
                             "it: list them under Open for a gate writer amendment")
        self.assertRegex(line, r"(?i)gate[ -]writer", "the amendment is the gate writer's, never the builder's edit")
        self.assertRegex(line, r"(?i)\bvacuous", "a locked test that now passes vacuously is named")
        self.assertRegex(line, r"(?i)\bdefect\b", "a vacuous locked test is a defect, not a wording nit")
        self.assertRegex(line, r"(?i)before (the )?merge", "the defect is fixed before merge, never deferred")


if __name__ == "__main__":
    unittest.main()
