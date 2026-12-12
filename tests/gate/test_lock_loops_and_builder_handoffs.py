"""Lock checks over single-file gate commits, and the builder's hand-offs from a package's first build: the gated-build
skill, a caller that forbids agents, compiled views in revert-to-prove, and the checker's register-time config grep.

Requirements R15, R16 (agent and skill rules). Gaps rows 316, 326 and 329 (one ruling), 320, 321, 322, and 324 with
328 (the checker half).
Contract: tests/S12c/CONTRACT.md, section 3.

A rule counts only when one paragraph or bullet of the file carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_lock_loops_and_builder_handoffs.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, agent, line_in, read, section  # noqa: E402
from builder_procedures import builder_rules, builder_rules_section  # noqa: E402  (S12n amendment)

GATED_BUILD = REPO / "resources/boost/skills/laravel-gated-build/SKILL.md"


def builder(test: unittest.TestCase) -> str:
    return agent(test, "laravel-builder")


def skill(test: unittest.TestCase) -> str:
    text = read(GATED_BUILD)
    test.assertTrue(text, "resources/boost/skills/laravel-gated-build/SKILL.md is missing")
    return text


def skill_section_2(test: unittest.TestCase) -> str:
    m = re.search(r"^## 2\.[^\n]*\n(.*?)(?=^## |\Z)", skill(test), re.S | re.M)
    test.assertTrue(m, "laravel-gated-build has no `## 2.` section")
    return m.group(1)


def when_to_use(test: unittest.TestCase) -> str:
    m = re.search(r"\A---\n(.*?)\n---", skill(test), re.S)
    test.assertTrue(m, "laravel-gated-build has no frontmatter")
    for line in m.group(1).splitlines():
        if line.startswith("when_to_use:"):
            return line
    test.fail("laravel-gated-build's frontmatter has no when_to_use line")


UNION_LOOP = (r"\bloop\b", r"\bunion\b", r"summary line")


class UnionLoopLockCheck(unittest.TestCase):
    """One ruling for rows 316, 326 and 329: the lock check may be one loop over the union of gate commits and paths,
    reported as one summary line. The existing one-command-per-gate-commit lines stay (Constraints in the contract)."""

    def test_the_gated_build_skill_allows_one_loop_over_the_union(self):
        line_in(self, skill(self), *UNION_LOOP,
                label="laravel-gated-build: the lock check may be one loop over the union of gate commits and paths, one summary line")

    def test_the_builder_allows_one_loop_over_the_union(self):
        line_in(self, builder_rules(self), *UNION_LOOP,  # S12n amendment: agent file plus reference
                label="laravel-builder: the lock check may be one loop over the union of gate commits and paths, one summary line")

    def test_the_reviewer_allows_one_loop_over_the_union(self):
        line_in(self, agent(self, "laravel-reviewer"), *UNION_LOOP,
                label="laravel-reviewer: the lock check may be one loop over the union of gate commits and paths, one summary line")

    def test_section_2_accepts_one_gate_commit_per_file(self):
        # Row 316: the section 2 check today wants the last subject to be exactly `test(gate): <slice id>`.
        line_in(self, skill_section_2(self), r"test\(gate\): <slice id>[^`]*<path>",
                label="section 2 accepts gate commit subjects `test(gate): <slice id>` followed by a path, one commit per file")


class GatedBuildSkillScope(unittest.TestCase):
    def test_the_builder_says_it_never_runs_the_gated_build_skill(self):
        # Row 320: the builder names the skill where it applies
        line_in(self, builder(self), r"laravel-gated-build", r"section 8", r"\b(never|not)\b",
                label="the builder never runs laravel-gated-build: it is that skill's section 8 fallback and follows its own agent file")

    def test_the_skill_is_for_the_main_session_only(self):
        # Row 320
        self.assertRegex(when_to_use(self), r"(?i)main session",
                         "laravel-gated-build's when_to_use says it is for the main session only")


class CallerForbidsAgents(unittest.TestCase):
    def test_the_builder_reports_the_checker_not_run_when_the_caller_forbids_agents(self):
        # Row 321
        line = line_in(self, section(builder(self), "Checker gate"), r"Checker: not run \(caller forbids agents\)",
                       label="Checker: not run (caller forbids agents)")
        self.assertRegex(line, r"(?i)(caller|orchestrator)", "the line hands the review to the caller")
        self.assertRegex(line, r"(?i)(lens|review|checker)", "the line names what the caller runs")

    def test_the_orchestrator_runs_the_review_the_builder_could_not(self):
        # Row 321
        line_in(self, skill(self), r"caller forbids agents", r"laravel-review-checker",
                label="when the builder reports `Checker: not run (caller forbids agents)`, the main session starts laravel-review-checker")


class CompiledViews(unittest.TestCase):
    def test_revert_to_prove_clears_compiled_views_before_each_run(self):
        # Row 322
        line_in(self, builder_rules_section(self, "Revert-to-prove"), r"view:clear", r"Blade", r"\b(each|every)\b",
                label="when Blade components are involved, clear compiled views (view:clear) before each proof run")


class RegisterTimeConfigReads(unittest.TestCase):
    def test_the_checker_greps_for_config_reads_in_register(self):
        # Rows 324 and 328, checker half
        line_in(self, agent(self, "laravel-review-checker"), r"grep", r"register", r"config\(",
                label="the checker greps for config( reads inside register() or packageRegistered()")


if __name__ == "__main__":
    unittest.main()
