"""scripts/update-check.sh: the Composer lines follow `laravel.runner` from the project's .ai/skills-profile.json
(an explicit `host` wins over a .ddev/ folder, an explicit `ddev` wins without one, `auto`, a missing or an
unreadable profile fall back to detection), and a prerelease version is compared in semver precedence (a
prerelease is below its release) for the update notice, the Composer half and the "just updated" message.

It runs the hook through the gate tests' harness (tests/gate/ll2_support.py, read only): a local release stub,
a fake clock and an environment built from scratch.

Run: python3 -m unittest discover -s evals/selftests (scripts/check.sh runs it)
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tests/gate"))

from ll2_support import Plugin, ReleaseStub, changelog  # noqa: E402

PACKAGE = "michtio/laravel-claude-skills"


class ComposerRunnerFromProfile(unittest.TestCase):
    """The plugin is current (1.2.0); the project's Composer copy is 1.0.0, so only the Composer lines show."""

    def setUp(self):
        self.stub = ReleaseStub(tag="v1.2.0")
        self.addCleanup(self.stub.close)
        self.plugin = Plugin(installed="1.2.0")
        self.addCleanup(self.plugin.cleanup)
        self.plugin.record("1.2.0")
        self.plugin.installed_json([{"name": PACKAGE, "version": "1.0.0"}])
        (self.plugin.project / "artisan").write_text("<?php\n")

    def profile(self, text: str) -> None:
        path = self.plugin.project / ".ai/skills-profile.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def context(self) -> str:
        result = self.plugin.run(self.stub, CLAUDE_PROJECT_DIR=str(self.plugin.project))
        return result.context() or ""

    def test_an_explicit_host_runner_wins_over_a_ddev_folder(self):
        (self.plugin.project / ".ddev").mkdir()
        self.profile('{"version": 1, "laravel": {"runner": "host"}}')
        context = self.context()
        self.assertIn(f"Update with: composer update {PACKAGE}, then php artisan boost:update", context)
        self.assertNotIn("ddev", context)

    def test_an_explicit_ddev_runner_wins_without_a_ddev_folder(self):
        self.profile('{"version": 1, "laravel": {"runner": "ddev"}}')
        self.assertIn(f"Update with: ddev composer update {PACKAGE}, then ddev artisan boost:update", self.context())

    def test_auto_follows_detection(self):
        (self.plugin.project / ".ddev").mkdir()
        self.profile('{"version": 1, "laravel": {"runner": "auto"}}')
        self.assertIn(f"ddev composer update {PACKAGE}", self.context())

    def test_an_unreadable_profile_falls_back_to_detection_silently(self):
        (self.plugin.project / ".ddev").mkdir()
        self.profile('{"laravel": {"runner": "host"')
        result = self.plugin.run(self.stub, CLAUDE_PROJECT_DIR=str(self.plugin.project))
        self.assertEqual(result.stderr, "")
        self.assertIn(f"ddev composer update {PACKAGE}", result.context())

    def test_a_profile_without_a_laravel_object_falls_back_to_detection(self):
        self.profile('["not", "an", "object"]')
        self.assertIn(f"Update with: composer update {PACKAGE}, then php artisan boost:update", self.context())


class PrereleaseVersions(unittest.TestCase):
    def setUp(self):
        self.plugin = None

    def run_hook(self, installed: str, tag: str, recorded: str | None = None):
        stub = ReleaseStub(tag=tag)
        self.addCleanup(stub.close)
        plugin = Plugin(installed=installed)
        self.addCleanup(plugin.cleanup)
        plugin.record(recorded or installed)
        self.plugin = plugin
        return plugin.run(stub)

    def assert_behind(self, installed: str, latest: str):
        result = self.run_hook(installed, f"v{latest}")
        self.assertIn(f"laravel-claude-skills {latest} is available (installed: {installed})", result.context() or "",
                      f"{installed} should be below {latest}")

    def assert_not_behind(self, installed: str, latest: str):
        result = self.run_hook(installed, f"v{latest}")
        self.assertEqual(result.stdout.strip(), "", f"{installed} should not be below {latest}")

    def test_a_prerelease_is_below_its_release(self):
        self.assert_behind("1.0.0-beta.1", "1.0.0")

    def test_a_release_is_not_below_its_prerelease(self):
        self.assert_not_behind("1.0.0", "1.0.0-beta.2")

    def test_a_prerelease_of_the_next_version_is_above_the_current_release(self):
        self.assert_behind("1.0.0", "1.1.0-rc.1")

    def test_numeric_identifiers_compare_numerically(self):
        self.assert_behind("1.0.0-beta.2", "1.0.0-beta.10")

    def test_words_compare_in_ascii_order(self):
        self.assert_behind("1.0.0-beta.2", "1.0.0-rc.1")
        self.assert_not_behind("1.0.0-rc.1", "1.0.0-beta.2")

    def test_a_number_is_below_a_word_and_a_shorter_list_below_a_longer_one(self):
        self.assert_behind("1.0.0-1", "1.0.0-alpha")
        self.assert_behind("1.0.0-alpha", "1.0.0-alpha.1")

    def test_the_same_prerelease_is_not_behind(self):
        self.assert_not_behind("1.0.0-beta.1", "1.0.0-beta.1")

    def test_a_prerelease_composer_copy_is_below_the_release(self):
        stub = ReleaseStub(tag="v1.0.0")
        self.addCleanup(stub.close)
        plugin = Plugin(installed="1.0.0")
        self.addCleanup(plugin.cleanup)
        plugin.record("1.0.0")
        plugin.installed_json([{"name": PACKAGE, "version": "v1.0.0-beta.1"}])
        result = plugin.run(stub, CLAUDE_PROJECT_DIR=str(plugin.project))
        self.assertIn(f"{PACKAGE} 1.0.0 is available (installed in this project: 1.0.0-beta.1)", result.context() or "")

    def test_moving_from_a_prerelease_to_its_release_shows_just_updated(self):
        result = self.run_hook("1.0.0", "v1.0.0", recorded="1.0.0-beta.1")
        self.assertIn("updated to 1.0.0", result.text())
        self.assertEqual(self.plugin.recorded(), "1.0.0")

    def test_installing_a_prerelease_shows_just_updated_with_its_highlights(self):
        stub = ReleaseStub(tag="v1.0.0-beta.1")
        self.addCleanup(stub.close)
        plugin = Plugin(installed="1.0.0-beta.1", changelog_text=changelog("1.0.0-beta.1"))
        self.addCleanup(plugin.cleanup)
        plugin.record("0.9.0")
        text = plugin.run(stub).text()
        self.assertIn("updated to 1.0.0-beta.1", text)
        self.assertIn("The notice shows what is new in a release.", text)
        self.assertEqual(plugin.recorded(), "1.0.0-beta.1")

    def test_going_back_from_a_release_to_its_prerelease_only_records_it(self):
        result = self.run_hook("1.0.0-beta.1", "v1.0.0-beta.1", recorded="1.0.0")
        self.assertEqual(result.stdout.strip(), "")
        self.assertEqual(self.plugin.recorded(), "1.0.0-beta.1")


if __name__ == "__main__":
    unittest.main()
