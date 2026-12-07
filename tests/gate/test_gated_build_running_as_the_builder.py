"""The gated-build skill read by an agent running as the builder, from a package's S3 build: the skill assumes the main
session runs it (outside builders, the gate writer and the checker as agents). An agent told to start no agents and
handed an already locked gate that reads it finds that builder selection, the gate writer, the brief and the checker
do not apply, and nothing says which parts still bind. A section for that case says so: those steps are skipped, and
the lock checks on every gate commit, the agent's own gate rerun and the report lines still apply.

Requirement R58 (AC108). Gaps row 418.
Contract: tests/S12l/CONTRACT.md, section 6.

The rule counts when one level-2 section whose heading names running as the builder carries it (the first such
section, SKILL.md first, then the skill's references/*.md in name order). SKILL.md's body has 22 bytes free under the
12 KB cap that scripts/validate-skills.sh enforces, so the section may live in a reference; SKILL.md then names that
reference's path on a line that names running as the builder, so an agent reading the skill finds it.

Run: python3 -m unittest discover -s tests/gate -p 'test_gated_build_running_as_the_builder.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import SKILLS, read  # noqa: E402

GATED = SKILLS / "laravel-gated-build"
SKILL = GATED / "SKILL.md"
HEADING = re.compile(r"^## [^\n]*\b(running as|run as|read by|inside) (the |a )?builder\b[^\n]*$", re.I | re.M)


def builder_section(test: unittest.TestCase) -> str:
    """The body of the first level-2 section about running as the builder, in SKILL.md or one of its references."""
    skill = read(SKILL)
    test.assertTrue(skill, "resources/boost/skills/laravel-gated-build/SKILL.md is missing")
    for path in [SKILL] + sorted((GATED / "references").glob("*.md")):
        text = read(path)
        m = HEADING.search(text)
        if m is None:
            continue
        if path != SKILL:
            rel = f"references/{path.name}"
            test.assertTrue(any(rel in line and re.search(r"(?i)\b(running|run) as (the |a )?builder\b", line)
                                for line in skill.splitlines()),
                            f"the section lives in {rel}, but no SKILL.md line names {rel} and running as the builder")
        rest = text[m.end():]
        end = re.search(r"^## ", rest, re.M)
        return rest[:end.start()] if end else rest
    test.fail("laravel-gated-build has no level-2 section about running as the builder (a heading naming "
              "'running as the builder', in SKILL.md or a reference SKILL.md names)")


class RunningAsTheBuilder(unittest.TestCase):
    """R58, AC108 (row 418): what binds when the skill is read by an agent running as the builder."""

    def test_the_section_names_what_is_skipped_and_what_still_binds(self):
        body = builder_section(self)
        self.assertRegex(body, r"(?i)\b(skip|do(es)? not apply|not apply|never start|start no)",
                         "the section says which steps are skipped")
        self.assertRegex(body, r"(?i)\b(builder selection|builders_check|outside builders?|section 4|step 1\.2)",
                         "builder selection is skipped")
        self.assertRegex(body, r"(?i)\bgate writer\b", "the gate writer is skipped (the gate is already locked)")
        self.assertRegex(body, r"(?i)\bchecker\b", "the checker is skipped (no agents)")
        self.assertRegex(body, r"(?i)\block checks?\b", "the lock checks still apply")
        self.assertRegex(body, r"(?i)\bevery gate commit\b|\beach gate commit\b",
                         "the lock checks run on every gate commit")
        self.assertRegex(body, r"(?i)\b(rerun|re-run|run the gate|own gate)", "the agent's own gate rerun still applies")
        self.assertRegex(body, r"(?i)\b(report|hand-back)\b", "the report lines still apply")


if __name__ == "__main__":
    unittest.main()
