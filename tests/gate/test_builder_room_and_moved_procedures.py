"""The builder moves one more procedure section to the on-demand reference and keeps room under its startup cap.

R118 (AC223), row 573 of internal-docs/skills-gaps.md. Contract: tests/S12y/CONTRACT.md.

The builder's startup (agents/laravel-builder.md plus the preloaded laravel-pitfalls SKILL.md) is counted as
scripts/agent_budget.py counts it (the counter of the startup headroom gate is imported). "Its cap" is the builder's
startup cap of 43008 bytes, as in the earlier room gate (tests/gate/test_builder_startup_room_and_edit_rules.py): at
least 2 KB under it is at most 40960 bytes, and the builder stands 139 bytes under that today, so the room has to hold
once the slice's new builder lines are in.

"No rule was dropped" is checked against builder_rules_snapshot.txt, a frozen copy of the builder file before the
slice: every rule line of it (a line of 40 characters or more) is still carried, by the agent file or by
builder-procedures.md, with at least 80 percent of its words in one line. A line that moved verbatim, or moved with a
few words changed, passes; a line that was deleted does not. A later slice that drops a builder rule on purpose amends
the snapshot with the same ruling that amends the other locked builder gates.

Run: python3 -m unittest discover -s tests/gate -p 'test_builder_room_and_moved_procedures.py'
"""
from __future__ import annotations

import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from builder_procedures import REFERENCE  # noqa: E402
from skill_content import REPO, read  # noqa: E402
from test_builder_startup_headroom import budget_module, startup  # noqa: E402

STARTUP_CAP = 43008  # the builder's startup cap (48 KB less 6 KB)
REQUIRED_ROOM = 2048  # the room the criterion asks under that cap
REFERENCE_BYTES_BEFORE = 11149  # builder-procedures.md before the moved section
MIN_MOVED_BYTES = 1024  # a moved section is at least this much text
MIN_RULE_LINE = 40  # a snapshot line shorter than this is a heading, a fence or a label, not a rule
MIN_WORD_RECALL = 0.8
SNAPSHOT = Path(__file__).resolve().parent / "builder_rules_snapshot.txt"
BUILDER = REPO / "agents/laravel-builder.md"


def words(line: str) -> list:
    return re.findall(r"\w+", line.lower())


def rule_lines(text: str) -> list:
    return [l.strip() for l in text.splitlines() if len(l.strip()) >= MIN_RULE_LINE]


def carried(rule: str, candidates: list) -> bool:
    """True when one candidate line holds at least MIN_WORD_RECALL of the rule's words."""
    needed = words(rule)
    if not needed:
        return True
    for cand in candidates:
        have = set(words(cand))
        if sum(1 for w in needed if w in have) / len(needed) >= MIN_WORD_RECALL:
            return True
    return False


def snapshot_rules() -> list:
    text = read(SNAPSHOT)
    assert text, "tests/gate/builder_rules_snapshot.txt is missing"
    return rule_lines(text)


class TheBuilderKeepsRoomUnderItsCap(unittest.TestCase):
    """R118, AC223 (row 573)."""

    def test_a_procedure_section_left_the_builder_file_for_the_reference(self):
        agent_lines = rule_lines(read(BUILDER))
        gone = [r for r in snapshot_rules() if not carried(r, agent_lines)]
        moved = sum(len(r.encode("utf-8")) for r in gone)
        self.assertGreaterEqual(moved, MIN_MOVED_BYTES,
                                f"{moved} bytes of the builder's rule lines left agents/laravel-builder.md; "
                                f"a moved procedure section is at least {MIN_MOVED_BYTES} bytes")

    def test_the_reference_grew_by_the_moved_section(self):
        self.assertTrue(REFERENCE.is_file(), "builder-procedures.md is missing")
        size = REFERENCE.stat().st_size
        self.assertGreaterEqual(size, REFERENCE_BYTES_BEFORE + MIN_MOVED_BYTES,
                                f"builder-procedures.md is {size} bytes; the moved section adds at least "
                                f"{MIN_MOVED_BYTES} bytes to its {REFERENCE_BYTES_BEFORE}")

    def test_no_builder_rule_was_dropped_by_the_move(self):
        carriers = rule_lines(read(BUILDER) + "\n" + read(REFERENCE))
        dropped = [r for r in snapshot_rules() if not carried(r, carriers)]
        self.assertEqual(dropped, [], "rule lines in neither the builder file nor builder-procedures.md:\n"
                         + "\n".join(d[:120] for d in dropped))

    def test_the_builder_startup_stays_at_least_2_kb_under_its_cap(self):
        total, budget = startup(budget_module(), BUILDER)
        self.assertEqual(budget, 48 * 1024, "the builder is counted against the 48 KB agent budget")
        self.assertLessEqual(total, STARTUP_CAP - REQUIRED_ROOM,
                             f"builder startup is {total} bytes, {STARTUP_CAP - total} under its {STARTUP_CAP} byte "
                             f"cap; at least {REQUIRED_ROOM} bytes must stay free")

    def test_the_budget_check_passes_for_every_agent(self):
        run = subprocess.run([sys.executable, str(REPO / "scripts/agent_budget.py")], capture_output=True, text=True,
                             cwd=REPO)
        self.assertEqual(run.returncode, 0, "scripts/agent_budget.py fails\n" + run.stdout + run.stderr)


if __name__ == "__main__":
    unittest.main()
