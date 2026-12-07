"""A mutation script checks code lines with `grep -F` and each restore with `cmp`; a setup rerun needs a manifest.

After a mutation run, a `grep -c` of the mutated code line (with `$` and `(` in it) printed 0 for files that were
restored, which read as a leftover mutation; only `grep -F` showed the restore had worked. A plan said "rerun setup"
in a repository that had never run the setup (no profile, no manifest), so the run was a first setup that wrote
CLAUDE.md, hooks, a DDEV config and composer and PHPUnit edits, and had to be reverted.

Requirements R76 (AC157) and R77 (AC158). Gaps rows 451 and 452. Contract: tests/S12p/CONTRACT.md, section 4.

AC157 reads the builder's on-demand page, never agents/laravel-builder.md, whose startup stays within AC125's budget:
the agent file must not carry the line. AC158 counts when the first matching line over laravel-gated-build's
SKILL.md and its references (not as-builder.md or builder-procedures.md, which are the builder's) carries it, in a
reference SKILL.md names.

Run: python3 -m unittest discover -s tests/gate -p 'test_builder_grep_f_and_setup_rerun_manifest.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import SKILLS, agent, line_in, read  # noqa: E402

GATED = SKILLS / "laravel-gated-build"
SKILL = GATED / "SKILL.md"
PROCEDURES = GATED / "references/builder-procedures.md"
BUILDER_PAGES = ("as-builder.md", "builder-procedures.md")


def rerun_orchestrator_line(test: unittest.TestCase, *patterns: str, label: str) -> str:
    """The first line over SKILL.md and its orchestrator references matching every pattern."""
    skill = read(SKILL)
    paths = [SKILL] + [p for p in sorted((GATED / "references").glob("*.md")) if p.name not in BUILDER_PAGES]
    for path in paths:
        for line in read(path).splitlines():
            if all(re.search(p, line, re.I) for p in patterns):
                if path != SKILL:
                    rel = f"references/{path.name}"
                    test.assertIn(rel, skill, f"the rule lives in {rel}, but SKILL.md never names {rel}")
                return line
    test.fail(f"no line of laravel-gated-build (SKILL.md or an orchestrator reference it names) states: {label}")


class MutationChecksUseFixedStrings(unittest.TestCase):
    """R76, AC157 (row 451): code-line checks use grep -F and every restore is checked with cmp and reported."""

    def test_the_builder_procedures_check_code_lines_with_grep_f_and_restores_with_cmp(self):
        line = line_in(self, read(PROCEDURES), r"grep -F",
                       label="builder-procedures.md: a mutation script checks each restore with cmp against the saved "
                             "copy and reports it, and checks a code line with grep -F, never a regex count")
        self.assertRegex(line, r"\bcmp\b", "each restore is checked with cmp against the saved copy")
        self.assertRegex(line, r"(?i)\brestor", "the restore")
        self.assertRegex(line, r"(?i)\breports?\b|\breported\b", "and the check is reported")
        self.assertRegex(line, r"(?i)\bnever\b", "the refusal")
        self.assertRegex(line, r"(?i)\bregex\b", "never a regex")
        self.assertRegex(line, r"(?i)\bcount\b|grep -c", "count of a code line")

    def test_the_builder_agent_file_does_not_carry_the_line(self):
        self.assertNotIn("grep -F", agent(self, "laravel-builder"),
                         "the grep -F rule lives in builder-procedures.md, never in the builder's startup (AC125)")


class SetupRerunsNeedAManifest(unittest.TestCase):
    """R77, AC158 (row 452): a setup run is a rerun only when the repository has the manifest."""

    def test_a_setup_rerun_is_checked_against_the_manifest_first(self):
        line = rerun_orchestrator_line(self, r"\brerun", r"\bmanifest\b",
                                       label="a setup run is a rerun only when the repository has the manifest "
                                             "(.ai/claude-skills-setup.json); without one it is a first setup, which "
                                             "needs its own decision")
        self.assertIn(".ai/claude-skills-setup.json", line, "the manifest's path")
        self.assertRegex(line, r"(?i)\bfirst setup\b", "without a manifest it is a first setup")
        self.assertRegex(line, r"(?i)\b(own )?(decision|ruling)\b", "which needs its own decision")
        self.assertRegex(line, r"(?i)\bwithout\b", "the condition: without a manifest")


if __name__ == "__main__":
    unittest.main()
