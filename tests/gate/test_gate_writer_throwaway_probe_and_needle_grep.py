"""The gate writer probes passability in the checkout, never in a copy, and greps the locked gate tests before pinning a
needle.

R108 (AC213), rows 552 and 558 of internal-docs/skills-gaps.md. Contract: tests/S12w/CONTRACT.md.
Amended by R134 (tests/S12aa/CONTRACT.md, Round 2): the throwaway-copy probe is gone; the line now forbids the old route.

Two rules of agents/laravel-gate-writer.md, each counted when ONE line (a paragraph, a bullet or a table row) carries it
by its operative words:
- passability is probed in the checkout itself with a stub under tests/, never in a git worktree or a copy of the
  repository, never by editing source;
- before pinning a needle (a phrase, a symbol) in an agent or skill file, the writer greps the locked gate tests for it.

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_throwaway_probe_and_needle_grep.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


class PassabilityIsProbedInTheCheckoutNeverACopy(unittest.TestCase):
    """R108, AC213 (row 558); R134."""

    def test_passability_is_probed_in_the_checkout_with_a_stub_under_tests_never_in_a_worktree_or_a_copy(self):
        line_in(self, agent(self, "laravel-gate-writer"), r"\bpassab\w+", r"\bcheckout\b", r"\bstub\b", r"`tests/`",
                r"\bnever\b", r"worktree", r"\bcopy\b", r"`src/`",
                label="probe passability in the checkout itself with a stub under tests/, never in a git worktree "
                      "or a copy of the repository, never by editing src/")


class ANeedleIsGreppedInTheLockedTestsBeforeItIsPinned(unittest.TestCase):
    """R108, AC213 (row 552)."""

    def test_the_locked_gate_tests_are_grepped_for_each_needle_before_it_is_pinned_in_an_agent_or_skill_file(self):
        line_in(self, agent(self, "laravel-gate-writer"), r"\bgrep\w*", r"\blocked\b", r"gate tests?",
                r"\bneedles?\b", r"\bbefore\b", r"\bpinn\w+", r"agent|skill file",
                label="grep the locked gate tests for each needle before pinning it in an agent or skill file")


if __name__ == "__main__":
    unittest.main()
