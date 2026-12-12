"""Gate writer rules from a package's gate and build rounds: no probe copy is left where a project-wide Pint or PHPStan
run scans it (R134: the worktree is forbidden, and the formatter runs on the gate files only); a "does not claim route name X" criterion
registers the competing route after the package and counts the routes named X, plus a case with no competing route;
an HTTP status expectation that a missing class can turn into a 500 prints the request's exception; and an endpoint
whose input becomes typed action arguments gets one wrong-type case per field, when the criteria say what happens.

Requirement R50 (AC92 to AC95). Gaps rows 402, 404, 406, 410 and 412.
Contract: tests/S12k/CONTRACT.md, section 5.
Amended by R134 (tests/S12aa/CONTRACT.md, Round 2): the scratch-worktree removal rule is replaced by its negative form.

A rule counts only when one paragraph or bullet of agents/laravel-gate-writer.md carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_worktree_runs_name_claims_status_and_wrong_types.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


def gate_writer(test: unittest.TestCase) -> str:
    return agent(test, "laravel-gate-writer")


class NoProbeCopyForAProjectWideRunToScan(unittest.TestCase):
    """R50, AC92 (row 402); R134: no scratch worktree exists for a project-wide run to scan."""

    def test_no_scratch_worktree_is_left_for_a_project_wide_run_because_the_formatter_runs_on_the_gate_files_only(self):
        text = gate_writer(self)
        line = line_in(self, text, r"\bnever\b", r"project-wide", r"\bpint\b", r"your own test files",
                       label="the formatter runs on the gate writer's own test files only, never a bare or "
                             "project-wide run")
        self.assertRegex(line, r"(?i)\bproject-wide\b[^.;]*\bpint\b|\bpint\b[^.;]*\bproject-wide\b",
                         "Pint is the run that would scan stray files")
        offenders = [line.strip()[:100] for line in text.splitlines()
                     if re.search(r"worktree", line, re.I) and re.search(r"project-wide", line, re.I)]
        self.assertEqual([], offenders, "a line still ties a worktree to a project-wide run")


class RouteNameClaimCases(unittest.TestCase):
    """R50, AC93 (rows 404, 406): the competitor after the package, a count, and a case with no competitor."""

    def test_a_does_not_claim_name_criterion_registers_the_competitor_after_the_package_and_counts(self):
        line = line_in(self, gate_writer(self), r"\bname\b", r"getByName\(", r"\b(claim|claims|take|takes)\b",
                       label="a 'does not claim name X' criterion registers the competing route after the package "
                             "(the first route of a name wins), counts the routes named X, and adds a case with no "
                             "competing route where getByName(X) is null")
        self.assertRegex(line, r"(?i)\bafter\b", "the competing route is registered after the package, as at boot")
        self.assertRegex(line, r"(?i)(\bcount|route:list)", "the routes named X are counted")
        self.assertRegex(line, r"\bnull\b", "with no competing route, getByName(X) is null")


class StatusExpectationsPrintTheException(unittest.TestCase):
    """R50, AC94 (row 410): a 500 from a missing class prints the request's exception, not only the status."""

    def test_a_status_expectation_prints_the_exception_behind_a_500(self):
        line = line_in(self, gate_writer(self), r"\b500\b", r"\bexception", r"\bstatus\b",
                       label="an HTTP status expectation that a missing class can turn into a 500 prints the "
                             "request's exception (assertStatus() or the exception message as the failure message)")
        self.assertRegex(line, r"(assertStatus\(|assertOk\()", "the response's own status assertion appends it")
        self.assertRegex(line, r"(?i)\bmessage\b", "or the exception message is the failure message")
        self.assertRegex(line, r"(?i)missing class", "the 500 comes from a class the slice has not added yet")


class WrongTypeCasesPerField(unittest.TestCase):
    """R50, AC95 (row 412): typed action arguments get one wrong-type case per field, as the criteria rule it."""

    def test_an_endpoint_with_typed_action_arguments_gets_one_wrong_type_case_per_field(self):
        line = line_in(self, gate_writer(self), r"wrong[- ]type", r"\bfields?\b", r"\btyped\b",
                       label="an endpoint whose input becomes typed action arguments gets one wrong-type case per "
                             "field (an array where a string is expected); with no ruling in the criteria, ask")
        self.assertRegex(line, r"(?i)\barray\b", "the wrong type is an array")
        self.assertRegex(line, r"(?i)\bstring\b", "where a string is expected")
        self.assertRegex(line, r"(?i)\b(ask|question|stop)\b", "what happens is the criteria's to say, not chosen")


if __name__ == "__main__":
    unittest.main()
