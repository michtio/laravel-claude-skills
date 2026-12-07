"""The gated-build docs call for a consolidation-and-speed slice at each release branch and when the suite passes the
profile's `laravel.suite_budget`; the builder reports a full suite run over the budget under Open; the review checker's
conventions lens and both reviewers name per-test setup cost as a finding.

R130 (AC238), R131 (AC240), row 591 of internal-docs/skills-gaps.md. Contract: tests/S12z/CONTRACT.md.
The Pest half of R130 (`suite_budget` accepted, validated, printed and documented, AC239) is tests/Profile/SuiteBudgetTest.php.

Each rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words:
- AC238, the docs: "the gated-build docs" are every Markdown file of resources/boost/skills/laravel-gated-build/
  (builder-procedures.md included) plus docs/outside-builders.md. The call for the slice at each release branch; the call
  for it over the budget with the defaults 1000 tests and 300 seconds; its scope (review-round files, per-test setup,
  fixed sleeps); the assertion count that never drops; a locked gate file that changes only by a named gate amendment.
- AC238, the builder: the builder's rules (agent file plus on-demand reference) say a full suite run over the budget
  is reported under Open.
- AC240: the review checker (its `## Lenses` section, where the conventions lens lives) and both reviewers (agent files)
  carry two rules each: a database wipe per test (`RefreshDatabase`, `Schema::dropAllTables()` in a base setUp) in test
  files that never touch the database, and fixed sleeps or start delays in racer or concurrency tests.

Run: python3 -m unittest discover -s tests/gate -p 'test_consolidation_and_speed_slice_and_per_test_setup_cost.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from builder_procedures import builder_rules  # noqa: E402
from gated_build_docs import gated_build_docs  # noqa: E402
from skill_content import agent, line_in, section  # noqa: E402

SLICE = r"consolidation[- ]and[- ]speed"

WIPE = (
    r"per[- ]test setup|setup cost",
    r"\bwipe\w*",
    r"RefreshDatabase|dropAllTables",
    r"per[- ]test|every test|each test",
    r"\b(never|not|don't|do not)\b[^.;]{0,20}\btouch\w* the (database|db)\b|\bno database\b|without (touching )?(a|the) database",
)
WIPE_LABEL = ("per-test setup cost is a finding: a database wipe per test (`RefreshDatabase`, `Schema::dropAllTables()` in a "
              "base setUp) applied to test files that never touch the database")
SLEEP = (r"fixed sleeps?|\bsleep\(", r"start delays?", r"racers?|concurrency")
SLEEP_LABEL = "per-test setup cost is a finding: fixed sleeps or start delays in racer or concurrency tests"


def lenses(test: unittest.TestCase) -> str:
    body = section(agent(test, "laravel-review-checker"), "Lenses")
    test.assertTrue(body.strip(), "agents/laravel-review-checker.md has no `## Lenses` section")
    return body


class AConsolidationAndSpeedSliceIsCalledFor(unittest.TestCase):
    """R130, AC238 (row 591)."""

    def test_the_docs_call_for_the_slice_at_each_release_branch(self):
        line_in(self, gated_build_docs(self), SLICE, r"\brelease branch\w*", r"\beach\b|\bevery\b|\bat the\b",
                label="a consolidation-and-speed slice is called for at each release branch")

    def test_the_docs_call_for_the_slice_when_the_suite_passes_the_budget_with_its_defaults(self):
        line_in(self, gated_build_docs(self), SLICE, r"\bsuite_budget\b", r"\b1000\b", r"\b300\b",
                label="a consolidation-and-speed slice is called for when the full suite passes laravel.suite_budget "
                      "(default 1000 tests or 300 seconds)")

    def test_the_slice_scope_names_review_round_files_per_test_setup_and_fixed_sleeps(self):
        line_in(self, gated_build_docs(self), r"review[- ]round", r"per[- ]test setup", r"fixed sleeps?",
                r"\bfold\w*|\bconsolidat\w*",
                label="the slice folds review-round files into feature files, cuts per-test setup and replaces fixed sleeps")

    def test_the_slice_never_lowers_the_assertion_count(self):
        line_in(self, gated_build_docs(self), r"\bassertion count\b", r"\bnever\b", r"\blower\w*|\bdrop\w*|\breduc\w*|\bfall\w*",
                label="the assertion count never drops in a consolidation-and-speed slice")

    def test_a_locked_gate_file_changes_only_by_a_named_gate_amendment(self):
        line_in(self, gated_build_docs(self), r"\blocked gate files?\b", r"gate amendment", r"\bamend\w*", r"\bonly\b",
                label="a locked gate file changes only by a named gate amendment (`test(gate): <slice> (amend: <reason>)`)")

    def test_the_builder_reports_a_full_suite_run_over_the_budget_under_open(self):
        line_in(self, builder_rules(self), r"\bsuite_budget\b|\bbudget\b", r"\bfull suite\b", r"\bOpen\b", r"\breport\w*",
                label="the builder reports a full suite run over the budget (laravel.suite_budget) under Open")


class PerTestSetupCostIsAFinding(unittest.TestCase):
    """R131, AC240 (row 591)."""

    def test_the_review_checker_names_a_database_wipe_per_test_in_files_that_never_touch_the_database(self):
        line_in(self, lenses(self), *WIPE, label=WIPE_LABEL)

    def test_the_review_checker_names_fixed_sleeps_and_start_delays_in_racer_tests(self):
        line_in(self, lenses(self), *SLEEP, label=SLEEP_LABEL)

    def test_the_reviewer_names_a_database_wipe_per_test_in_files_that_never_touch_the_database(self):
        line_in(self, agent(self, "laravel-reviewer"), *WIPE, label=WIPE_LABEL)

    def test_the_reviewer_names_fixed_sleeps_and_start_delays_in_racer_tests(self):
        line_in(self, agent(self, "laravel-reviewer"), *SLEEP, label=SLEEP_LABEL)

    def test_the_deep_reviewer_names_a_database_wipe_per_test_in_files_that_never_touch_the_database(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), *WIPE, label=WIPE_LABEL)

    def test_the_deep_reviewer_names_fixed_sleeps_and_start_delays_in_racer_tests(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), *SLEEP, label=SLEEP_LABEL)


if __name__ == "__main__":
    unittest.main()
