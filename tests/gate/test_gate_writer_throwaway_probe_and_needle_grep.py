"""The gate writer probes passability only in a throwaway copy and greps the locked gate tests before pinning a needle.

R108 (AC213), rows 552 and 558 of internal-docs/skills-gaps.md. Contract: tests/S12w/CONTRACT.md.

Two rules of agents/laravel-gate-writer.md, each counted when ONE line (a paragraph, a bullet or a table row) carries it
by its operative words:
- passability is probed only in a throwaway copy inside the project mount, at a git-ignored path, never by editing source
  in the shared working tree;
- before pinning a needle (a phrase, a symbol) in an agent or skill file, the writer greps the locked gate tests for it.

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_throwaway_probe_and_needle_grep.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


class PassabilityIsProbedInAThrowawayCopy(unittest.TestCase):
    """R108, AC213 (row 558)."""

    def test_passability_is_probed_only_in_a_throwaway_copy_inside_the_project_mount_never_the_shared_tree(self):
        line_in(self, agent(self, "laravel-gate-writer"), r"\bpassab\w+", r"\bthrowaway\b", r"\bcopy\b",
                r"project mount", r"git-?ignored|ignored path|git ignores", r"\bnever\b",
                r"shared (working )?(tree|checkout)",
                label="probe passability only in a throwaway copy inside the project mount (a git-ignored path), "
                      "never by editing source in the shared working tree")


class ANeedleIsGreppedInTheLockedTestsBeforeItIsPinned(unittest.TestCase):
    """R108, AC213 (row 552)."""

    def test_the_locked_gate_tests_are_grepped_for_each_needle_before_it_is_pinned_in_an_agent_or_skill_file(self):
        line_in(self, agent(self, "laravel-gate-writer"), r"\bgrep\w*", r"\blocked\b", r"gate tests?",
                r"\bneedles?\b", r"\bbefore\b", r"\bpinn\w+", r"agent|skill file",
                label="grep the locked gate tests for each needle before pinning it in an agent or skill file")


if __name__ == "__main__":
    unittest.main()
