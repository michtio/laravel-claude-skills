"""Planner and orchestrator rules from two packages' S13, S14 and S21 rounds, and the local runner's `vars` note.

A plan gate `grep` that must find nothing could never do so: a locked test's own failure message named the forbidden
token. A slice that put a precondition on a call an earlier slice shipped broke eleven locked files, and the plan
block named none of them. A brief said to commit composer.json and composer.lock in a library that ignores the lock
file. Installed skills were never refreshed, and briefs saying "load X (if present)" hid it. A setup rerun changed the
workflow, and the local CI runner stopped on `${{ vars.NAME || literal }}`.

Requirements R81 (AC180, AC181), R82 (AC182 to AC184) and R85 (AC188). Gaps rows 462, 467, 468, 469 and 472.
Contract: tests/S12q/CONTRACT.md, section 4. The docs case lives here beside the other prose rules of the
slice; the setup's two behaviors (R83, R84) are Pest files under tests/Profile.

AC182 to AC184 count when the first matching line over laravel-gated-build's SKILL.md and its references (not
as-builder.md or builder-procedures.md, which are the builder's) carries the rule, in a reference SKILL.md names.

Run: python3 -m unittest discover -s tests/gate -p 'test_planner_orchestrator_absence_greps_callers_and_skill_refresh.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, SKILLS, agent, line_in, read  # noqa: E402

GATED = SKILLS / "laravel-gated-build"
SKILL = GATED / "SKILL.md"
BUILDER_PAGES = ("as-builder.md", "builder-procedures.md")
PROFILE_DOC = REPO / "docs/profile.md"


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


def planner_line(test: unittest.TestCase, *patterns: str, label: str) -> str:
    return line_in(test, agent(test, "laravel-planner"), *patterns, label=label)


class AbsenceGrepsAreScopedToTheCode(unittest.TestCase):
    """R81, AC180 (row 467): a plan grep that must find nothing is scoped to the code."""

    def test_a_grep_that_must_find_nothing_is_scoped_to_src_and_resources(self):
        line = planner_line(self, r"\bfinds? nothing\b",
                            label="a verification grep that must find nothing is scoped to src and resources, or "
                                  "excludes the slice's gate files, since a locked test's failure message names the "
                                  "forbidden token")
        self.assertIn("src", line, "the code directory")
        self.assertIn("resources", line, "the resources directory")
        self.assertRegex(line, r"(?i)\bgate files\b", "or exclude the slice's gate files")
        self.assertRegex(line, r"(?i)\bfailure message\b", "a locked test's failure message")


class PreconditionsListTheirCallers(unittest.TestCase):
    """R81, AC181 (row 472): a precondition on an earlier slice's call lists the callers' amendment before the gate."""

    def test_a_new_precondition_lists_the_locked_callers_and_their_amendment_before_the_gate(self):
        line = planner_line(self, r"\bprecondition\b", r"\bearlier slice\b",
                            label="when a slice adds a precondition to a call an earlier slice shipped, grep the "
                                  "locked tests for its callers and list the amendment and its helper in the slice "
                                  "block before the gate")
        self.assertRegex(line, r"(?i)\blocked tests?\b", "the locked tests")
        self.assertRegex(line, r"(?i)\bcallers?\b", "their callers")
        self.assertRegex(line, r"(?i)\bamendment\b", "the amendment")
        self.assertRegex(line, r"(?i)\bhelper\b", "and its helper")
        self.assertRegex(line, r"(?i)\bslice block\b", "listed in the slice block")
        self.assertRegex(line, r"(?i)\bbefore the gate\b", "before the gate")


class LibraryDependencyStepCommitsComposerJsonOnly(unittest.TestCase):
    """R82, AC182 (row 462): a library's dependency step commits composer.json only."""

    def test_a_dependency_step_in_a_library_never_force_adds_the_ignored_lock(self):
        line = orchestrator_line(self, r"\bdependency step\b", r"composer\.lock",
                                 label="a package's dependency step commits composer.json only (a library ignores "
                                       "composer.lock), never a force-added lock")
        self.assertIn("composer.json", line, "the file the step commits")
        self.assertRegex(line, r"(?i)\blibrary\b|\bpackage\b", "the condition: a library")
        self.assertRegex(line, r"(?i)\bignor", "it ignores the lock file")
        self.assertRegex(line, r"(?i)\bnever\b[^.;]{0,40}\bforce", "the refusal: never force-adding")


class InstalledSkillsAreCurrentBeforeEachBuild(unittest.TestCase):
    """R82, AC183 (row 469): the installed skills match the pack before each build, never "if present"."""

    def test_installed_skills_are_refreshed_and_checked_before_each_build(self):
        line = orchestrator_line(self, r"\binstalled skills\b", r"\bbuild\b",
                                 label="before each build the installed pack skills match the pack (update the pack, "
                                       "boost:update, then the setup's --check exits 0), never a brief line \"load X "
                                       "(if present)\"")
        self.assertIn("composer update", line, "update the pack first")
        self.assertIn("boost:update", line, "then Boost's own update")
        self.assertIn("--check", line, "then the setup's check")
        self.assertRegex(line, r"(?i)\bbefore each build\b", "before each build")
        self.assertRegex(line, r"(?i)\bif present\b", "the refusal: a brief line \"load X (if present)\"")


class SetupRerunsRunThroughTheLocalRunner(unittest.TestCase):
    """R82, AC184 (row 468): a setup rerun that changes the workflow is run through the local CI runner first."""

    def test_a_setup_rerun_that_changes_the_workflow_is_run_locally_before_the_commit(self):
        line = orchestrator_line(self, r"\bsetup rerun\b", r"\blocal (CI )?runner\b",
                                 label="a setup rerun that changes the workflow is run through the repository's local "
                                       "CI runner before it is committed")
        self.assertRegex(line, r"(?i)\bworkflow\b", "the workflow it changes")
        self.assertRegex(line, r"(?i)\bbefore (it is |the )?commit", "before the commit")


class LocalRunnersEvaluateTheVarsFallbackForm(unittest.TestCase):
    """R85, AC188 (row 468): docs/profile.md says what a local runner must evaluate."""

    def test_the_local_run_section_names_the_vars_or_literal_form_and_the_runners_gap(self):
        text = read(PROFILE_DOC)
        found = re.search(r"^### Local runs[^\n]*\n(.*?)(?=^#{1,3} |\Z)", text, re.S | re.M)
        self.assertIsNotNone(found, "docs/profile.md has no `### Local runs` section")
        line = line_in(self, found.group(1), r"\bvars\.", r"\|\|",
                       label="a local runner for the setup-owned workflow evaluates `${{ vars.NAME || <literal> }}` "
                             "with an unset variable read as empty (so the literal applies), as GitHub and act do; "
                             "a runner that stops on the expression has a gap of its own, the workflow is fine")
        self.assertRegex(line, r"(?i)\bunset\b[^.;]{0,60}\bempty\b", "an unset variable is read as empty")
        self.assertRegex(line, r"(?i)\bliteral\b", "so the literal applies")
        self.assertRegex(line, r"\bact\b", "act does")
        self.assertRegex(line, r"GitHub", "GitHub does")
        self.assertRegex(line, r"(?i)\bgap\b", "a runner that stops is the runner's gap")
        self.assertRegex(line, r"(?i)\brunner'?s gap\b|\bgap\b[^.;]{0,30}\brunner\b|\brunner\b[^.;]{0,60}\bgap\b",
                         "the gap is the runner's, not the workflow's")


if __name__ == "__main__":
    unittest.main()
