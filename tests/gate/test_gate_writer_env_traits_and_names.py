"""Gate writer rules from a package's first gate: environment criteria, missing traits, PHPStan on its own files, the
secret scan per path, workbench fixtures and the names it chooses on a greenfield API.

Requirement R15 (agent rules). Gaps rows 312, 313, 314 (agent half), 315, 317 and 318.
Contract: tests/S12c/CONTRACT.md, section 2.

A rule counts only when one paragraph or bullet of the agent's own file carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_env_traits_and_names.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


def writer(test: unittest.TestCase) -> str:
    return agent(test, "laravel-gate-writer")


def handback_block(test: unittest.TestCase) -> str:
    m = re.search(r"^## Hand-back\s*\n.*?```\n(.*?)```", writer(test), re.S | re.M)
    test.assertTrue(m, "laravel-gate-writer.md has no fenced block under ## Hand-back")
    return m.group(1)


class EnvironmentCriteria(unittest.TestCase):
    def test_a_criterion_about_the_environment_runs_in_a_fresh_application_restored_in_finally(self):
        # Row 312
        line = line_in(self, writer(self), r"fresh app", r"finally", r"\benv", r"restor",
                       label="a criterion about environment values sets them for the act only, in a fresh application, restored in finally")
        self.assertRegex(line, r"(?i)testing", "the line points at the helper and its restore list in the testing reference")


class MissingTraits(unittest.TestCase):
    def test_a_double_that_uses_a_missing_trait_is_guarded_by_trait_exists_or_a_separate_file(self):
        # Row 313
        line = line_in(self, writer(self), r"trait_exists", r"separate (test )?file", r"fatal",
                       label="a double using a trait the slice adds is guarded by trait_exists or kept in a separate file: a missing trait is a fatal")
        self.assertRegex(line, r"(?i)(whole run|the run|every test|all tests)",
                         "the line says why: a missing trait stops the whole run, not one test")


class PhpstanOnOwnFiles(unittest.TestCase):
    def test_the_writer_runs_phpstan_on_its_own_test_files(self):
        # Row 314, agent half
        line_in(self, writer(self), r"phpstan", r"your (test |gate )?files", r"stub", r"missing",
                label="run PHPStan on your own test files with a passability stub in place; only missing-symbol errors may remain")

    def test_tests_avoid_this_unless_the_pest_phpstan_plugin_is_required(self):
        # Row 314, agent half
        line_in(self, writer(self), r"\$this", r"pestphp/pest-plugin-phpstan",
                label="write tests without $this when the project does not require pestphp/pest-plugin-phpstan")


class SecretScanPerPath(unittest.TestCase):
    def test_gitleaks_dir_is_named_with_one_path_per_call(self):
        # Row 315
        lines = [l for l in writer(self).splitlines() if re.search(r"gitleaks dir", l)]
        self.assertTrue(lines, "laravel-gate-writer.md no longer names `gitleaks dir`")
        for line in lines:
            self.assertNotRegex(line, r"gitleaks dir[^`]*<(your )?(test )?files>",
                                "`gitleaks dir` takes one path: a placeholder for several files scans the working directory instead")
        self.assertTrue(any(re.search(r"(?i)(one path|per path|per file|each file|for f in)", l) for l in lines),
                        "a line naming `gitleaks dir` says one path per call")


class WorkbenchFixtures(unittest.TestCase):
    def test_a_fixture_a_criterion_places_in_workbench_goes_under_tests_support_with_a_note(self):
        # Row 317
        line_in(self, writer(self), r"workbench/", r"tests/Support/", r"(note|Constraints:)",
                label="a fixture a criterion places in workbench/ goes under tests/Support/, with a note in the hand-back")


class GreenfieldNames(unittest.TestCase):
    def test_a_greenfield_api_slice_starts_its_contract_with_an_api_sketch(self):
        # Row 318
        line_in(self, writer(self), r"API sketch", r"(greenfield|public API)", r"(top|first|start)", r"contract",
                label="for a greenfield API slice, list the public names you lock as an API sketch at the top of your contract")

    def test_the_handback_has_a_names_chosen_line(self):
        # Row 318
        self.assertRegex(handback_block(self), r"(?m)^Names chosen: ",
                         "the hand-back template has a `Names chosen:` line")


if __name__ == "__main__":
    unittest.main()
