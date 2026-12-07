"""The builder's startup frees room for the next rules: rarely needed sections load on demand.

The builder's startup (agents/laravel-builder.md plus the preloaded laravel-pitfalls SKILL.md) stood at 46072 of the
46080 bytes AC68 allows, and the three slices before S12n each had to cut builder text to fit a line. S12n moves the
sections a builder needs only in some slices into a reference it reads on demand: the lock-check loop over many gate
commits (and its macOS bash 3.2 form), the revert-to-prove and mutation script rules, the consolidation details, and
the setup-change bullets. The reference lives in laravel-gated-build (a Boost skill, never preloaded, so it costs no
startup), at references/builder-procedures.md; the builder's agent file names it once, with the triggers.

Requirement R65 (AC125, AC126, AC127). R43 (AC68, AC69, AC70) still holds.
Contract: tests/S12n/CONTRACT.md, section 2.

Startup bytes are counted as scripts/agent_budget.py counts them (the AC68 gate's own counter is imported, never
copied).

Run: python3 -m unittest discover -s tests/gate -p 'test_builder_on_demand_procedures.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from builder_procedures import REFERENCE  # noqa: E402
from skill_content import REPO, agent, read, section  # noqa: E402
from test_builder_startup_headroom import budget_module, startup  # noqa: E402

STARTUP_LIMIT = 43008  # 48 KB less 6 KB: 3 KB more headroom than AC68, freed by S12n


class BuilderStartupUnderTheNewLimit(unittest.TestCase):
    """R65, AC125: the builder's startup is at most 43008 bytes."""

    def test_the_builder_startup_is_at_most_43008_bytes(self):
        total, budget = startup(budget_module(), REPO / "agents/laravel-builder.md")
        self.assertEqual(budget, 48 * 1024, "the builder is counted against the 48 KB agent budget")
        self.assertLessEqual(total, STARTUP_LIMIT,
                             f"builder startup is {total} bytes; at most {STARTUP_LIMIT} (6 KB under the budget)")


class BuilderPointsAtTheReference(unittest.TestCase):
    """R65, AC126: one builder line names the reference, where to find it, and every trigger."""

    def test_one_builder_line_names_the_reference_and_its_triggers(self):
        lines = [l for l in agent(self, "laravel-builder").splitlines() if "builder-procedures.md" in l]
        self.assertTrue(lines, "agents/laravel-builder.md never names builder-procedures.md")
        line = lines[0]
        self.assertIn("laravel-gated-build", line, "the line names the skill that holds the reference")
        self.assertRegex(line, r"\.claude/skills/", "where Boost installs it")
        self.assertRegex(line, r"(?i)\bbefore\b", "read before the work it covers")
        self.assertRegex(line, r"(?i)\bloop\b", "trigger: a lock-check loop")
        self.assertRegex(line, r"(?i)\brevert", "trigger: a revert-to-prove script")
        self.assertRegex(line, r"(?i)\bmutation", "trigger: a mutation")
        self.assertRegex(line, r"(?i)\bconsolidation\b", "trigger: a consolidation brief")
        self.assertRegex(line, r"(?i)\bsetup\b", "trigger: a setup change or a setup-owned file")
        self.assertRegex(line, r"(?i)\bmissing\b[^.;]{0,60}\bstop", "a missing reference stops the run")


class ReferenceHoldsTheMovedSections(unittest.TestCase):
    """R65, AC127: the reference holds the moved sections, and the agent file keeps no copy of them."""

    def test_the_reference_holds_each_moved_section(self):
        text = read(REFERENCE)
        self.assertTrue(text, "resources/boost/skills/laravel-gated-build/references/builder-procedures.md is missing")
        opening = text.split("\n## ", 1)[0]
        self.assertIn("laravel-builder", opening, "the opening says who reads the page")
        for heading in ("Lock-check loop", "Revert-to-prove", "Consolidation mode", "Setup"):
            self.assertTrue(section(text, heading).strip(), f"the reference has no `## {heading}...` section")

    def test_the_agent_file_keeps_no_copy_of_a_moved_rule(self):
        text = agent(self, "laravel-builder")
        moved = {
            "the macOS bash 3.2 lock loop": r"bash 3\.2",
            "the mutation script": r"perl -pi",
            "the revert script check": r"!\s*cmp -s",
            "the view:clear proof rule": r"view:clear",
            "the consolidation assertion count": r"assertion count",
            "taking a setup-owned file over": r"claude-skills:setup --yes",
        }
        kept = [name for name, pattern in moved.items() if re.search(pattern, text, re.I)]
        self.assertEqual(kept, [], "rules still in agents/laravel-builder.md (moved, never copied): " + ", ".join(kept))


if __name__ == "__main__":
    unittest.main()
