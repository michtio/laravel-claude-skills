"""AC11 (R12): the SessionStart update check. Also the hook entry and the version fields it compares.

Contract: tests/gate/CONTRACT.md, section LL2. The hook runs against a local release stub, a temporary
CLAUDE_PLUGIN_DATA and a `date` stub; PRIVACY.md's description of the check is held to the script.

Run: python3 -m unittest discover -s tests/gate -p 'test_ll2_update_notice.py'
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll2_support import (BASE_NOW, DAY, HOOK_TIMEOUT, HOUR, HOOKS_JSON, MARKETPLACE_JSON, OPT_OUTS,  # noqa: E402
                         PACK, PLUGIN_JSON, REPO, SCRIPT_REL, UPDATE_COMMAND, Plugin, ReleaseStub)

SEMVER = re.compile(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$")
DEFAULT_ENDPOINT = "api.github.com/repos/michtio/laravel-claude-skills/releases/latest"
CONTEXT_LINE = "laravel-claude-skills {latest} is available (installed: {installed}). Update with: " + UPDATE_COMMAND
OLD, LATEST = "1.1.0", "1.2.0"


def context_line(installed: str = OLD, latest: str = LATEST) -> str:
    return CONTEXT_LINE.format(latest=latest, installed=installed)


class Behind(unittest.TestCase):
    """Installed below the latest release, no cache."""

    def test_a_session_behind_a_release_shows_the_notice_and_one_context_line(self):
        stub = ReleaseStub(tag=f"v{LATEST}")
        self.addCleanup(stub.close)
        with Plugin(OLD) as plugin:
            result = plugin.run(stub)
            self.assertEqual(result.code, 0, result.stderr)
            message = result.message()
            self.assertEqual(sorted(message), ["hookSpecificOutput", "systemMessage"])
            self.assertEqual(message["hookSpecificOutput"],
                             {"hookEventName": "SessionStart", "additionalContext": context_line()})
            self.assertNotIn("\n", message["hookSpecificOutput"]["additionalContext"])
            title = [ln for ln in message["systemMessage"].splitlines() if OLD in ln and LATEST in ln]
            self.assertTrue(title, "no line of the notice holds both versions")
            self.assertIn(UPDATE_COMMAND, message["systemMessage"])
            self.assertEqual(stub.count(), 1)

    def test_the_notice_shows_on_any_posix_shell_with_identical_output(self):
        shells = [s for s in ("sh", "/bin/bash", "/bin/dash") if shutil.which(s)]
        self.assertIn("/bin/bash", shells)
        outputs = {}
        for shell in shells:
            stub = ReleaseStub(tag=f"v{LATEST}")
            self.addCleanup(stub.close)
            with Plugin(OLD) as plugin:
                result = plugin.run(stub, shell=shell)
                self.assertEqual(result.code, 0, f"{shell}: {result.stderr}")
                outputs[shell] = result.stdout
                self.assertEqual(result.context(), context_line(), shell)
        self.assertEqual(len(set(outputs.values())), 1, "the shells print different notices")

    def test_a_second_session_within_a_day_makes_no_network_call(self):
        stub = ReleaseStub(tag=f"v{LATEST}")
        self.addCleanup(stub.close)
        with Plugin(OLD) as plugin:
            self.assertEqual(plugin.run(stub).code, 0)
            self.assertEqual(stub.count(), 1)
            again = plugin.run(stub, now=BASE_NOW + DAY - 60)
            self.assertEqual(again.code, 0)
            self.assertEqual(stub.count(), 1, "a lookup was repeated inside the day")

    def test_a_session_a_day_later_asks_again(self):
        stub = ReleaseStub(tag=f"v{LATEST}")
        self.addCleanup(stub.close)
        with Plugin(OLD) as plugin:
            plugin.run(stub)
            plugin.run(stub, now=BASE_NOW + DAY + 60)
            self.assertEqual(stub.count(), 2)

    def test_a_failed_lookup_is_retried_after_an_hour_and_not_before(self):
        stub = ReleaseStub(mode="error")
        self.addCleanup(stub.close)
        with Plugin(OLD) as plugin:
            first = plugin.run(stub)
            self.assertEqual((first.code, first.stdout), (0, ""))
            self.assertEqual(stub.count(), 1)
            plugin.run(stub, now=BASE_NOW + HOUR - 60)
            self.assertEqual(stub.count(), 1, "a failed lookup was repeated inside the hour")
            plugin.run(stub, now=BASE_NOW + HOUR + 60)
            self.assertEqual(stub.count(), 2, "a failed lookup was not retried after an hour")

    def test_the_composer_package_behind_adds_the_composer_update_to_the_notice(self):
        stub = ReleaseStub(tag=f"v{LATEST}")
        self.addCleanup(stub.close)
        for composer, version in ((2, "1.0.0"), (2, "v1.1.0"), (1, "1.0.0")):
            with Plugin(OLD) as plugin:
                plugin.installed_json([{"name": "laravel/boost", "version": "2.5.0"},
                                       {"name": "michtio/laravel-claude-skills", "version": version}], composer)
                result = plugin.run(stub, CLAUDE_PROJECT_DIR=str(plugin.project))
                self.assertEqual(result.code, 0, result.stderr)
                text = result.text()
                self.assertIn("composer update michtio/laravel-claude-skills", text, f"{composer} {version}")
                self.assertIn("boost:update", text, f"{composer} {version}")
                self.assertEqual(result.context(), context_line(), "the context keeps the one version line")

    def test_the_composer_package_is_found_from_the_current_directory_without_a_project_variable(self):
        stub = ReleaseStub(tag=f"v{LATEST}")
        self.addCleanup(stub.close)
        with Plugin(OLD) as plugin:
            plugin.installed_json([{"name": "michtio/laravel-claude-skills", "version": "1.0.0"}])
            result = plugin.run(stub, cwd=plugin.project)
            self.assertIn("composer update michtio/laravel-claude-skills", result.text())

    def test_a_current_or_unversioned_composer_package_adds_nothing(self):
        stub = ReleaseStub(tag=f"v{LATEST}")
        self.addCleanup(stub.close)
        for version in (LATEST, "1.3.0", "dev-develop"):
            with Plugin(OLD) as plugin:
                plugin.installed_json([{"name": "michtio/laravel-claude-skills", "version": version}])
                text = plugin.run(stub, CLAUDE_PROJECT_DIR=str(plugin.project)).text()
                self.assertNotIn("composer update", text, version)
        with Plugin(OLD) as plugin:
            self.assertNotIn("composer update", plugin.run(stub, CLAUDE_PROJECT_DIR=str(plugin.project)).text())


class Silent(unittest.TestCase):
    """Every case where nothing shows and the hook still exits 0 within its timeout."""

    def assert_silent(self, result, stub=None, requests=None):
        self.assertEqual((result.code, result.stdout), (0, ""), result.stderr)
        self.assertLess(result.elapsed, HOOK_TIMEOUT)
        if stub is not None and requests is not None:
            self.assertEqual(stub.count(), requests)

    def test_an_equal_installed_version_shows_nothing(self):
        stub = ReleaseStub(tag=f"v{OLD}")
        self.addCleanup(stub.close)
        with Plugin(OLD) as plugin:
            plugin.record(OLD)
            self.assert_silent(plugin.run(stub), stub, 1)

    def test_a_newer_installed_version_shows_nothing(self):
        stub = ReleaseStub(tag="v1.0.0")
        self.addCleanup(stub.close)
        with Plugin(OLD) as plugin:
            plugin.record(OLD)
            self.assert_silent(plugin.run(stub), stub, 1)

    def test_no_network_shows_nothing(self):
        with Plugin(OLD) as plugin:
            plugin.record(OLD)
            self.assert_silent(plugin.run(url="http://127.0.0.1:9/none"))

    def test_a_server_error_a_page_that_is_not_json_and_a_tag_that_is_no_version_show_nothing(self):
        for stub in (ReleaseStub(mode="error"), ReleaseStub(mode="garbage"), ReleaseStub(tag="latest")):
            self.addCleanup(stub.close)
            with Plugin(OLD) as plugin:
                plugin.record(OLD)
                self.assert_silent(plugin.run(stub), stub, 1)

    def test_a_lookup_that_hangs_ends_inside_the_hook_timeout(self):
        stub = ReleaseStub(mode="hang")
        self.addCleanup(stub.close)
        with Plugin(OLD) as plugin:
            plugin.record(OLD)
            self.assert_silent(plugin.run(stub), stub, 1)

    def test_each_opt_out_variable_makes_no_request_and_shows_nothing(self):
        stub = ReleaseStub(tag=f"v{LATEST}")
        self.addCleanup(stub.close)
        for name in OPT_OUTS:
            with Plugin(OLD) as plugin:
                plugin.record(OLD)
                self.assert_silent(plugin.run(stub, **{name: "1"}), stub, 0)

    def test_an_opt_out_stays_silent_with_a_composer_package_behind(self):
        stub = ReleaseStub(tag=f"v{LATEST}")
        self.addCleanup(stub.close)
        with Plugin(OLD) as plugin:
            plugin.record(OLD)
            plugin.installed_json([{"name": "michtio/laravel-claude-skills", "version": "1.0.0"}])
            self.assert_silent(plugin.run(stub, DISABLE_UPDATES="1", CLAUDE_PROJECT_DIR=str(plugin.project)), stub, 0)

    def test_an_unwritable_data_folder_shows_nothing_and_exits_zero(self):
        stub = ReleaseStub(tag=f"v{LATEST}")
        self.addCleanup(stub.close)
        with Plugin(OLD) as plugin:
            blocker = plugin.base / "blocker"
            blocker.write_text("a file, so the folder cannot be created", encoding="utf-8")
            result = plugin.run(stub, CLAUDE_PLUGIN_DATA=str(blocker / "data"))
            self.assert_silent(result)
            self.assertEqual(blocker.read_text(encoding="utf-8"), "a file, so the folder cannot be created")


class Request(unittest.TestCase):
    """PRIVACY.md: a plain GET with no user or project data, and nothing written to the plugin root."""

    def test_the_script_names_the_endpoint_privacy_md_describes(self):
        script = (REPO / SCRIPT_REL).read_text(encoding="utf-8")
        self.assertIn(DEFAULT_ENDPOINT, script)
        self.assertIn(DEFAULT_ENDPOINT, (REPO / "PRIVACY.md").read_text(encoding="utf-8"))
        self.assertTrue(script.startswith("#!/bin/sh\n"))

    def test_the_request_carries_no_user_or_project_data(self):
        stub = ReleaseStub(tag=f"v{LATEST}")
        self.addCleanup(stub.close)
        with Plugin(OLD) as plugin:
            plugin.installed_json([{"name": "michtio/laravel-claude-skills", "version": "1.0.0"}])
            plugin.run(stub, cwd=plugin.project, CLAUDE_PROJECT_DIR=str(plugin.project), USER="someone",
                       LOGNAME="someone")
            self.assertEqual(stub.count(), 1)
            request = stub.requests[0]
            self.assertEqual(request["path"], "/repos/michtio/laravel-claude-skills/releases/latest")
            blob = json.dumps(request)
            for secret in (str(plugin.base), plugin.base.name, "someone"):
                self.assertNotIn(secret, blob.replace("127.0.0.1", ""))
            lowered = {k.lower() for k in request["headers"]}
            self.assertFalse(lowered & {"cookie", "authorization", "x-forwarded-for", "referer"}, lowered)

    def test_the_hook_writes_nothing_inside_the_plugin_root(self):
        stub = ReleaseStub(tag=f"v{LATEST}")
        self.addCleanup(stub.close)
        with Plugin(OLD) as plugin:
            before = plugin.tree()
            self.assertEqual(plugin.run(stub).code, 0)
            self.assertEqual(plugin.tree(), before)
            self.assertTrue(plugin.data.is_dir())


class HookEntry(unittest.TestCase):
    def test_hooks_json_runs_the_script_at_session_start_within_the_timeout(self):
        self.assertTrue(HOOKS_JSON.is_file(), "hooks/hooks.json is missing")
        data = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
        entries = [e for e in data["hooks"]["SessionStart"]
                   if any("update-check.sh" in h.get("command", "") for h in e["hooks"])]
        self.assertEqual(len(entries), 1)
        self.assertTrue(re.search(entries[0].get("matcher", ""), "startup"), entries[0])
        hook = [h for h in entries[0]["hooks"] if "update-check.sh" in h["command"]][0]
        self.assertEqual(hook["type"], "command")
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/scripts/update-check.sh", hook["command"])
        self.assertIsInstance(hook["timeout"], int)
        self.assertLessEqual(hook["timeout"], HOOK_TIMEOUT)

    def test_plugin_json_does_not_list_the_hooks_file_again(self):
        manifest = json.loads(PLUGIN_JSON.read_text(encoding="utf-8"))
        self.assertTrue(HOOKS_JSON.is_file(), "hooks/hooks.json is missing")
        self.assertNotIn("hooks", manifest, "hooks/hooks.json loads by itself; a second reference loads it twice")


class VersionFields(unittest.TestCase):
    """The installed version the hook compares comes from the plugin manifest."""

    def versions(self):
        plugin = json.loads(PLUGIN_JSON.read_text(encoding="utf-8"))
        market = json.loads(MARKETPLACE_JSON.read_text(encoding="utf-8"))
        entry = [p for p in market["plugins"] if p["name"] == PACK]
        self.assertEqual(len(entry), 1)
        return plugin.get("version"), entry[0].get("version")

    def test_both_manifests_carry_the_same_semver_version(self):
        plugin_version, market_version = self.versions()
        self.assertIsInstance(plugin_version, str, "plugin.json has no version")
        self.assertRegex(plugin_version, SEMVER)
        self.assertEqual(market_version, plugin_version)

    def test_the_version_equals_the_top_dated_changelog_section_once_one_exists(self):
        plugin_version, market_version = self.versions()
        self.assertEqual(market_version, plugin_version)
        self.assertIsInstance(plugin_version, str)
        dated = re.findall(r"^## \[?(\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?)\]? - \d{4}-\d{2}-\d{2}\s*$",
                           (REPO / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
        if dated:
            self.assertEqual(plugin_version, dated[0])


if __name__ == "__main__":
    unittest.main()
