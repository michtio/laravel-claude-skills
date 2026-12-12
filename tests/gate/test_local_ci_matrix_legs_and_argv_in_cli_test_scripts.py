"""A matrix runs one leg at a time on a local runner when its services bind host ports, and a CLI script under tests/ reads
`$argv[1] ?? ''` once.

R137 and R138 (AC249), rows 596 and 597 of internal-docs/skills-gaps.md. Contract: tests/S12aa/CONTRACT.md.

Reading (each rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words; the
wording around them is the builder's; all matching is case-insensitive):
- The ci-local docs are the `### Local runs with act` section of docs/profile.md; the gated-build docs are every Markdown
  file of `resources/boost/skills/laravel-gated-build/` plus docs/outside-builders.md. Each set holds three lines:
  - one `act --matrix`, `leg`, `one`, `services` and `ports`: a workflow whose services bind host ports runs one matrix leg
    at a time locally (`act --matrix <key>:<value>` per leg);
  - one `--concurrent-jobs 1`, `matrix`, `not` and `serial...`: `--concurrent-jobs 1` does not serialise a matrix;
  - one `CI_`, `ports`, `move...`, `other`, `projects` and `hold...`: the `CI_*` port variables are moved off the ports other
    local projects hold.
- The testing pitfalls (laravel-pitfalls/references/testing.md, with its Gap line and, where internal-docs/ exists, a source
  line citing row 597 in `## testing` of internal-docs/pitfall-sources.md) hold two lines: one `$argv[1] ?? ''`, `tests/`,
  `variable`, `once`, `Larastan` and `PHP 8.5`; one `static analysis`, `every`, `PHP version`, `matrix` and `before` a
  merge.

Run: python3 -m unittest discover -s tests/gate -p 'test_local_ci_matrix_legs_and_argv_in_cli_test_scripts.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gated_build_docs import gated_build_docs  # noqa: E402
from skill_content import REPO, line_in, note, read  # noqa: E402

PROFILE_DOCS = REPO / "docs/profile.md"

ONE_LEG = (r"act --matrix", r"\bleg\b", r"\bone\b", r"\bservices?\b", r"\bports?\b")
CONCURRENT_JOBS = (r"--concurrent-jobs 1", r"\bmatrix\b", r"\bnot\b|n't", r"\bserial\w*")
PORT_VARIABLES = (r"\bCI_", r"\bports?\b", r"\bmov\w+", r"\bother\b", r"\bprojects?\b", r"\bhold\w*")
ONE_LEG_LABEL = ("a workflow whose services bind host ports runs one matrix leg at a time locally "
                 "(`act --matrix <key>:<value>` per leg)")
CONCURRENT_LABEL = "`--concurrent-jobs 1` does not serialise a matrix"
PORT_VARIABLES_LABEL = "the `CI_*` port variables are moved off the ports other local projects hold"


def local_runs_section() -> str:
    """The `### Local runs with act` section of docs/profile.md, up to the next heading of level 2 or 3."""
    found = re.search(r"^### Local runs with act[^\n]*\n(.*?)(?=^#{2,3} |\Z)", read(PROFILE_DOCS), re.S | re.M)
    return found.group(1) if found else ""


class TheLocalRunDocsGiveOneMatrixLegAtATime(unittest.TestCase):
    """R137, AC249 (row 596): docs/profile.md, `Local runs with act`."""

    def setUp(self):
        self.section = local_runs_section()
        self.assertTrue(self.section.strip(), "docs/profile.md has no `### Local runs with act` section")

    def test_a_workflow_with_host_bound_services_runs_one_matrix_leg_at_a_time(self):
        line_in(self, self.section, *ONE_LEG, label=ONE_LEG_LABEL)

    def test_concurrent_jobs_one_does_not_serialise_a_matrix(self):
        line_in(self, self.section, *CONCURRENT_JOBS, label=CONCURRENT_LABEL)

    def test_the_ci_port_variables_move_off_the_ports_other_local_projects_hold(self):
        line_in(self, self.section, *PORT_VARIABLES, label=PORT_VARIABLES_LABEL)


class TheGatedBuildDocsGiveOneMatrixLegAtATime(unittest.TestCase):
    """R137, AC249 (row 596): the gated-build docs."""

    def test_a_workflow_with_host_bound_services_runs_one_matrix_leg_at_a_time(self):
        line_in(self, gated_build_docs(self), *ONE_LEG, label=ONE_LEG_LABEL)

    def test_concurrent_jobs_one_does_not_serialise_a_matrix(self):
        line_in(self, gated_build_docs(self), *CONCURRENT_JOBS, label=CONCURRENT_LABEL)

    def test_the_ci_port_variables_move_off_the_ports_other_local_projects_hold(self):
        line_in(self, gated_build_docs(self), *PORT_VARIABLES, label=PORT_VARIABLES_LABEL)


class TheTestingPitfallsCoverCliScriptsUnderTests(unittest.TestCase):
    """R138, AC249 (row 597): laravel-pitfalls/references/testing.md."""

    def test_a_cli_script_under_tests_reads_argv_one_once_into_a_variable_because_larastan_on_php_8_5_flags_a_bare_argv(self):
        note(self, r"\$argv\[1\] \?\? ''", r"\btests/", r"\bvariable\b", r"\bonce\b", r"\bLarastan\b", r"PHP 8\.5", row=597,
             label="a CLI script under tests/ that static analysis covers reads `$argv[1] ?? ''` once into a variable: "
                   "Larastan on PHP 8.5 reports a bare `$argv` as possibly undefined")

    def test_static_analysis_runs_on_every_php_version_of_the_matrix_before_a_merge(self):
        note(self, r"\bstatic analysis\b", r"\bevery\b", r"\bPHP versions?\b", r"\bmatrix\b", r"\bbefore\b[^.]{0,30}\bmerge",
             row=597,
             label="static analysis runs on every PHP version of the matrix before a merge")


if __name__ == "__main__":
    unittest.main()
