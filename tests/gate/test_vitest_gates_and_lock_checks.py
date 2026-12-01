"""Front-end gates in the agents: Vitest gate tests for `resources/js/**`, and lock checks and revert-to-prove that
cover Vitest gate files the same as Pest ones.

A field build of an Inertia and Vue app found that the gate writer wrote Pest only, so a front-end slice had no
locked gate on its components, and nothing told the builder or the reviewers that a `*.spec.ts` file is a gate file
like a `*Test.php` one.

Requirements R89 (AC194) and R90 (AC195).
Contract: tests/S12s/CONTRACT.md.

Each rule counts when ONE line carries it by its operative words, as in the earlier agent gates:
- gate writer rules: a line of agents/laravel-gate-writer.md;
- builder rules: a line of agents/laravel-builder.md or of the reference it loads on demand
  (resources/boost/skills/laravel-gated-build/references/builder-procedures.md), through the shared helper;
- reviewer rules: a line of the reviewer's own agent file.

The behavioral cases run the lock check the builder's text gives (its two `git diff --quiet <gate commit> ...`
command forms, one literal pathspec per gate file taken from `git show --name-status --no-renames`) in a temporary git
repository, never in this checkout. Standard library only, plus git.

Startup bytes are counted as scripts/agent_budget.py counts them (the earlier budget gates' own counter is imported,
never copied).

Run: python3 -m unittest discover -s tests/gate -p 'test_vitest_gates_and_lock_checks.py'
"""
from __future__ import annotations

import re
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from builder_procedures import builder_rules  # noqa: E402
from outside_builder_support import git  # noqa: E402
from skill_content import REPO, agent, line_in  # noqa: E402
from test_builder_on_demand_procedures import STARTUP_LIMIT as BUILDER_STARTUP_LIMIT  # noqa: E402
from test_builder_startup_headroom import OTHER_HEADROOM as OTHER_AGENT_HEADROOM  # noqa: E402
from test_builder_startup_headroom import budget_module, startup  # noqa: E402

# The words that say a Vitest file is covered "the same as" a Pest one: any of these in the line that names both.
VITEST_SAME = r"\b(same|alike|like|as well as|too|equally)\b"

LOCK_COMMITTED = "git diff --quiet <gate commit> HEAD -- <gate files>"
LOCK_TREE = "git diff --quiet <gate commit> -- <gate files>"

PEST_GATE_FILE = "tests/Feature/GreetingTest.php"
VITEST_COMPONENT_FILE = "resources/js/components/Greeting.spec.ts"
VITEST_LIBRARY_FILE = "resources/js/lib/format.test.ts"


def writer(test: unittest.TestCase) -> str:
    return agent(test, "laravel-gate-writer")


class GateWriterWritesVitestForFrontEndLayers(unittest.TestCase):
    """R89, AC194: the gate writer's rules for a slice whose layers include `resources/js/**`."""

    def test_a_front_end_slice_gets_vitest_tests_with_vue_test_utils_for_components(self):
        line = line_in(self, writer(self), r"resources/js", r"\bVitest\b",
                       label="a slice whose layers include resources/js/** has its gate written as Vitest tests "
                             "(with @vue/test-utils for Vue components)")
        self.assertIn("@vue/test-utils", line, "Vue components are tested with @vue/test-utils")
        self.assertRegex(line, r"\bVue\b", "the Vue components")

    def test_each_vitest_test_is_run_red_for_the_right_reason_through_the_runner(self):
        line = line_in(self, writer(self), r"\bVitest\b", r"red for the right reason",
                       label="each Vitest test is run red for the right reason through the runner")
        self.assertRegex(line, r"(?i)\brunner\b", "the run goes through the runner")

    def test_the_vitest_tests_are_committed_alone_as_the_gate_commit(self):
        line = line_in(self, writer(self), r"\bVitest\b", r"\bgate commit\b", r"\balone\b",
                       label="the Vitest tests are committed alone as the gate commit")
        self.assertRegex(line, r"(?i)\bcommit(ted)?\b[^.;]{0,60}\balone\b|\balone\b[^.;]{0,60}\bgate commit\b",
                         "committed alone as the gate commit")

    def test_a_slice_spanning_back_end_and_front_end_gets_pest_and_vitest_in_one_gate_commit(self):
        line = line_in(self, writer(self), r"\bPest\b", r"\bVitest\b", r"back[- ]?end", r"front[- ]?end",
                       label="a slice spanning back end and front end gets Pest and Vitest tests in one gate commit")
        self.assertRegex(line, r"(?i)\bone gate commit\b", "one gate commit holds both")


