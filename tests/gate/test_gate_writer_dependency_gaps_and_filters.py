"""Gate writer rules from a package's second gate: a criterion the dependency's contract cannot deliver, the trailing-newline
row under TrimStrings, word filters that cross files, a throwaway implementation as the passability probe of an HTTP
slice, status codes and response keys in the API sketch, the Larastan bootstrap error, and every AC a gate line claims.

Requirement R15 (agent rules). Gaps rows 333, 335, 336, 337, 338, 340 (the gate writer half) and 347 (the gate writer
half).
Contract: tests/S12d/CONTRACT.md, section 2.

A rule counts only when one paragraph or bullet of the agent's own file carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_dependency_gaps_and_filters.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


def writer(test: unittest.TestCase) -> str:
    return agent(test, "laravel-gate-writer")


class DependencyContract(unittest.TestCase):
    def test_a_criterion_the_dependency_contract_cannot_deliver_stops_the_writer(self):
        # Rows 333 and 341 (ruling): stop and raise, never a workaround in the tests
        line = line_in(self, writer(self), r"dependenc", r"contract", r"\bstops?\b", r"work(s)? ?around",
                       label="a criterion the dependency's public contract cannot deliver: stop and raise it, never work around it in the tests")
        self.assertRegex(line, r"(?i)\b(never|not|no)\b",
                         "the line forbids the workaround (never work around it in the tests)")
        self.assertRegex(line, r"(?i)\b(raise|report|Open|ask)",
                         "the line says the writer raises it (under Open, or to the caller)")


class TrailingNewlineUnderTrimStrings(unittest.TestCase):
    def test_the_trailing_newline_row_names_trimstrings(self):
        # Row 335: a value that reaches the check through HTTP is trimmed by the global TrimStrings middleware
        line_in(self, writer(self), r"trailing.newline", r"TrimStrings",
                label="the trailing-newline row breaks under TrimStrings for a value that arrives through HTTP")


class WordFiltersAcrossFiles(unittest.TestCase):
    def test_a_word_filter_only_when_the_plan_filters_cross_files(self):
        # Row 336 (ruling): word filters only when the plan's filters cross files, else --group or the file path
        line = line_in(self, writer(self), r"word filter", r"\b(cross(es)?|across|spans?)\b", r"--list-tests --filter",
                       label="a word filter only when the plan's filter crosses files, checked with --list-tests --filter=<word>")
        self.assertRegex(line, r"(?i)(--group|file path)", "otherwise the gate runs by --group or the file path")


class ThrowawayImplementation(unittest.TestCase):
    def test_a_throwaway_implementation_is_the_expected_passability_probe_of_an_http_slice(self):
        # Row 337 (ruling): allowed and expected, said plainly
        line_in(self, writer(self), r"throwaway implementation", r"HTTP", r"passab", r"expected",
                label="for an HTTP slice a throwaway implementation, under a backup, is the allowed and expected passability probe")


class ApiSketchResponses(unittest.TestCase):
    def test_the_api_sketch_lists_status_codes_and_response_keys(self):
        # Row 338 (ruling)
        line_in(self, writer(self), r"API sketch", r"status codes?", r"(response|JSON) keys?",
                label="the API sketch also lists status codes and response keys")


class LarastanBootstrapError(unittest.TestCase):
    def test_the_larastan_bootstrap_error_is_rechecked_with_one_debug_run(self):
        # Row 340: the gate writer runs PHPStan on its files and met the error twice
        line_in(self, writer(self), r"LARAVEL_VERSION", r"--debug",
                label="on Larastan's `Undefined constant LARAVEL_VERSION` bootstrap error, run PHPStan once with --debug (one process)")


class EveryClaimedAcHasATest(unittest.TestCase):
    def test_every_ac_the_gate_line_claims_has_a_tagged_test_before_the_hand_back(self):
        # Row 347 (ruling): the gate writer's self-check
        line_in(self, writer(self), r"gate line", r"\bACs?\b", r"\b(every|each)\b", r"(tagged|group)",
                label="every AC the plan's gate line claims has a test tagged with that AC (its Pest group)")


if __name__ == "__main__":
    unittest.main()
