"""Docs and skill text for local CI runs of the setup-owned workflow, sibling packages installed through a Composer
path repository, and merging a stacked pull request set.

Requirements R28 (AC35), R29 (AC37), R30 (AC38). Gaps rows 349, 350 and 351.
Contract: tests/S12e/CONTRACT.md, sections 2 to 4.

A rule counts only when one paragraph or bullet (one line of the file) carries it by its operative words. A pitfall in
laravel-pitfalls/references/environments.md also needs the reference's Gap line and its `## environments` section in
the git-ignored internal-docs/pitfall-sources.md citing the row (checked where internal-docs/ exists).

Run: python3 -m unittest discover -s tests/gate -p 'test_local_ci_path_repos_and_stacked_merges.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import GAP, PITFALL_REFS, REPO, assert_sourced, line_in, read  # noqa: E402

PROFILE_DOCS = REPO / "docs/profile.md"
README = REPO / "README.md"
ENVIRONMENTS = PITFALL_REFS / "environments.md"


def environments_item(test: unittest.TestCase, *patterns: str, label: str) -> str:
    """One line of environments.md carries the item; the reference keeps its Gap line and cites row 350."""
    text = read(ENVIRONMENTS)
    test.assertTrue(text, "environments.md is missing")
    line = line_in(test, text, *patterns, label=f"environments.md: {label}")
    test.assertRegex(text, GAP, "environments.md carries the item but no Gap: line (R1)")
    assert_sourced(test, ENVIRONMENTS, row=350)
    return line


class LocalCiRuns(unittest.TestCase):
    """R28, AC35 (row 349): docs/profile.md says how to run the setup-owned workflow on a local Docker runner."""

    def test_act_is_run_without_the_project_env_file(self):
        line_in(self, read(PROFILE_DOCS), r"\bact\b", r"--env-file", r"(?<![\w-])\.env\b",
                label="docs/profile.md: act reads the project's .env by default, so a local run passes its own --env-file")

    def test_a_local_run_moves_the_service_host_ports_through_variables(self):
        line_in(self, read(PROFILE_DOCS), r"--var\b", r"CI_DB_PORT", r"(collid|clash|already in use|host port)",
                label="docs/profile.md: --var CI_DB_PORT (and the other CI_*_PORT variables) moves a host port that collides locally")

    def test_a_runner_on_a_private_network_points_the_hosts_at_the_services(self):
        line_in(self, read(PROFILE_DOCS), r"CI_DB_HOST", r"CI_REDIS_HOST", r"network",
                label="docs/profile.md: a runner on a private network sets CI_DB_HOST and CI_REDIS_HOST to the service containers")

    def test_gitleaks_follows_the_runner_architecture(self):
        line_in(self, read(PROFILE_DOCS), r"gitleaks", r"arm64", r"uname",
                label="docs/profile.md: the workflow's gitleaks step picks the x64 or arm64 archive by uname -m")


class SiblingPathRepositories(unittest.TestCase):
    """R29, AC37 (row 350): the sibling-package recipe in the environments reference, and the CI limit in the docs."""

    def test_a_symlinked_path_repository_pins_its_version(self):
        environments_item(self, r"path repositor", r"symlink", r"versions", r"branch",
                          label="a symlinked path repository sets options.versions, because Composer takes the version from the sibling's checked-out branch")

    def test_ddev_mounts_the_sibling_read_only(self):
        environments_item(self, r"docker-compose\.", r"(:ro\b|read-only)", r"/var/www/",
                          label="DDEV mounts the sibling read-only through .ddev/docker-compose.<name>.yaml at /var/www/<dir>")

    def test_the_symlink_tests_the_siblings_working_tree(self):
        environments_item(self, r"symlink", r"uncommitted",
                          label="the symlink tests whatever the sibling checkout holds, uncommitted changes included")

    def test_ci_must_mount_the_sibling_or_install_it_another_way(self):
        environments_item(self, r"(\bCI\b|workflow)", r"path repositor", r"mount", r"same relative path",
                          label="CI cannot resolve the path repository unless the sibling is mounted at the same relative path")

    def test_the_docs_say_ci_composer_auth_does_not_cover_a_path_repository(self):
        line_in(self, read(PROFILE_DOCS), r"ci_composer_auth", r"path repositor",
                label="docs/profile.md: ci_composer_auth reaches VCS and Composer repositories, never a path repository")


class StackedPullRequests(unittest.TestCase):
    """R30, AC38 (row 351): merging a stack without GitHub closing the next pull request."""

    def test_a_stack_is_retargeted_before_merging_bottom_up(self):
        line_in(self, read(README), r"stack", r"gh pr edit", r"--base", r"bottom", r"--delete-branch",
                label="README.md: retarget every PR above the bottom one to the long-lived base (gh pr edit --base), then merge bottom-up with --delete-branch")

    def test_deleting_a_base_branch_closes_the_pull_request_on_it(self):
        line_in(self, read(README), r"stack", r"delet", r"clos",
                label="README.md: deleting the head branch of a merged PR closes the stacked PR based on it")

    def test_a_private_repository_without_rulesets_deletes_per_merge(self):
        line_in(self, read(README), r"auto-delete", r"ruleset", r"private", r"(each|per) merge",
                label="README.md: a private repository without rulesets keeps auto-delete off and deletes the head branch per merge")


if __name__ == "__main__":
    unittest.main()
