"""The front-end testing reference carries the axe browser-runner recipe for DDEV and the `deferred` queue for a harness
that serves real requests.

R123 (AC228), rows 575, 576 and 578 of internal-docs/skills-gaps.md. Contract: tests/S12y/CONTRACT.md.

Each rule counts when ONE line (a paragraph, a bullet, a table row or a code line) of
resources/boost/skills/laravel-gated-build/references/front-end-testing.md carries it by its operative words:
- an axe run in a browser (Chromium) on DDEV;
- Chromium through `webimage_extra_packages` in a `.ddev/config.*.yaml` and one restart;
- Testbench pages served by `php -S` with a throwaway SQLite;
- a focus check whose mutation sets `outline: none`;
- the `deferred` queue when a dependency refuses `sync`.

Run: python3 -m unittest discover -s tests/gate -p 'test_front_end_axe_runner_recipe_and_deferred_queue.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import SKILLS, line_in, read  # noqa: E402

REFERENCE = SKILLS / "laravel-gated-build/references/front-end-testing.md"


def front_end_testing(test: unittest.TestCase) -> str:
    text = read(REFERENCE)
    test.assertTrue(text, "laravel-gated-build/references/front-end-testing.md is missing")
    return text


class TheAxeBrowserRunnerRecipe(unittest.TestCase):
    """R123, AC228 (rows 575 and 576)."""

    def test_an_axe_run_in_a_browser_on_ddev_is_named(self):
        line_in(self, front_end_testing(self), r"\baxe\b", r"\bbrowser\b", r"\bDDEV\b",
                label="the axe browser-runner recipe for DDEV")

    def test_chromium_comes_through_webimage_extra_packages_in_a_ddev_config_file_with_one_restart(self):
        line_in(self, front_end_testing(self), r"\bchromium\b", r"webimage_extra_packages", r"\.ddev/config\.\S*yaml",
                r"\brestart\b",
                label="Chromium through webimage_extra_packages in a .ddev/config.*.yaml and one restart")

    def test_testbench_pages_are_served_by_php_dash_s_with_a_throwaway_sqlite(self):
        line_in(self, front_end_testing(self), r"\bTestbench\b", r"php -S", r"\bsqlite\b", r"\bthrowaway\b",
                label="Testbench pages served on php -S with a throwaway SQLite")

    def test_the_focus_check_mutation_sets_outline_none(self):
        line_in(self, front_end_testing(self), r"\bfocus\b", r"\bmutat\w+", r"outline: ?none",
                label="a focus check whose mutation sets outline: none")


class TheDeferredQueueForAHarnessThatServesRealRequests(unittest.TestCase):
    """R123, AC228 (row 578)."""

    def test_a_harness_that_serves_real_requests_uses_the_deferred_queue_when_a_dependency_refuses_sync(self):
        line_in(self, front_end_testing(self), r"`?deferred`?", r"\bqueue\b", r"`?sync`?", r"\b(refuses?|rejects?)\b",
                r"\bdependenc\w+", r"\breal requests?\b|\bserves? (real )?requests?\b",
                label="a harness that serves real requests uses the deferred queue when a dependency refuses sync")


if __name__ == "__main__":
    unittest.main()
