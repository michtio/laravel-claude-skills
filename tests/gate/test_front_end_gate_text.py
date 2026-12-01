"""The text side of the front-end gate wiring: the Boost guideline names the front-end gate, and the agents that read a
test run's exit treat a Vitest run that found no test files as a failure.

A project with a front end gets `npm run test` in its one gate command (the setup's planners, gated in
tests/Profile/FrontEndGateWiringTest.php). Two texts go with it: the pack's Boost guideline, which every agent of the
project reads, must say there is a front-end gate and what it is; and the exit rules that already tell the builder and
both reviewers how to read a Pest run (exit 0 pass, exit 1 fail, no result line a broken run) must cover Vitest, whose
run with no test files exits 1 with `No test files found` (its default).

Requirement R92 (AC197).
Contract: tests/S12t/CONTRACT.md.

Each rule counts when ONE line (a paragraph or a bullet) carries it by its operative words, as in the earlier agent
gates. The builder's rules are the agent file plus the reference it loads on demand (builder-procedures.md), through the
shared helper: the agent file sits at its startup limit, so the Vitest exit rule belongs in the reference.

Run: python3 -m unittest tests.gate.test_front_end_gate_text -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from builder_procedures import builder_rules  # noqa: E402
from skill_content import CORE, agent, line_in, read  # noqa: E402

# The Pest rule says a run without a result line is "a broken run, never a proof"; the Vitest rule may say the run
# fails or is a broken run that proves nothing: either way it is never a pass.
NEVER_A_PASS = r"\bfail(s|ed|ure)?\b|broken run|never a (proof|pass)"


class TheBoostGuidelineNamesTheFrontEndGate(unittest.TestCase):
    """R92, AC197: resources/boost/guidelines/core.blade.php says a project with a front end has a gate, and what it is."""

    def test_the_guideline_names_the_front_end_gate_as_npm_run_test_with_vitest(self):
        line_in(self, read(CORE), r"front[- ]end", r"\bnpm run test\b", r"\bVitest\b",
                label="the front-end gate is npm run test, which runs the Vitest tests")


class AVitestRunWithNoTestFilesIsNotAPass(unittest.TestCase):
    """R92, AC197: mirror of the Pest exit rules, in the builder's rules and in both reviewers."""

    def test_the_builder_reads_no_test_files_found_as_a_failure(self):
        line_in(self, builder_rules(self), r"\bVitest\b", r"No test files found", NEVER_A_PASS,
                label="a Vitest run that finds no test files (`No test files found`) is a failure, never a pass")

    def test_the_reviewer_reads_no_test_files_found_as_a_failure(self):
        line_in(self, agent(self, "laravel-reviewer"), r"\bVitest\b", r"No test files found", NEVER_A_PASS,
                label="laravel-reviewer: a Vitest rerun that finds no test files is a failure, never a pass")

    def test_the_deep_reviewer_reads_no_test_files_found_as_a_failure(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), r"\bVitest\b", r"No test files found", NEVER_A_PASS,
                label="laravel-reviewer-deep: a Vitest rerun that finds no test files is a failure, never a pass")


if __name__ == "__main__":
    unittest.main()
