"""docs/profile.md on running the setup-owned workflow locally with act, beyond the gate's lines: act loads the
project's .env into the job containers by default (real secrets), service names resolve only in container jobs, and
the Path repositories section the setup's advisory points at exists. Requirements R28 and R29.

Run: python3 -m unittest discover -s tests/gate -p 'test_local_ci_docs.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, line_in, read  # noqa: E402

PROFILE_DOCS = REPO / "docs/profile.md"


class ActRunsLocally(unittest.TestCase):
    def test_act_loading_the_env_file_is_a_secret_risk_with_a_safe_alternative(self):
        line_in(self, read(PROFILE_DOCS), r"\bact\b", r"(?<![\w-])\.env\b", r"secret", r"--env-file /dev/null",
                label="docs/profile.md: act loads .env into the job containers by default, so a local run can carry real secrets; use --env-file /dev/null or a CI-only file")

    def test_service_names_resolve_only_in_container_jobs(self):
        line_in(self, read(PROFILE_DOCS), r"\bact\b", r"container job", r"resolve", r"127\.0\.0\.1",
                label="docs/profile.md: under act a service name resolves only in a container job, so the workflow reaches its services on 127.0.0.1")


class PathRepositoriesSection(unittest.TestCase):
    def test_the_section_the_advisory_names_exists(self):
        self.assertRegex(read(PROFILE_DOCS), re.compile(r"^#{2,3} Path repositories\s*$", re.M),
                         "docs/profile.md has no Path repositories heading for the setup's advisory to point at")


if __name__ == "__main__":
    unittest.main()
