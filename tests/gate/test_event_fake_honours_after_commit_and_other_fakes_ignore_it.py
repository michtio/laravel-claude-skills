"""The testing pitfall and the gate writer say which fakes honour `afterCommit` and which ignore it, so a rollback gate
never uses the ones that ignore it.

R121 (AC226), row 571 of internal-docs/skills-gaps.md. Contract: tests/S12y/CONTRACT.md.

The rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words:
- laravel-pitfalls/references/testing.md (it keeps its Gap line, R1, and, where internal-docs/ exists, its `## testing`
  source section holds a line citing `skills-gaps row 571`, R2);
- agents/laravel-gate-writer.md.
Each line says `Event::fake()` honours `ShouldDispatchAfterCommit`, the Queue, Bus, Mail and Notification fakes ignore
`afterCommit`, and a rollback gate never uses those fakes.

Run: python3 -m unittest discover -s tests/gate -p 'test_event_fake_honours_after_commit_and_other_fakes_ignore_it.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in, note  # noqa: E402

ROW = 571
FAKES = (r"Event::fake", r"ShouldDispatchAfterCommit", r"\bhonou?rs?\b", r"\bQueue\b", r"\bBus\b", r"\bMail\b",
         r"\bNotification\b", r"\bignor\w+", r"\bafter_?commit\b", r"\brollback\b", r"\bnever\b")
LABEL = ("Event::fake() honours ShouldDispatchAfterCommit, the Queue, Bus, Mail and Notification fakes ignore "
         "afterCommit, so a rollback gate never uses those fakes")


class TheTestingPitfallNamesWhichFakesHonourAfterCommit(unittest.TestCase):
    """R121, AC226 (row 571)."""

    def test_the_testing_notes_say_event_fake_honours_after_commit_and_the_other_fakes_ignore_it(self):
        note(self, *FAKES, label=LABEL, row=ROW)


class TheGateWriterNamesWhichFakesHonourAfterCommit(unittest.TestCase):
    """R121, AC226 (row 571)."""

    def test_the_gate_writer_says_event_fake_honours_after_commit_and_the_other_fakes_ignore_it(self):
        line_in(self, agent(self, "laravel-gate-writer"), *FAKES, label=LABEL)


if __name__ == "__main__":
    unittest.main()