class LockChecksCoverVitestGateFiles(unittest.TestCase):
    """R90, AC195: the builder's lock check and revert-to-prove, and both reviewers' lock checks."""

    def test_the_builders_lock_check_covers_vitest_gate_files_the_same_as_pest_ones(self):
        line_in(self, builder_rules(self), r"\bVitest\b", r"lock[- ]check", r"\bPest\b", VITEST_SAME,
                label="the builder's lock check covers Vitest gate files the same as Pest ones")

    def test_the_builders_revert_to_prove_covers_vitest_gate_files_the_same_as_pest_ones(self):
        line_in(self, builder_rules(self), r"\bVitest\b", r"\brevert", r"\bPest\b", VITEST_SAME,
                label="the builder's revert-to-prove covers Vitest gate files the same as Pest ones")

    def test_the_vitest_lock_rule_is_reachable_from_the_builders_agent_file(self):
        # The agent file stays at the edge of its startup budget: the rule may live in the on-demand reference, but
        # then the agent's pointer line must name Vitest as a trigger, or the builder never reads it for a front end.
        agent_text = agent(self, "laravel-builder")
        in_agent = [l for l in agent_text.splitlines() if re.search(r"\bVitest\b", l) and re.search(r"(?i)lock[- ]check", l)]
        if in_agent:
            return
        pointer = [l for l in agent_text.splitlines() if "builder-procedures.md" in l]
        self.assertTrue(pointer, "agents/laravel-builder.md never names builder-procedures.md")
        self.assertRegex(pointer[0], r"\bVitest\b",
                         "no line of the builder's agent file names Vitest in a lock check, and the line that points "
                         "at builder-procedures.md names no Vitest trigger, so the reference is never read for it")

    def test_the_reviewer_lock_checks_vitest_gate_files_the_same_as_pest_ones(self):
        line_in(self, agent(self, "laravel-reviewer"), r"\bVitest\b", r"lock[- ]check", r"\bPest\b", VITEST_SAME,
                label="laravel-reviewer: the lock check covers Vitest gate files the same as Pest ones")

    def test_the_deep_reviewer_lock_checks_vitest_gate_files_the_same_as_pest_ones(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), r"\bVitest\b", r"lock[- ]check", r"\bPest\b", VITEST_SAME,
                label="laravel-reviewer-deep: the lock check covers Vitest gate files the same as Pest ones")


def lock_check_template(test: unittest.TestCase, form: str) -> str:
    """The command form as the builder's rules give it; the rules must hold it verbatim."""
    text = builder_rules(test)
    test.assertIn(form, text, f"the builder's rules do not give the lock-check form `{form}`")
    return form


def run_lock_check(test: unittest.TestCase, repo: Path, gate_commit: str) -> dict:
    """The builder's procedure: the gate files come from `git show --name-status --no-renames --format=`, each lock
    form is written per file with a literal pathspec; returns {path: {form: (exit code, report line)}}."""
    forms = {"committed": lock_check_template(test, LOCK_COMMITTED), "tree": lock_check_template(test, LOCK_TREE)}
    listing = git(repo, "show", "--name-status", "--no-renames", "--format=", gate_commit).stdout
    paths = [line.split("\t")[-1] for line in listing.splitlines() if line.strip()]
    test.assertTrue(paths, "the gate commit holds no files")
    results: dict = {}
    for path in paths:
        for name, template in forms.items():
            command = template.replace("<gate commit>", gate_commit).replace("<gate files>", f":(literal){path}")
            proc = git(repo, *shlex.split(command)[1:], check_rc=False)
            results.setdefault(path, {})[name] = (proc.returncode, f"Lock check: `{command}` -> {proc.returncode}")
    return results


