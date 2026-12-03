"""The builder keeps room under its startup cap and names two edit rules: a signature pin grep and a unique insert anchor.

R106 (AC211), row 553, 559 and 560 of internal-docs/skills-gaps.md. Contract: tests/S12w/CONTRACT.md.

The builder's startup (agents/laravel-builder.md plus the preloaded laravel-pitfalls SKILL.md) stands 14 bytes under the
43008 bytes its startup cap allows (tests/gate/test_builder_on_demand_procedures.py). The criterion asks for at least
2 KB more room, so the startup ends at most 40960 bytes: one procedure section moves to the on-demand reference
(resources/boost/skills/laravel-gated-build/references/builder-procedures.md), which therefore grows. The two new rules
are read in the agent file itself ("the builder file names ..."): each counts when ONE line (a paragraph, a bullet or a
table row) carries it by its operative words.

Startup bytes are counted as scripts/agent_budget.py counts them (the counter of the startup headroom gate is imported).

Run: python3 -m unittest discover -s tests/gate -p 'test_builder_startup_room_and_edit_rules.py'
"""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from builder_procedures import REFERENCE  # noqa: E402
from skill_content import REPO, agent, line_in  # noqa: E402
from test_builder_startup_headroom import budget_module, startup  # noqa: E402

STARTUP_CAP = 43008  # the builder's startup cap since the on-demand reference (48 KB less 6 KB)
REQUIRED_ROOM = 2048  # the room the criterion asks under that cap
REFERENCE_BYTES_BEFORE = 6378  # builder-procedures.md before the moved section
MIN_REFERENCE_GROWTH = 1024  # a moved section is at least this much text


class TheBuilderKeepsRoomUnderItsCap(unittest.TestCase):
    """R106, AC211 (row 553)."""

    def test_the_builder_startup_is_at_least_2_kb_under_its_cap(self):
        total, budget = startup(budget_module(), REPO / "agents/laravel-builder.md")
        self.assertEqual(budget, 48 * 1024, "the builder is counted against the 48 KB agent budget")
        self.assertLessEqual(total, STARTUP_CAP - REQUIRED_ROOM,
                             f"builder startup is {total} bytes, {STARTUP_CAP - total} under its {STARTUP_CAP} byte "
                             f"cap; at least {REQUIRED_ROOM} bytes must stay free")

    def test_a_procedure_section_moved_to_the_on_demand_reference_so_the_reference_grew(self):
        self.assertTrue(REFERENCE.is_file(), "builder-procedures.md is missing")
        size = REFERENCE.stat().st_size
        self.assertGreaterEqual(size, REFERENCE_BYTES_BEFORE + MIN_REFERENCE_GROWTH,
                                f"builder-procedures.md is {size} bytes; the moved section adds at least "
                                f"{MIN_REFERENCE_GROWTH} bytes to its {REFERENCE_BYTES_BEFORE}")

    def test_the_budget_check_passes_for_every_agent(self):
        run = subprocess.run([sys.executable, str(REPO / "scripts/agent_budget.py")], capture_output=True, text=True,
                             cwd=REPO)
        self.assertEqual(run.returncode, 0, "scripts/agent_budget.py fails\n" + run.stdout + run.stderr)


class TheBuilderGrepsForSignaturePinsAndAnchorsItsInserts(unittest.TestCase):
    """R106, AC211 (rows 559 and 560)."""

    def test_the_builder_greps_the_locked_gate_tests_for_reflection_pins_before_changing_a_public_signature(self):
        line_in(self, agent(self, "laravel-builder"), r"public signature|signature of a public", r"\bgrep\w*",
                r"\blocked\b", r"gate tests?", r"\breflection\b", r"\bpins?\b", r"\bbefore\b",
                label="before changing a public signature, grep the locked gate tests for reflection pins on it")

    def test_the_builder_anchors_every_text_insert_on_a_line_unique_to_the_target_section(self):
        line_in(self, agent(self, "laravel-builder"), r"\banchor\w*", r"\binserts?\b", r"\bunique\b", r"\bsection\b",
                label="anchor every text insert on a line unique to the target section, never the first match of a "
                      "common line")


if __name__ == "__main__":
    unittest.main()
