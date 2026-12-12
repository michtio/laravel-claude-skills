"""Builder and reviewer rules from a package's second build and review: global middleware that masks a mutation in
revert-to-prove, the Larastan bootstrap error, and every AC a plan's gate line claims having a test.

Requirements R15, R16 (agent rules). Gaps rows 346 with 335 (one ruling), 340 and 344 (the builder half) and 347 (the
reviewer half).
Contract: tests/S12d/CONTRACT.md, section 3.

A rule counts only when one paragraph or bullet of the agent's own file carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_builder_reviewer_middleware_and_ac_coverage.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in, section  # noqa: E402
from builder_procedures import builder_rules, builder_rules_section  # noqa: E402  (S12n amendment)


def builder(test: unittest.TestCase) -> str:
    return agent(test, "laravel-builder")


class GlobalMiddlewareInRevertToProve(unittest.TestCase):
    def test_revert_to_prove_names_the_global_middleware_that_masks_a_mutation(self):
        # Rows 346 and 335 (ruling)
        body = builder_rules_section(self, "Revert-to-prove")  # S12n amendment: agent file plus reference
        self.assertTrue(body.strip(), "laravel-builder.md has no Revert-to-prove section")
        line_in(self, body, r"global middleware", r"TrimStrings", r"ConvertEmptyStringsToNull", r"mutation",
                label="global middleware (TrimStrings, ConvertEmptyStringsToNull) can mask a mutation in revert-to-prove")


class LarastanBootstrapError(unittest.TestCase):
    def test_the_larastan_bootstrap_error_is_rechecked_with_one_debug_run(self):
        # Rows 340 and 344 (row 327 closed it once as a one-off; it came back three times)
        line_in(self, builder(self), r"LARAVEL_VERSION", r"--debug",
                label="on Larastan's `Undefined constant LARAVEL_VERSION` bootstrap error, run PHPStan once with --debug (one process)")


class EveryClaimedAcHasATest(unittest.TestCase):
    def test_the_reviewer_finds_a_tagged_test_for_every_ac_the_gate_line_claims(self):
        # Row 347 (ruling): the reviewer's check
        line = line_in(self, agent(self, "laravel-reviewer"), r"gate line", r"\bACs?\b", r"\b(every|each)\b",
                       r"(tagged|group)",
                       label="the reviewer checks that every AC the plan's gate line claims has a test tagged with that AC")
        self.assertRegex(line, r"(?i)finding", "an AC with no test is reported as a finding")


if __name__ == "__main__":
    unittest.main()
