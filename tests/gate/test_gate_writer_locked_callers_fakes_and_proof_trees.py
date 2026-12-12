"""Gate writer rules from a package's breaking gate round and the pack's own local CI gate: where a contract lives,
locked callers and fixtures a changed signature or narrowed behavior breaks, placement pins named before a design is
chosen, the single-use answer read after the burn, project helpers that take the test case, one fake per assertion,
each assertion shown passable, a frozen tree for a suite that checks the checkout, and a refused probe falling back to
a stub, then sample lines, then the uniform-reasons note.

Requirement R31 (AC41 to AC44). Gaps rows 352, 353, 354, 355, 356, 357, 363, 367, 368, 369 (the gate writer half)
and 370.
Contract: tests/S12f/CONTRACT.md, section 2.
Amended by R134 (tests/S12aa/CONTRACT.md, Round 2): the chain loses its scratch-worktree step.

A rule counts only when one paragraph or bullet of the agent's own file carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_locked_callers_fakes_and_proof_trees.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


def writer(test: unittest.TestCase) -> str:
    return agent(test, "laravel-gate-writer")


class LockedCallersAndFixtures(unittest.TestCase):
    """R31, AC41 (rows 353, 357, 368): a changed signature or a narrowed shared behavior greps the earlier locked gates."""

    def test_a_changed_signature_or_semantic_amends_locked_callers_and_fixtures_in_the_same_round(self):
        line = line_in(self, writer(self), r"signature", r"semantic", r"\blocked\b", r"\bgrep", r"fixture", r"amend",
                       r"Breaks later",
                       label="a gate changing a public signature or a shared semantic greps the earlier locked gates for "
                             "callers and fixtures relying on the old behavior, amends them, and lists them under Breaks later:")
        self.assertRegex(line, r"(?i)same (gate )?round", "the amendments land in the same gate round as the change")


class ConstraintsFromLockedPins(unittest.TestCase):
    """R31, AC41 (row 363): locked pins that constrain where a design can go are named before the design is chosen."""

    def test_locked_tests_on_each_touched_file_are_named_on_constraints_before_the_design(self):
        line_in(self, writer(self), r"before choosing a design", r"locked tests?", r"Constraints:", r"amendment",
                label="before choosing a design, list the locked tests that assert on each file it touches on Constraints:, "
                      "with the amendment a different design would need")


class ContractHome(unittest.TestCase):
    """R31, AC42 (row 352): the contract lives in the plan block and the gate files' headers, never a slice-named path."""

    def test_the_contract_and_api_sketch_live_in_the_plan_block_and_headers(self):
        line = line_in(self, writer(self), r"contract", r"plan block", r"header", r"API sketch", r"slice[- ](id|named)",
                       label="the contract lives in the slice's plan block (with the API sketch) and each gate file's header "
                             "docblock, never a slice-named path")
        self.assertRegex(line, r"(?i)\b(never|not|no)\b", "a slice-named contract path is refused")
        self.assertRegex(line, r"\bOpen\b", "a brief asking for a slice-named path gets a note under Open")


class SingleUseAnswerAfterTheBurn(unittest.TestCase):
    """R31, AC43 (row 354, the gate writer half): the answer read after the burn and two tokens sharing the key."""

    def test_a_single_use_gate_cuts_in_after_the_burn_and_races_two_tokens_sharing_a_key(self):
        line_in(self, writer(self), r"single.use", r"after the burn", r"distinct tokens", r"\bshar(e|es|ing)\b", r"\bkey\b",
                label="a single-use gate whose answer reads another table after the burn interleaves after the burn too, "
                      "and races two distinct tokens that share the deciding key")


class ProjectHelpersTakingTheTestCase(unittest.TestCase):
    """R31, AC43 (row 355): project helpers that take the test case win over "no $this"."""

    def test_project_helpers_that_take_the_test_case_are_followed_and_their_phpstan_noise_named(self):
        line_in(self, writer(self), r"\$this", r"helpers?", r"test case", r"method\.notFound", r"noise",
                label="follow the project's helpers that take the test case ($this); their method.notFound reports are "
                      "known noise, only missing symbols block")


class OneFakePerAssertion(unittest.TestCase):
    """R31, AC43 (rows 356, 367): never count queued notification jobs under a faked Notification facade."""

    def test_queue_assertions_never_run_under_a_faked_notification_facade(self):
        line = line_in(self, writer(self), r"Notification::fake\(\)", r"Queue::fake\(\)", r"one fake",
                       label="never assert queued jobs under Notification::fake(): assert on one fake per test")
        self.assertRegex(line, r"(?i)\bnever\b", "the combination is forbidden, not discouraged")

    def test_each_new_assertion_is_shown_able_to_pass_before_the_commit(self):
        line_in(self, writer(self), r"assertion", r"can pass at all", r"stub",
                label="before the commit, run each new assertion once against a hand-written stub to see it can pass at all")


class FrozenTree(unittest.TestCase):
    """R31, AC44 (row 369, the gate writer half): a suite that compares the checkout runs on a frozen tree."""

    def test_a_suite_that_compares_the_checkout_runs_last_on_a_frozen_tree(self):
        line = line_in(self, writer(self), r"frozen", r"tracked files?", r"(unchanged|before and after)",
                       label="a suite that checks the checkout is unchanged runs on a committed, frozen tree; never edit a "
                             "tracked file while it runs")
        self.assertRegex(line, r"(?i)\b(void|rerun)\b", "a failure after a mid-run edit is void until rerun clean")


class RefusedCheckoutFallback(unittest.TestCase):
    """R31, AC44 (row 370); R134: a refused probe gets a stub under tests/, then sample lines, then the uniform note."""

    def test_a_refused_probe_moves_from_a_stub_to_sample_line_checks_to_the_uniform_reasons_note_never_a_worktree(self):
        line = line_in(self, writer(self), r"auto mode", r"refus", r"\bstub\b", r"`tests/`", r"sample", r"uniform",
                       label="when auto mode refuses a probe, prove passability with a stub under tests/, else by "
                             "pattern checks against sample lines, else with the note that the reasons are uniform")
        self.assertNotRegex(line, r"(?i)worktree|scratch copy|throwaway copy", "the chain has no worktree or copy step")
        order = [line.lower().index(word) for word in ("stub", "sample", "uniform")]
        self.assertEqual(sorted(order), order, "the chain runs in order: stub, sample lines, the uniform note")


if __name__ == "__main__":
    unittest.main()
