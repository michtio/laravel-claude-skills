"""Proposed fixes traced against what the callee guarantees, briefs that state a return type, and plan blocks that
name the rulings built elsewhere.

A review proposed closing a verify-the-changed-address hole by comparing the posted email with the member's current
address; the dependency already accepts a code only when the posted address matches the current one, so the guard
always passed and the hole stayed open, which only a regression test written against the hole showed. A brief offered
"a new property, or a method on the consume result" for a call that returns `?Member`, which can carry neither; the
gate writer had to find the event as the carrier. A brief asked whether a ruling belonged to the slice; the plan put
it in another slice, but the slice block never said so and the gate writer searched the whole plan.

Requirements R71 (AC144) and R72 (AC145, AC146). Gaps rows 437, 440 and 448.
Contract: tests/S12o/CONTRACT.md, section 4.

AC144 is a security rule about review advice and pins its decision as phrases: the condition (a Fix that adds a guard),
the check (trace what the callee guarantees, a guard that always passes is a no-op) and the proof (the test that must
go red without the fix). The orchestrator rule counts when the first matching line over laravel-gated-build's SKILL.md
and its references (not as-builder.md or builder-procedures.md, which are the builder's) carries it, in a reference
SKILL.md names.

Run: python3 -m unittest discover -s tests/gate -p 'test_proposed_fixes_return_type_briefs_and_not_here.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import SKILLS, agent, line_in, read  # noqa: E402

GATED = SKILLS / "laravel-gated-build"
SKILL = GATED / "SKILL.md"
BUILDER_PAGES = ("as-builder.md", "builder-procedures.md")
REVIEWERS = ("laravel-review-checker", "laravel-reviewer", "laravel-reviewer-deep")


def orchestrator_line(test: unittest.TestCase, *patterns: str, label: str) -> str:
    """The first line over SKILL.md and its orchestrator references matching every pattern."""
    skill = read(SKILL)
    paths = [SKILL] + [p for p in sorted((GATED / "references").glob("*.md")) if p.name not in BUILDER_PAGES]
    for path in paths:
        for line in read(path).splitlines():
            if all(re.search(p, line, re.I) for p in patterns):
                if path != SKILL:
                    rel = f"references/{path.name}"
                    test.assertIn(rel, skill, f"the rule lives in {rel}, but SKILL.md never names {rel}")
                return line
    test.fail(f"no line of laravel-gated-build (SKILL.md or an orchestrator reference it names) states: {label}")


class ProposedFixesTracedAndProven(unittest.TestCase):
    """R71, AC144 (row 437): a Fix that adds a guard is traced against what the callee guarantees and names its red test."""

    def test_each_reviewer_traces_a_proposed_guard_and_names_the_test_red_without_it(self):
        for stem in REVIEWERS:
            with self.subTest(agent=stem):
                line = line_in(self, agent(self, stem), r"guarantee", r"red without",
                               label=f"{stem}: a Fix that adds a guard first traces what the called code already "
                                     "guarantees about the compared value, and names the test that must go red without it")
                self.assertRegex(line, r"\bFix\b", "the rule governs the Fix: line")
                self.assertRegex(line, r"(?i)\bguard\b", "the condition: a fix that adds a guard or comparison")
                self.assertRegex(line, r"(?i)\btrac", "trace what the dependency guarantees first")
                self.assertRegex(line, r"(?i)\bno-op\b|\balways pass", "a guard that always passes is a no-op")
                self.assertRegex(line, r"(?i)\btest\b", "the test that must go red without the fix")


class BriefsStateTheCurrentReturnType(unittest.TestCase):
    """R72, AC145 (row 440): a brief asking for a backward-compatible result change states the current return type."""

    def test_a_result_change_brief_states_the_return_type_its_options_must_fit(self):
        line = orchestrator_line(self, r"\bbrief", r"return type",
                                 label="a brief that asks for a backward-compatible change to what a call returns states "
                                       "its current return type, so the options it offers fit it")
        self.assertRegex(line, r"(?i)\bcurrent\b", "the call's current return type")
        self.assertRegex(line, r"(?i)backward.compatible|\bBC\b", "a backward-compatible result change")
        self.assertRegex(line, r"(?i)\boptions?\b", "the options the brief offers fit that type")
        self.assertRegex(line, r"(?i)\bevent\b", "or name the carrier that does, such as an event the call dispatches")


class SliceBlocksNameRulingsBuiltElsewhere(unittest.TestCase):
    """R72, AC146 (row 448): the planner's slice block lists the rulings that touch it but are built in another slice."""

    def test_the_slice_block_has_a_not_here_line(self):
        line = line_in(self, agent(self, "laravel-planner"), r"Not here",
                       label="the slice block's Not here line: rulings that touch the slice's flows but are built in "
                             "another slice, each with its slice, or none")
        self.assertRegex(line, r"(?i)\brulings?\b", "the rulings")
        self.assertRegex(line, r"(?i)\banother slice\b|\belsewhere\b", "built in another slice")
        self.assertRegex(line, r"\bS\d+\b", "each with its slice id")
        self.assertRegex(line, r"(?i)\bnone\b", "or none")


if __name__ == "__main__":
    unittest.main()
