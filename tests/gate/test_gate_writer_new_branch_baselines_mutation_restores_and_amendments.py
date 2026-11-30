"""Gate writer rules from a package's S4 gate and another package's S15 gate: an equality gate that gains a branch
is green before the build, because with the feature absent the new branch falls back to the old one, which already
equals the others, so every row compares against the new branch and its own new effect is asserted first; a mutation
run whose backup and restore went to two paths stacked four mutations silently, so one backup path, a `cmp` after
every restore and a stop on a failed restore; a rule change that widens an existing rule broke three locked tests the
plan never named, found only by the whole suite on the throwaway implementation, so that run is the whole suite and
every forced amendment is named in the plan block, each keeping its test's intent; and PHPStan on the gate writer's
own test files reports pre-existing noise (the project's `paths` cover `src` only) and the expected errors of the
API the gate adds (`arguments.count`, `method.void`), which are listed by identifier as red by design.

Requirement R59 (AC109 to AC112). Gaps rows 420, 422, 424 and 426.
Contract: tests/S12m/CONTRACT.md, section 2.

A rule counts only when one paragraph or bullet of agents/laravel-gate-writer.md carries it by its operative words
(the first such line).

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_new_branch_baselines_mutation_restores_and_amendments.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


def gate_writer(test: unittest.TestCase) -> str:
    return agent(test, "laravel-gate-writer")


class NewBranchIsTheEqualityBaseline(unittest.TestCase):
    """R59, AC109 (row 420): a branch added to an equality gate is every row's baseline, its own effect asserted first."""

    def test_a_new_branch_in_an_equality_gate_is_the_baseline_with_its_own_effect_asserted_first(self):
        line = line_in(self, gate_writer(self), r"\bequal", r"\bnew branch\b",
                       label="when a slice adds a branch to an equality gate, every row compares against the new "
                             "branch, whose own new effect is asserted first")
        self.assertRegex(line, r"(?i)\bbaseline\b", "the new branch is the baseline")
        self.assertRegex(line, r"(?i)\b(every|each) row\b", "of every row")
        self.assertRegex(line, r"(?i)\beffect\b", "the new branch's own effect (one link queued) is asserted")
        self.assertRegex(line, r"(?i)\bfirst\b", "before the comparison")
        self.assertRegex(line, r"(?i)\bfalls? back\b", "the reason: with the feature absent the new branch falls back")
        self.assertRegex(line, r"(?i)\bgreen\b", "so the plain comparison is green before the build")


class MutationRunsRestoreFromOnePath(unittest.TestCase):
    """R59, AC110 (row 422): a mutation run keeps one backup path, checks each restore with cmp and stops on a failure."""

    def test_a_mutation_run_checks_every_restore_and_stops_on_a_failed_one(self):
        line = line_in(self, gate_writer(self), r"\bmutation", r"\bcmp\b", r"\brestor",
                       label="a mutation run keeps one backup path, checks the restore with cmp after every mutation "
                             "and stops on a failed restore")
        self.assertRegex(line, r"(?i)\b(one|a single) backup( path| copy)?\b", "one backup path, never a fallback copy")
        self.assertRegex(line, r"(?i)\b(every|each) mutation\b", "the cmp runs after every mutation")
        self.assertRegex(line, r"(?i)\bstops?\b", "a failed restore stops the run")
        self.assertRegex(line, r"(?i)\bstack", "the reason: unrestored mutations stack")


class ThrowawayRunsTheWholeSuite(unittest.TestCase):
    """R59, AC111 (row 424): the throwaway implementation runs the whole suite and every forced amendment is named."""

    def test_the_throwaway_implementation_runs_the_whole_suite_and_names_every_amendment(self):
        line = line_in(self, gate_writer(self), r"\bthrowaway\b", r"\b(whole|full) suite\b",
                       label="run the whole suite on the throwaway implementation, not only the gate groups, and name "
                             "every amendment it forces in the plan block")
        self.assertRegex(line, r"(?i)\bgroups?\b", "not only the gate groups")
        self.assertRegex(line, r"(?i)\b(every|each) amendment\b", "every amendment the run forces is named")
        self.assertRegex(line, r"(?i)\bplan\b", "in the plan block")
        self.assertRegex(line, r"(?i)\bintent\b", "each amendment keeps its test's intent")


class PhpstanRedByDesignIdentifiers(unittest.TestCase):
    """R59, AC112 (row 426): PHPStan on the gate files lists the new API's errors by identifier as red by design."""

    def test_phpstan_on_the_gate_files_lists_expected_identifiers_as_red_by_design(self):
        line = line_in(self, gate_writer(self), r"\bphpstan\b", r"\bred[- ]by[- ]design\b",
                       label="PHPStan on your test files: the errors of the API the gate adds are listed by identifier "
                             "as red by design, and the noise of a config whose paths miss tests is named")
        self.assertRegex(line, r"arguments\.count", "an added parameter shows as arguments.count")
        self.assertRegex(line, r"method\.void", "a method the gate expects a value from shows as method.void")
        self.assertRegex(line, r"(?i)\bidentifiers?\b", "listed by identifier")
        self.assertRegex(line, r"ddev exec vendor/bin/phpstan analy[sz]e", "run through the runner on the file")
        self.assertRegex(line, r"(?i)\bpaths\b", "the project's paths may not cover tests")
        self.assertRegex(line, r"(?i)\bnoise\b", "so the run reports pre-existing noise, named as such")


if __name__ == "__main__":
    unittest.main()
