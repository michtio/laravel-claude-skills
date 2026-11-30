"""Builder rules from a package's breaking build round and the pack's own review round: locked gate tests that
contradict each other, the union lock loop on macOS's bash 3.2, and a frozen tree for a suite that checks the checkout.

Requirement R32 (AC44, AC45). Gaps rows 358, 360 and 369 (the builder half).
Contract: tests/S12f/CONTRACT.md, section 3.

A rule counts only when one paragraph or bullet of the agent's own file carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_builder_contradicting_gates_and_bash_lock_loops.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402
from builder_procedures import builder_rules, builder_rules_section  # noqa: E402  (S12n amendment)


def builder(test: unittest.TestCase) -> str:
    return agent(test, "laravel-builder")


class ContradictingLockedGates(unittest.TestCase):
    """R32, AC45 (row 358): no passing gate exists when locked tests contradict each other."""

    def test_contradicting_locked_gates_stop_the_builder_and_no_fake_is_detected_in_production_code(self):
        line = line_in(self, builder(self), r"contradict", r"\blocked\b", r"production code", r"\bfakes?\b",
                       label="locked gate tests that contradict each other or an older locked test: build to the spec, "
                             "report both under Open, never detect a test fake in production code")
        self.assertRegex(line, r"(?i)\bnever\b", "detecting a fake in production code is forbidden")
        self.assertRegex(line, r"\bOpen\b", "both conflicting tests are named under Open")
        self.assertRegex(line, r"(?i)\bspec\b", "the build stays on the spec")


class Bash32LockLoop(unittest.TestCase):
    """R32, AC45 (row 360): the union lock loop in a form macOS's bash 3.2 runs."""

    def test_the_lock_loop_uses_indexed_arrays_and_fails_on_no_paths(self):
        # S12n amendment: the loop's form lives in the builder's on-demand reference.
        line = line_in(self, builder_rules(self), r"bash 3\.2", r"associative", r"indexed", r"(nonzero|non-zero)",
                       r"no paths",
                       label="on macOS bash 3.2 the lock loop uses parallel indexed arrays (no associative arrays) and exits "
                             "nonzero when it read no paths")
        self.assertRegex(line, r"(?i)\bzsh\b", "the line says zsh does not word-split, so the script runs under bash")


class FrozenTree(unittest.TestCase):
    """R32, AC44 (row 369, the builder half): a suite that compares the checkout runs on a frozen tree."""

    def test_a_suite_that_compares_the_checkout_runs_last_on_a_frozen_tree(self):
        line = line_in(self, builder(self), r"frozen", r"tracked files?", r"(unchanged|before and after)",
                       label="a suite that checks the checkout is unchanged runs on a committed, frozen tree; never edit a "
                             "tracked file while it runs")
        self.assertRegex(line, r"(?i)\b(void|rerun)\b", "a failure after a mid-run edit is void until rerun clean")


if __name__ == "__main__":
    unittest.main()
