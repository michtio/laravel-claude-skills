"""The core guideline's project-files rule places the CHANGELOG entry under the changelog's unreleased section in the
project's own register, without hardcoding the heading.

R116 (AC221), row 563 of internal-docs/skills-gaps.md. Contract: tests/S12x/CONTRACT.md.

Read in resources/boost/guidelines/core.blade.php, the `## Project files` section: the rule counts when ONE line carries
it by its operative words (the wording around them is the builder's); and the hardcoded heading `## [Unreleased]`
appears nowhere in the file.

Run: python3 -m unittest discover -s tests/gate -p 'test_core_changelog_unreleased_in_the_projects_own_register.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import CORE, line_in, read, section  # noqa: E402


class TheChangelogEntryFollowsTheProjectsOwnRegister(unittest.TestCase):
    """R116, AC221 (row 563)."""

    def test_the_project_files_rule_names_the_unreleased_section_in_the_projects_own_register(self):
        body = section(read(CORE), "Project files")
        self.assertTrue(body.strip(), "core.blade.php has no `## Project files` section")
        line_in(self, body, r"\bchangelog\b", r"\bunreleased\b", r"\bsection\b", r"\bregister\b", r"\b(own|already|existing)\b",
                label="the CHANGELOG entry goes under the changelog's unreleased section, in the project's own register")

    def test_the_core_guideline_no_longer_hardcodes_the_unreleased_heading(self):
        text = read(CORE)
        self.assertTrue(text.strip(), "resources/boost/guidelines/core.blade.php is missing")
        self.assertFalse("## [Unreleased]" in text, "core.blade.php still hardcodes the `## [Unreleased]` heading")


if __name__ == "__main__":
    unittest.main()
