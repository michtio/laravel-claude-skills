"""The builder and both reviewers treat an event or side effect after a database write as deferred to the commit, proven
by a rollback test, and require a test of their own for a throw or refusal branch added in a fix round.

R114 (AC219), row 568 of internal-docs/skills-gaps.md. Contract: tests/S12x/CONTRACT.md.

Two rules, each read in the builder's rules (agents/laravel-builder.md plus its on-demand reference
builder-procedures.md, as every builder gate since the reference exists), in agents/laravel-reviewer.md and in
agents/laravel-reviewer-deep.md, and each counted when ONE line (a paragraph, a bullet or a table row) carries it by its
operative words; the wording around them is the agent author's:
- an event or side effect that follows a database write is deferred to the commit when a transaction is open
  (afterCommit), and a rollback test proves it;
- a new throw or refusal branch added in a fix round comes with its own test.

The agent budget keeps holding (scripts/agent_budget.py exits 0). It is green today and turns red when the new lines push
an agent over its startup budget.

Run: python3 -m unittest discover -s tests/gate -p 'test_post_write_events_deferred_to_commit_and_new_branches_tested.py'
"""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from builder_procedures import builder_rules  # noqa: E402
from skill_content import REPO, agent, line_in  # noqa: E402

DEFERRED = (r"\bafter_?commit\b", r"\brollback\b", r"\btransaction\b", r"\b(events?|side effects?)\b", r"\bwrite\b")
NEW_BRANCH = (r"\bfix[- ]rounds?\b", r"\b(throw\w*|refus\w+)\b", r"\bbranch\w*", r"\b(own test|its own test|test of its own)\b")
DEFERRED_LABEL = ("an event or side effect that follows a database write is deferred to the commit when a transaction is "
                  "open (afterCommit), proven by a rollback test")
NEW_BRANCH_LABEL = "a new throw or refusal branch added in a fix round comes with its own test"


class ThePostWriteEventRule(unittest.TestCase):
    """R114, AC219 (row 568): the deferral and its rollback test."""

    def test_the_builder_defers_a_post_write_event_to_the_commit_and_proves_it_with_a_rollback_test(self):
        line_in(self, builder_rules(self), *DEFERRED, label=DEFERRED_LABEL)

    def test_the_reviewer_checks_a_post_write_event_is_deferred_to_the_commit_with_a_rollback_test(self):
        line_in(self, agent(self, "laravel-reviewer"), *DEFERRED, label=DEFERRED_LABEL)

    def test_the_deep_reviewer_checks_a_post_write_event_is_deferred_to_the_commit_with_a_rollback_test(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), *DEFERRED, label=DEFERRED_LABEL)


class TheNewBranchInAFixRoundRule(unittest.TestCase):
    """R114, AC219 (row 568): the test for a new throw or refusal branch."""

    def test_the_builder_gives_a_new_throw_or_refusal_branch_of_a_fix_round_its_own_test(self):
        line_in(self, builder_rules(self), *NEW_BRANCH, label=NEW_BRANCH_LABEL)

    def test_the_reviewer_flags_a_new_throw_or_refusal_branch_of_a_fix_round_without_its_own_test(self):
        line_in(self, agent(self, "laravel-reviewer"), *NEW_BRANCH, label=NEW_BRANCH_LABEL)

    def test_the_deep_reviewer_flags_a_new_throw_or_refusal_branch_of_a_fix_round_without_its_own_test(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), *NEW_BRANCH, label=NEW_BRANCH_LABEL)


class TheAgentBudgetStillHolds(unittest.TestCase):
    """R114, AC219: the new lines keep every agent inside its startup budget."""

    def test_the_budget_check_passes_for_every_agent(self):
        result = subprocess.run([sys.executable, "scripts/agent_budget.py"], cwd=REPO, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, "scripts/agent_budget.py failed:\n" + result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
