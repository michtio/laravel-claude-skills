"""AC11 (R12), amendment: the plugin current but the project's Composer package behind.

Contract: tests/gate/CONTRACT.md, section LL2; PRD decisions row 2026-12-07 "LL2 gate readings": "with the
plugin current but the project's Composer package behind, the notice shows with only the Composer update line".
The hook reads the package version from the project's vendor/composer/installed.json (a local read), the same
file the other Composer cases of test_ll2_update_notice.py write through Plugin.installed_json.

Run: env -u GIT_OPTIONAL_LOCKS python3 -m unittest tests.gate.test_ll2_composer_only_notice
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll2_support import UPDATE_COMMAND, Plugin, ReleaseStub  # noqa: E402

LATEST = "1.2.0"
COMPOSER_UPDATE = "composer update michtio/laravel-claude-skills"


class ComposerOnlyNotice(unittest.TestCase):
    def test_a_current_plugin_with_the_composer_package_behind_shows_only_the_composer_update(self):
        stub = ReleaseStub(tag=f"v{LATEST}")
        self.addCleanup(stub.close)
        with Plugin(LATEST) as plugin:
            plugin.record(LATEST)
            plugin.installed_json([{"name": "laravel/boost", "version": "2.5.0"},
                                   {"name": "michtio/laravel-claude-skills", "version": "1.0.0"}])
            result = plugin.run(stub, CLAUDE_PROJECT_DIR=str(plugin.project))
            self.assertEqual(result.code, 0, result.stderr)
            self.assertEqual(stub.count(), 1)
            text = result.text()
            self.assertIn(COMPOSER_UPDATE, text)
            self.assertNotIn(UPDATE_COMMAND, text, "a plugin update line shows with the plugin current")
            context = result.context()
            self.assertIsInstance(context, str, "Claude gets no line about the Composer update")
            self.assertIn(COMPOSER_UPDATE, context)
            self.assertNotIn(UPDATE_COMMAND, context)
            self.assertNotIn("installed: " + LATEST, context)

    def test_a_current_plugin_with_a_current_composer_package_shows_nothing(self):
        stub = ReleaseStub(tag=f"v{LATEST}")
        self.addCleanup(stub.close)
        with Plugin(LATEST) as plugin:
            plugin.record(LATEST)
            plugin.installed_json([{"name": "michtio/laravel-claude-skills", "version": LATEST}])
            result = plugin.run(stub, CLAUDE_PROJECT_DIR=str(plugin.project))
            self.assertEqual((result.code, result.stdout), (0, ""), result.stderr)
            self.assertEqual(stub.count(), 1)


if __name__ == "__main__":
    unittest.main()
