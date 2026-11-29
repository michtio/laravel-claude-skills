"""Pitfalls from a package's engine matrix: per-engine PHPUnit configurations (`-c phpunit.pgsql.xml`), copied from a
setup-owned phpunit.xml.dist with the connection swapped, drift from the dist when the setup adds or changes a pin,
so the matrix needs a drift test against the dist; and a racer child process inherits the process environment,
which a forced `<env>` pin's putenv() changes and a `<server>` pin never reaches, so each racer gets the parent's
resolved database connection handed to it.

Requirement R47 (AC83, AC84); R1 and R2 for the items (a Gap line, a source row). Gaps rows 399 and 401.
Contract: tests/S12k/CONTRACT.md, section 2.

Each item counts when one paragraph or bullet of a laravel-pitfalls reference carries it by its operative words (the
first such line over the references in file order, testing.md included), the reference keeps its Gap line, and the
reference's section of the git-ignored internal-docs/pitfall-sources.md cites the row (checked where internal-docs/
exists).

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_engine_config_drift_and_racer_env.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import pitfall  # noqa: E402


class PerEngineConfigsDriftFromTheDist(unittest.TestCase):
    """R47, AC83 (row 399): per-engine configurations copied from the dist drift; a drift test pins them to it."""

    def test_per_engine_configurations_get_a_drift_test_against_the_dist(self):
        line = pitfall(self, 399, r"\bdrift", r"(per[ -]engine|each engine|engine)",
                       r"((?<![\w-])-c\b|phpunit\.\w+\.xml)",
                       label="per-engine PHPUnit configurations (-c) copied from the dist drift when the setup adds or "
                             "changes a pin; a drift test pins them to the dist")
        self.assertRegex(line, r"\.dist\b", "the configurations are copies of the setup-owned phpunit.xml.dist")
        self.assertRegex(line, r"(?i)\bsetup\b", "the setup owns the dist and adds or changes its pins")
        self.assertRegex(line, r"(?i)\btest\b", "a test guards the drift")
        self.assertRegex(line, r"(?i)\bpins?\b", "the drift test checks every pin of the dist is present")
        self.assertRegex(line, r"(?i)\b(suites?|source)\b", "and the same test suites and source")


class RacerChildrenInheritTheProcessEnvironment(unittest.TestCase):
    """R47, AC84 (row 401): a racer child inherits the process env, which a `<server>` pin never reaches."""

    def test_a_racer_child_gets_the_parents_resolved_connection_since_a_server_pin_never_reaches_it(self):
        line = pitfall(self, 401, r"\b(racers?|child process(es)?|children)\b", r"<server\b", r"\binherit",
                       label="a racer child process inherits the process environment, which a <server> pin never "
                             "reaches; hand each child the parent's resolved database connection")
        self.assertRegex(line, r"(?i)(putenv|forced `?<env)", "a forced <env> pin's putenv() does reach the child")
        self.assertRegex(line, r"(?i)\b(connection|database config)", "the database connection is what drifts")
        self.assertRegex(line, r"(?i)\b(pass|hand|give|write)s?\b.{0,80}\b(child|racer|JSON)",
                         "the parent passes its resolved config to each child explicitly")


if __name__ == "__main__":
    unittest.main()
