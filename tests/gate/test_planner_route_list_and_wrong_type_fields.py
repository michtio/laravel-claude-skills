"""Planner rules from a package's build rounds: a plan gate that lists a package's routes runs `route:list --json`,
since the text form fails in a Testbench package without an App namespace; and an API sketch that turns request input
into typed action arguments states what the endpoint does with a field of the wrong type.

Requirement R51 (AC96, AC97). Gaps rows 405 and 412.
Contract: tests/S12k/CONTRACT.md, section 6.

A rule counts only when one paragraph or bullet of agents/laravel-planner.md carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_planner_route_list_and_wrong_type_fields.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


def planner(test: unittest.TestCase) -> str:
    return agent(test, "laravel-planner")


class RouteListGatesInAPackage(unittest.TestCase):
    """R51, AC96 (row 405): a package's route:list gate runs with --json."""

    def test_a_packages_route_list_gate_runs_with_json(self):
        line = line_in(self, planner(self), r"route:list", r"--json",
                       label="a package plan's route:list gate runs route:list --json: the text form fails without "
                             "an App namespace")
        self.assertRegex(line, r"(?i)\b(package|testbench)\b", "it is a package (Testbench) rule")
        self.assertRegex(line, r"(?i)\bnamespace\b", "the text form needs an App namespace")


class WrongTypeFieldsInTheApiSketch(unittest.TestCase):
    """R51, AC97 (row 412): the API sketch states what the endpoint does with a field of the wrong type."""

    def test_the_api_sketch_states_what_an_endpoint_does_with_a_wrong_type_field(self):
        line = line_in(self, planner(self), r"API sketch", r"\btyped\b", r"wrong[- ]type",
                       label="an API sketch that turns request input into typed action arguments states what the "
                             "endpoint does with a field of the wrong type")
        self.assertRegex(line, r"(?i)\bfields?\b", "per field")
        self.assertRegex(line, r"(?i)\b(endpoint|route)\b", "of the endpoint")
        self.assertRegex(line, r"(?i)\b(refus|422|drop|missing)", "refused or dropped, a choice the plan names")


if __name__ == "__main__":
    unittest.main()
