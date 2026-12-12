"""Before the first layer the builder compares the project's copies of the pack's skills with the installed pack's.

R135 (AC247), row 594 of internal-docs/skills-gaps.md. Contract: tests/S12aa/CONTRACT.md. It turns the stale-copy rule of
AC231 (a cited section missing from the installed page) into a check the builder runs up front, since a build ran on a
stale `.claude/skills/` copy although that rule stood.

Reading (each rule counts when ONE line carries it by its operative words; the wording around them is the builder's; all
matching is case-insensitive):
- The check is in the agent file itself (`agents/laravel-builder.md`, loaded at startup), never only in
  `builder-procedures.md`: a rule on a page the builder reads on demand is the rule that did not fire. One line holds
  `before` and `first layer`, `.claude/skills/`, a compare word (`compare`, `diff` or `differs`), `installed`,
  `boost:update`, and `stop`. Sample: "Before the first layer, compare the project's copies of the pack's skills under
  `.claude/skills/` with the installed pack's; on any difference stop and name `boost:update`."
- Headless: one line of the builder's rules (the agent file plus the page) holds `headless`, `stale`, `paths`,
  `hand-back`, `installed` and `work from`: report the stale paths and work from the installed pack's copy, saying so in
  the hand-back.

Run: python3 -m unittest discover -s tests/gate -p 'test_builder_compares_skills_copies_before_the_first_layer.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from builder_procedures import builder_rules  # noqa: E402
from skill_content import agent, line_in  # noqa: E402


def builder_file(test: unittest.TestCase) -> str:
    return agent(test, "laravel-builder")


class TheBuilderComparesTheSkillsCopiesBeforeTheFirstLayer(unittest.TestCase):
    """R135, AC247 (row 594)."""

    def test_before_the_first_layer_the_builder_compares_the_claude_skills_copies_with_the_installed_pack_and_stops_naming_boost_update(self):
        line_in(self, builder_file(self), r"\bbefore\b", r"\bfirst layer\b", r"\.claude/skills/?", r"\bcompar\w+|\bdiff\w*",
                r"\binstalled\b", r"boost:update", r"\bstop\b",
                label="before the first layer, compare the project's `.claude/skills/` copies of the pack's skills with the "
                      "installed pack's; on a difference stop and name `boost:update`")

    def test_headless_the_builder_reports_the_stale_paths_and_works_from_the_installed_copy_saying_so_in_the_hand_back(self):
        line_in(self, builder_rules(self), r"\bheadless\b", r"\bstale\b", r"\bpaths?\b", r"hand-?back", r"\binstalled\b",
                r"\bwork\w* from\b",
                label="headless, report the stale paths, work from the installed pack's copy and say so in the hand-back")


if __name__ == "__main__":
    unittest.main()
