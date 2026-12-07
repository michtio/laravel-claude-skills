"""AC13 (R14): the README states each update route and what it lacks.

Contract: tests/gate/CONTRACT.md, section LL2, part 6. The section is the README's `## Upgrading` or
`## Updating` heading to the next `##` heading; phrase pins on the facts, not on one wording.

Run: python3 -m unittest discover -s tests/gate -p 'test_ll2_readme_updates.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll2_support import OPT_OUTS, REPO, UPDATE_COMMAND  # noqa: E402


def update_section() -> str:
    text = (REPO / "README.md").read_text(encoding="utf-8")
    match = re.search(r"^## (?:Upgrading|Updating|Updates)[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert match, "the README has no update section"
    return match.group(1)


def paragraph_with(section: str, needle: str) -> str:
    found = [p for p in re.split(r"\n\s*\n", section) if needle in p]
    assert found, f"no paragraph of the update section holds {needle}"
    return "\n".join(found)


class ReadmeUpdateRoutes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.section = update_section()

    def test_the_plugin_route_names_the_update_command_auto_update_and_the_notice(self):
        found = paragraph_with(self.section, UPDATE_COMMAND)
        self.assertRegex(found, r"(?i)auto-update")
        self.assertRegex(found, r"(?i)notice")
        self.assertRegex(found, r"(?i)session start|start of a session|starts a session|each session")

    def test_the_plugin_route_states_its_limits(self):
        found = paragraph_with(self.section, UPDATE_COMMAND)
        self.assertTrue(any(name in found for name in OPT_OUTS), "the opt-out variables are not named")
        self.assertRegex(found, r"(?i)at most once a day|once a day")
        self.assertRegex(found, r"(?i)auto-update[^\n]{0,120}(off|not on|opt|ask|your choice|yes)"
                                r"|(off|not on|opt|ask)[^\n]{0,120}auto-update")

    def test_the_composer_route_names_the_update_then_boost_update_and_that_it_has_no_notice_of_its_own(self):
        found = paragraph_with(self.section, "composer update michtio/laravel-claude-skills")
        self.assertIn("boost:update", self.section)
        self.assertRegex(found, r"(?i)no (update )?notice|without a notice|does not (show|give|send) a notice")

    def test_the_composer_half_of_the_plugin_notice_is_described(self):
        self.assertRegex(self.section, r"(?is)installed\.json|vendor/composer")


if __name__ == "__main__":
    unittest.main()
