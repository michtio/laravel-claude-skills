"""The gated-build skill's orchestrator scope, from a package's S4 build and review and the pack's S12l build.

A builder briefed to load `laravel-gated-build` found a skill written for the main session (builder selection,
`run_builder.py`, resets, checker agents) and had to work out which parts applied: the skill says up front that it is
for the main session only and points a builder at `references/as-builder.md`, and the brief format says a builder's
pointers name that page, never the skill. The orchestrator detached the checkout to run a script on a builder's
branch and switched back to `develop` instead of that branch, so the resumed builder found its slice files gone: the
orchestrator never changes the checkout of a repository whose builder may be resumed, reads another ref with
`git show` or a temporary worktree outside the repository, and restores exactly the branch that was checked out. A
consumer package that requires a sibling through a Composer path repository tests the sibling's working tree, so the
orchestrator schedules the consumer's runs and the sibling's build apart.

Requirement R64 (AC121 to AC124). Gaps rows 429, 430 and 431.
Contract: tests/S12m/CONTRACT.md, section 6.

AC121 reads SKILL.md's opening (from the level-1 heading to the first level-2 heading). AC123 and AC124 read the first
line, over SKILL.md and then the skill's references/*.md in name order (`as-builder.md` left out: it is the builder's
page), that carries the leading patterns; a line in a reference counts only when a SKILL.md line names that
reference's path. SKILL.md's body has 13 bytes free under the 12 KB cap that scripts/validate-skills.sh enforces, so
the change must say where its bytes come from (tests/S12m/CONTRACT.md section 7).

Run: python3 -m unittest discover -s tests/gate -p 'test_gated_build_orchestrator_scope_checkouts_and_siblings.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, SKILLS, read  # noqa: E402

GATED = SKILLS / "laravel-gated-build"
SKILL = GATED / "SKILL.md"
BRIEF_FORMAT = REPO / "docs/brief-format.md"


def opening(test: unittest.TestCase) -> str:
    """SKILL.md from its level-1 heading to its first level-2 heading."""
    text = read(SKILL)
    test.assertTrue(text, "resources/boost/skills/laravel-gated-build/SKILL.md is missing")
    m = re.search(r"^# [^\n]*\n(.*?)(?=^## )", text, re.S | re.M)
    test.assertIsNotNone(m, "SKILL.md has no level-1 heading followed by a level-2 section")
    return m.group(1)


def orchestrator_line(test: unittest.TestCase, *patterns: str, label: str) -> str:
    """The first line over SKILL.md and its references (not as-builder.md) matching every pattern."""
    skill = read(SKILL)
    paths = [SKILL] + [p for p in sorted((GATED / "references").glob("*.md")) if p.name != "as-builder.md"]
    for path in paths:
        for line in read(path).splitlines():
            if all(re.search(p, line, re.I) for p in patterns):
                if path != SKILL:
                    rel = f"references/{path.name}"
                    test.assertIn(rel, skill, f"the rule lives in {rel}, but SKILL.md never names {rel}")
                return line
    test.fail(f"no line of laravel-gated-build (SKILL.md or a reference it names) states: {label}")


class OrchestratorOnly(unittest.TestCase):
    """R64, AC121 (row 429): the skill opens by saying it is for the main session only and names the builder's page."""

    def test_the_opening_says_main_session_only_and_points_a_builder_at_as_builder(self):
        text = opening(self)
        self.assertRegex(text, r"references/as-builder\.md",
                         "the opening points a builder at references/as-builder.md")
        self.assertRegex(text, r"(?i)\b(main session|orchestrator)\b", "the skill is the main session's")
        self.assertRegex(text, r"(?i)\bonly\b", "and only the main session's")
        self.assertRegex(text, r"(?i)\bbuilder\b", "a builder reads the other page")


class BriefPointersNameTheBuilderPage(unittest.TestCase):
    """R64, AC122 (row 429): a brief's pointers name the builder's page, never the orchestrator's skill."""

    def test_the_brief_format_pointers_never_name_the_gated_build_skill(self):
        text = read(BRIEF_FORMAT)
        self.assertTrue(text, "docs/brief-format.md is missing")
        line = next((l for l in text.splitlines() if "## Pointers" in l), None)
        self.assertIsNotNone(line, "docs/brief-format.md has no line describing `## Pointers`")
        self.assertRegex(line, r"laravel-gated-build", "the Pointers line names the gated-build skill")
        self.assertRegex(line, r"as-builder\.md", "and points at references/as-builder.md instead")
        self.assertRegex(line, r"(?i)\b(never|not)\b", "never the skill itself")


class OrchestratorKeepsTheCheckout(unittest.TestCase):
    """R64, AC123 (row 431): the orchestrator never changes the checkout of a repository whose builder may resume."""

    def test_the_orchestrator_never_changes_a_resumable_builders_checkout(self):
        line = orchestrator_line(self, r"\bcheckout\b", r"\bresum",
                                 label="never change the checkout of a repository whose builder may be resumed; read "
                                       "another ref with git show or a temporary worktree outside it")
        self.assertRegex(line, r"(?i)\bnever\b", "the refusal phrase: never change the checkout")
        self.assertRegex(line, r"git show", "read another ref with git show")
        self.assertRegex(line, r"(?i)\bworktree\b", "or a temporary worktree")
        self.assertRegex(line, r"(?i)\boutside\b", "outside the repository")
        self.assertRegex(line, r"(?i)\b(exactly|the same) branch\b|\bbranch\b.{0,40}\bchecked out\b",
                         "restore exactly the branch that was checked out")


class OrchestratorSchedulesSiblingsApart(unittest.TestCase):
    """R64, AC124 (row 430): consumer runs and the sibling's build are scheduled apart."""

    def test_the_orchestrator_schedules_a_consumer_and_its_sibling_build_apart(self):
        line = orchestrator_line(self, r"\bsibling", r"\bconsumer",
                                 label="a consumer that requires a sibling through a path repository is never run or "
                                       "built while the sibling is being built: schedule them apart")
        self.assertRegex(line, r"(?i)\bpath repositor", "through a Composer path repository")
        self.assertRegex(line, r"(?i)\bapart\b|\bone after the other\b|\bnever\b.{0,60}\bsame time\b",
                         "scheduled apart")
        self.assertRegex(line, r"(?i)\bbuil", "the sibling's build")


if __name__ == "__main__":
    unittest.main()