def make_gate_repo(root: Path) -> str:
    """A repository whose gate commit holds one Pest file and two Vitest files; returns the gate commit."""
    git(root, "init", "-q")
    for path, body in ((PEST_GATE_FILE, "<?php\nit('greets', fn () => expect(1)->toBe(1));\n"),
                       (VITEST_COMPONENT_FILE, "import { it, expect } from 'vitest'\nit('greets', () => expect(1).toBe(1))\n"),
                       (VITEST_LIBRARY_FILE, "import { it, expect } from 'vitest'\nit('formats', () => expect(1).toBe(1))\n")):
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "test(gate): S1")
    return git(root, "rev-parse", "HEAD").stdout.strip()


class LockCheckProcedureFailsOnAnEditedVitestFile(unittest.TestCase):
    """R90, AC195: a gate commit with a Vitest file and a later commit editing it; the lock check fails naming the file.

    The command forms and the way gate files are listed are existing behavior; the cases are red until the builder's
    rules also say the check covers Vitest files (the same precondition as the builder's lock-check rule above)."""

    def precondition(self):
        line_in(self, builder_rules(self), r"\bVitest\b", r"lock[- ]check", r"\bPest\b", VITEST_SAME,
                label="the builder's lock check covers Vitest gate files the same as Pest ones")

    def test_a_later_commit_that_edits_a_vitest_file_fails_the_lock_check_naming_that_file(self):
        self.precondition()
        for edited in (VITEST_COMPONENT_FILE, VITEST_LIBRARY_FILE):
            with self.subTest(edited=edited), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                gate = make_gate_repo(root)
                (root / edited).write_text("import { it } from 'vitest'\nit.skip('greets', () => {})\n", encoding="utf-8")
                git(root, "commit", "-q", "-am", "weaken the front-end test")

                results = run_lock_check(self, root, gate)

                self.assertEqual({p: (r["committed"][0], r["tree"][0]) for p, r in results.items()},
                                 {path: (1, 1) if path == edited else (0, 0)
                                  for path in (PEST_GATE_FILE, VITEST_COMPONENT_FILE, VITEST_LIBRARY_FILE)},
                                 f"only the edited Vitest file fails both forms; the others stay untouched (0)")
                for name, (code, report) in results[edited].items():
                    self.assertEqual(code, 1, f"the {name} form exits 1 for {edited}")
                    self.assertIn(edited, report, f"the {name} lock-check line names {edited}")

    def test_an_uncommitted_edit_to_a_vitest_file_fails_the_working_tree_form_naming_that_file(self):
        self.precondition()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gate = make_gate_repo(root)
            (root / VITEST_COMPONENT_FILE).write_text("it.todo('greets')\n", encoding="utf-8")

            results = run_lock_check(self, root, gate)

            code, report = results[VITEST_COMPONENT_FILE]["tree"]
            self.assertEqual(code, 1, "the working-tree form exits 1 for the edited Vitest file")
            self.assertIn(VITEST_COMPONENT_FILE, report, "the line names the file")
            self.assertEqual(results[VITEST_COMPONENT_FILE]["committed"][0], 0, "no commit touched it yet")
            self.assertEqual(results[VITEST_LIBRARY_FILE]["tree"][0], 0, "the untouched Vitest file stays 0")


class StartupBudgetsHold(unittest.TestCase):
    """The plan's verification gate: the builder and the gate writer keep their startup budgets after the new text.

    Green by design today (the budgets are the earlier gates' own limits); they stay green only when the builder's new
    text goes into the on-demand reference and the gate writer's stays inside its 1 KB headroom."""

    def test_the_builder_startup_stays_within_the_limit_the_earlier_budget_gate_pins(self):
        total, budget = startup(budget_module(), REPO / "agents/laravel-builder.md")
        self.assertLessEqual(total, BUILDER_STARTUP_LIMIT,
                             f"builder startup is {total} bytes; at most {BUILDER_STARTUP_LIMIT}")
        self.assertLessEqual(total, budget - 3 * 1024, f"builder startup is {total} of {budget} bytes")

    def test_the_gate_writer_startup_keeps_a_kilobyte_free_under_the_budget(self):
        total, budget = startup(budget_module(), REPO / "agents/laravel-gate-writer.md")
        self.assertLessEqual(total, budget - OTHER_AGENT_HEADROOM,
                             f"gate writer startup is {total} of {budget} bytes, {budget - total} free; "
                             f"at least {OTHER_AGENT_HEADROOM} must stay free")


if __name__ == "__main__":
    unittest.main()
