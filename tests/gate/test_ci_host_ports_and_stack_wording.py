"""docs/profile.md on the CI workflow's separate host-port variables, and README's reason for retargeting a stack.

R28, AC35 extended (gaps row 365): each service's `ports:` entry reads its own variable (`CI_DB_HOST_PORT`,
`CI_REDIS_HOST_PORT`), apart from the `CI_DB_PORT` and `CI_REDIS_PORT` the `composer test` step connects to, and
docs/profile.md explains both runner kinds: act on the host network sets the host-port and the step-port variables
together; a runner on a private network that still publishes `ports:` moves only the host port and points the hosts at
the service containers, leaving the step-port variables unset.

R30, AC40: README's "Why" for the retarget-first stack recipe states what was observed (deleting the merged head
branch closed the next pull request) and that the recipe is safe either way, never that GitHub documents retargeting.

A rule counts only when one paragraph or bullet (one line of the file) carries it by its operative words.
Contract: tests/S12e/CONTRACT.md, sections 2 and 4.

Run: python3 -m unittest discover -s tests/gate -p 'test_ci_host_ports_and_stack_wording.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, line_in, read  # noqa: E402

PROFILE_DOCS = REPO / "docs/profile.md"
README = REPO / "README.md"

GITHUB_DOCUMENTS_RETARGETING = re.compile(
    r"\bGitHub\b.*\b(documents|documented|docs say|docs state|docs describe)\b.*\bretarget", re.I)


class HostPortVariables(unittest.TestCase):
    """R28, AC35 (row 365): the host-port variables and the two runner kinds in docs/profile.md."""

    def test_the_ports_entries_read_their_own_variables(self):
        line_in(self, read(PROFILE_DOCS), r"\bports\b", r"CI_DB_HOST_PORT", r"CI_REDIS_HOST_PORT",
                label="docs/profile.md: each service's ports entry reads CI_DB_HOST_PORT or CI_REDIS_HOST_PORT, apart from the step's ports")

    def test_act_on_the_host_network_sets_the_host_and_step_ports_together(self):
        line_in(self, read(PROFILE_DOCS), r"\bact\b", r"host network", r"--var CI_DB_HOST_PORT=\d+",
                r"--var CI_DB_PORT=\d+",
                label="docs/profile.md: act on the host network moves a colliding port with --var CI_DB_HOST_PORT=<n> and --var CI_DB_PORT=<n> together")

    def test_a_private_network_runner_moves_only_the_host_port(self):
        line_in(self, read(PROFILE_DOCS), r"private network", r"CI_DB_HOST_PORT", r"\bCI_DB_HOST\b", r"CI_DB_PORT",
                r"unset",
                label="docs/profile.md: a runner on a private network that publishes ports sets CI_DB_HOST_PORT and CI_DB_HOST, and leaves CI_DB_PORT unset")


class StackRetargetReason(unittest.TestCase):
    """R30, AC40: README's reason for retargeting states the observation, not a claim about GitHub's docs."""

    def test_no_line_asserts_that_github_documents_retargeting(self):
        hits = [line for line in read(README).splitlines() if GITHUB_DOCUMENTS_RETARGETING.search(line)]
        self.assertEqual([], hits, "README.md asserts as fact that GitHub documents retargeting")

    def test_the_reason_states_the_observation_and_that_the_recipe_is_safe_either_way(self):
        line_in(self, read(README), r"(observ|\bsaw\b|\bseen\b)", r"delet", r"clos", r"retarget", r"\bsafe\b",
                r"either way",
                label="README.md: we observed deleting the merged head branch close the next PR; retargeting first is safe either way")


if __name__ == "__main__":
    unittest.main()
