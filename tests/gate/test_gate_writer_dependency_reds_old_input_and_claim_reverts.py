"""Gate writer rules from a package's S13 and S20 gates: red proofs for dependency-only slices, equal posted fields in
flashed-key comparisons, and the engine of a claim-by-UPDATE revert.

A slice whose rows need no source change, because the behaviour comes from a dependency bump, was green on develop
against the dependency's current working tree; "red on develop" was only provable against the dependency's previous
ref. A form-post enumeration comparison against a reference refusal on another address failed on `_old_input` (the
posted email is flashed), not on the answer. A revert-to-prove of a claim-by-UPDATE stayed green on MySQL, which
counts changed rows: the second claim wrote the same step, affected 0 rows, and the affected-row check still refused
it; only PostgreSQL went red, or MySQL with the affected-row check reverted as well. A capture fed by a class-string
listener passed every gate and split under Octane, which clones the app per request; only a review found it.

Requirement R75 (AC154 to AC156, AC161). Gaps rows 453, 454, 457 and 460. Contract: tests/S12p/CONTRACT.md, section 3.

AC155 extends the line AC103 pins (R55): a second copy fails, because the first match is the old line. AC155 is a
security rule (an enumeration comparison) and pins its decision as phrases: the condition (the posted fields), the
default branch (equal fields, or the same address) and why a difference is not a leak.

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_dependency_reds_old_input_and_claim_reverts.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


def gate_writer_rules(test: unittest.TestCase) -> str:
    return agent(test, "laravel-gate-writer")


class DependencyOnlySlicesProveRedOnTheOldRef(unittest.TestCase):
    """R75, AC154 (row 453): a slice whose behaviour comes from a dependency bump is red against the previous ref."""

    def test_a_dependency_only_slice_names_the_previous_sha_and_the_rows_red_on_develop(self):
        line = line_in(self, gate_writer_rules(self), r"\bdependency\b", r"\bprevious\b",
                       label="a slice whose behaviour comes only from a dependency bump proves red against the "
                             "dependency's previous ref (its sha) and green against the new one, and the contract says "
                             "which rows are red on develop")
        self.assertRegex(line, r"(?i)\bsha\b", "the previous ref is named by its sha")
        self.assertRegex(line, r"(?i)\bred\b", "red against the previous ref")
        self.assertRegex(line, r"(?i)\bgreen\b", "green against the new one")
        self.assertRegex(line, r"(?i)\bcontract\b", "the contract says which rows are which")
        self.assertRegex(line, r"(?i)\bred on develop\b", "the rows red on develop")
        self.assertRegex(line, r"(?i)\bonly\b[^.;]{0,40}\b(old|previous)\b",
                         "and the rows red only on the old dependency")


class FlashedKeyComparisonsPostEqualFields(unittest.TestCase):
    """R75, AC155 (row 454): a flashed-key comparison keeps the posted fields equal, since _old_input flashes them."""

    def test_a_flashed_key_comparison_posts_the_same_values_in_both_branches(self):
        line = line_in(self, gate_writer_rules(self), r"\bform", r"\benumerat", r"\bflash",
                       label="a form-post enumeration comparison also compares the flashed session keys (AC103's line), "
                             "keeping the posted fields equal across branches because _old_input flashes them")
        self.assertRegex(line, r"_old_input", "the old-input flash holds what was posted")
        self.assertRegex(line, r"(?i)\bposted\b", "the condition: what each branch posts")
        self.assertRegex(line, r"(?i)\b(equal|same values?|same fields?)\b",
                         "the default branch: the posted fields stay equal across branches")
        self.assertRegex(line, r"(?i)\bsame address\b", "or a reference refusal on the same address")
        self.assertRegex(line, r"(?i)\bnot a leak\b", "a difference from the posted fields is not a leak")


class ClaimRevertsNameTheirEngine(unittest.TestCase):
    """R75, AC156 (row 457): a claim-by-UPDATE revert runs on PostgreSQL, or reverts the affected-row check too."""

    def test_a_claim_revert_names_the_engine_that_proves_it(self):
        line = line_in(self, gate_writer_rules(self), r"\brevert", r"affected.row",
                       label="a claim-by-UPDATE's revert-to-prove runs on PostgreSQL, or reverts the condition and the "
                             "affected-row check together, and names the engine that proves it")
        self.assertRegex(line, r"PostgreSQL", "PostgreSQL counts matched rows")
        self.assertRegex(line, r"MySQL", "MySQL counts changed rows")
        self.assertRegex(line, r"(?i)\bchanged rows\b", "changed rows")
        self.assertRegex(line, r"(?i)\bmatched rows\b", "matched rows")
        self.assertRegex(line, r"(?i)\btogether\b|\bboth\b", "the condition and the affected-row check reverted together")
        self.assertRegex(line, r"(?i)\bengine\b", "the engine that proves it is named")
        self.assertRegex(line, r"(?i)\bnever\b", "never rely on MySQL's changed-rows count as the guard")


class ListenerFedStateGetsAnOctaneCloneTest(unittest.TestCase):
    """R75, AC161 (rows 460 and 461): state a listener writes and an action reads gets a clone-and-rebind test."""

    def test_listener_fed_state_is_gated_with_a_clone_and_rebind_sandbox(self):
        line = line_in(self, gate_writer_rules(self), r"\bOctane\b", r"\bclone",
                       label="state a listener writes and an action reads gets an Octane-clone sandbox test: clone the "
                             "app, rebind it as the current application, and assert the first request sees its report")
        self.assertRegex(line, r"(?i)\blisteners?\b", "the condition: state a listener writes")
        self.assertRegex(line, r"(?i)\baction\b|\breads?\b", "and an action reads")
        self.assertRegex(line, r"(?i)\brebind", "the clone is rebound as the current application")
        self.assertRegex(line, r"(?i)\bfirst request\b", "the first request in a worker sees its report")
        self.assertRegex(line, r"(?i)\bwithout installing\b|\bwithout Octane\b", "the test needs no Octane install")


if __name__ == "__main__":
    unittest.main()
