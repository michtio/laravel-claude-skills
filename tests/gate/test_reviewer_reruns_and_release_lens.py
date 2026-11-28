"""Reviewer, deep reviewer and review checker rules from the second field-test pass: which gate to rerun, gate
commit order, PR body claims, the release lens, container swaps, test weakening by message substring, the
optional-locks variable and learnings.

Requirements R14, R16 (review agents), R22 (gate discipline). Gaps rows 193, 195, 196, 204, 207, 208, 217, 218,
225, 229 and 238.
Contract: tests/S11d/CONTRACT.md, section 4.

A rule counts only when one paragraph or bullet of the agent's own file carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_reviewer_reruns_and_release_lens.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402

REVIEWERS = ("laravel-reviewer", "laravel-reviewer-deep")


class GateReruns(unittest.TestCase):
    def test_a_full_suite_gate_is_rerun_unfiltered_on_an_isolated_suite(self):
        # Row 193: a consolidation gate is the whole suite unchanged
        for stem in REVIEWERS:
            with self.subTest(agent=stem):
                line_in(self, agent(self, stem), r"(consolidation|full suite|whole suite)", r"unfiltered", r"isolated",
                        r"(test script|composer test|one at a time)",
                        label="when the plan's gate is the full suite and the suite is isolated, rerun it unfiltered, then the project's test script, one at a time")

    def test_the_brief_explicit_gate_command_wins(self):
        # Row 218
        for stem in REVIEWERS:
            with self.subTest(agent=stem):
                line_in(self, agent(self, stem), r"brief", r"explicit", r"gate command", r"(wins|as written)",
                        label="on an isolated suite the brief's explicit gate command wins and is rerun as written")

    def test_the_optional_locks_variable_is_never_exported(self):
        # Row 217
        for stem in REVIEWERS:
            with self.subTest(agent=stem):
                text = agent(self, stem)
                line_in(self, text, r"GIT_OPTIONAL_LOCKS", r"never export",
                        label="GIT_OPTIONAL_LOCKS=0 is set per command, never exported")
                line_in(self, text, r"env -u GIT_OPTIONAL_LOCKS", r"(gate|rerun|test)",
                        label="gate commands run with `env -u GIT_OPTIONAL_LOCKS`")
                self.assertNotRegex(text, r"(?i)export it at the start", "the agent still tells itself to export the variable")


class GateCommitsAndClaims(unittest.TestCase):
    def test_a_gate_commit_after_the_code_it_pins_is_a_g1_breach(self):
        # Row 196
        for stem in REVIEWERS:
            with self.subTest(agent=stem):
                line = line_in(self, agent(self, stem), r"git log --reverse", r"gate commit", r"(?-i:G1)",
                               label="list each gate commit's position in git log --reverse and report a gate that follows the code it pins as a G1 order breach")
                self.assertRegex(line, r"(?i)red on the commit before", "the finding says whether the test is red on the commit before that code")

    def test_the_pr_body_gate_claims_are_checked_against_git(self):
        # Rows 195 and 196, reviewer half
        for stem in REVIEWERS:
            with self.subTest(agent=stem):
                line_in(self, agent(self, stem), r"PR body", r"(gate|lock)", r"(against git|rerun|stale)",
                        label="check the PR body's gate and lock claims against git")


class ReleaseLens(unittest.TestCase):
    def test_readme_enumerations_are_diffed_against_class_constants(self):
        # Row 207
        for stem in REVIEWERS:
            with self.subTest(agent=stem):
                line_in(self, agent(self, stem), r"README", r"enumerat", r"const",
                        label="diff every README enumeration against the class constants")

    def test_a_shared_property_has_one_type_across_events(self):
        # Row 207
        for stem in REVIEWERS:
            with self.subTest(agent=stem):
                line_in(self, agent(self, stem), r"(shared|same) property", r"type", r"(events|summaries)",
                        label="compare the type of a shared property across all events and summaries")


class ContainerSwaps(unittest.TestCase):
    def test_a_fix_on_bindings_checks_each_public_name_swap(self):
        # Row 229
        for stem in REVIEWERS:
            with self.subTest(agent=stem):
                line_in(self, agent(self, stem), r"(binding|public class)", r"swap", r"instance\(\)", r"test",
                        label="for a fix touching container bindings, check how each public name behaves when an app swaps it, with a test per documented swap")

    def test_internal_callers_resolve_the_interface(self):
        # Row 225
        for stem in ("laravel-review-checker", "laravel-reviewer"):
            with self.subTest(agent=stem):
                line_in(self, agent(self, stem), r"interface", r"(internal )?callers?", r"(concrete|resolve)",
                        label="when a slice puts a service behind an interface, every internal caller of the concrete class resolves the interface")


class TestWeakening(unittest.TestCase):
    def test_a_throws_message_substring_is_an_exact_expectation(self):
        # Row 238
        for stem in REVIEWERS:
            with self.subTest(agent=stem):
                line_in(self, agent(self, stem), r"(->throws|toThrow)", r"substring", r"(widen|loos)",
                        label="widening the message substring of ->throws() or toThrow() is test weakening")


class SkillsAndLearnings(unittest.TestCase):
    def test_a_named_reference_that_is_not_installed_is_reported(self):
        # Row 204, reviewer half
        for stem in REVIEWERS:
            with self.subTest(agent=stem):
                line_in(self, agent(self, stem), r"reference", r"(brief|caller) names", r"not installed", r"\.claude/skills",
                        label="a reference the brief names that is not installed in .claude/skills is reported")

    def test_the_deep_reviewer_returns_learnings_as_rows(self):
        # Row 208
        line_in(self, agent(self, "laravel-reviewer-deep"), r"learnings", r"rows? ready to paste", r"(caller|orchestrator)",
                label="the deep reviewer returns learnings as rows ready to paste; the caller appends them")


if __name__ == "__main__":
    unittest.main()
