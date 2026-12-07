"""AC12 (R13): `scripts/marketplace_autoupdate.py`, the write the setup runs after the user's yes; and the
setup skill text for the other answers (a no, a manual install, invalid JSON).

Contract: tests/gate/CONTRACT.md, section LL2, parts 5 and 6. The settings file is
`$CLAUDE_CONFIG_DIR/settings.json`, a temporary folder here.

Run: python3 -m unittest discover -s tests/gate -p 'test_ll2_autoupdate.py'
"""
from __future__ import annotations

import copy
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll2_support import AUTOUPDATE, REPO  # noqa: E402

SOURCE = {"source": "github", "repo": "michtio/laravel-claude-skills"}
SETTINGS_SKILL = REPO / "resources/boost/skills/laravel-project-setup"


class Settings:
    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.path = self.dir / "settings.json"

    def write(self, data) -> bytes:
        raw = data.encode() if isinstance(data, str) else (json.dumps(data, indent=2) + "\n").encode()
        self.path.write_bytes(raw)
        return raw

    def load(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def backups(self) -> list:
        return sorted(p for p in self.dir.iterdir() if p.name.startswith("settings.json.bak"))

    def files(self) -> list:
        return sorted(p.name for p in self.dir.iterdir())

    def run(self) -> subprocess.CompletedProcess:
        env = {"PATH": "/usr/bin:/bin", "CLAUDE_CONFIG_DIR": str(self.dir), "HOME": str(self.dir / "nohome")}
        return subprocess.run([sys.executable, str(AUTOUPDATE)], env=env, capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, timeout=30, cwd=self.dir)

    def cleanup(self):
        self._tmp.cleanup()


def settings_with_others() -> dict:
    return {
        "model": "opus",
        "permissions": {"allow": ["Bash(ls:*)"], "deny": []},
        "enabledPlugins": {"laravel-claude-skills@laravel-claude-skills": True},
        "extraKnownMarketplaces": {
            "someone-else": {"source": {"source": "github", "repo": "someone/else"}, "autoUpdate": False},
        },
        "env": {"A": "1"},
        "unknownKey": [1, {"nested": None}],
    }


class Yes(unittest.TestCase):
    def setUp(self):
        self.s = Settings()
        self.addCleanup(self.s.cleanup)

    def test_a_yes_merges_auto_update_and_a_source_and_keeps_every_other_key(self):
        before = settings_with_others()
        raw = self.s.write(before)
        proc = self.s.run()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        after = self.s.load()
        entry = after["extraKnownMarketplaces"].pop("laravel-claude-skills")
        self.assertIs(entry["autoUpdate"], True)
        self.assertEqual(entry["source"], SOURCE)
        self.assertEqual(after, before, "a key other than the pack's entry changed")
        backups = self.s.backups()
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), raw)

    def test_an_existing_entry_keeps_its_own_source_and_its_other_keys(self):
        before = settings_with_others()
        own = {"source": {"source": "directory", "path": "/somewhere/a/checkout"}, "autoUpdate": False, "extra": 1}
        before["extraKnownMarketplaces"]["laravel-claude-skills"] = copy.deepcopy(own)
        self.s.write(before)
        self.assertEqual(self.s.run().returncode, 0)
        entry = self.s.load()["extraKnownMarketplaces"]["laravel-claude-skills"]
        self.assertEqual(entry, {**own, "autoUpdate": True})

    def test_an_existing_entry_without_a_source_gets_one(self):
        before = {"extraKnownMarketplaces": {"laravel-claude-skills": {"note": "kept"}}}
        self.s.write(before)
        self.assertEqual(self.s.run().returncode, 0)
        self.assertEqual(self.s.load()["extraKnownMarketplaces"]["laravel-claude-skills"],
                         {"note": "kept", "source": SOURCE, "autoUpdate": True})

    def test_a_settings_file_without_the_marketplaces_key_gets_it(self):
        self.s.write({"model": "opus"})
        self.assertEqual(self.s.run().returncode, 0)
        self.assertEqual(self.s.load(), {"model": "opus", "extraKnownMarketplaces": {
            "laravel-claude-skills": {"source": SOURCE, "autoUpdate": True}}})

    def test_a_missing_settings_file_is_created_with_the_entry_and_no_backup(self):
        self.assertFalse(self.s.path.exists())
        proc = self.s.run()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(self.s.load(), {"extraKnownMarketplaces": {
            "laravel-claude-skills": {"source": SOURCE, "autoUpdate": True}}})
        self.assertEqual(self.s.backups(), [])

    def test_a_second_run_with_auto_update_already_on_changes_nothing(self):
        self.s.write(settings_with_others())
        self.assertEqual(self.s.run().returncode, 0)
        raw, files = self.s.path.read_bytes(), self.s.files()
        proc = self.s.run()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(self.s.path.read_bytes(), raw)
        self.assertEqual(self.s.files(), files, "a second backup was written")

    def test_an_earlier_backup_is_never_overwritten(self):
        first = self.s.write({"model": "one"})
        self.assertEqual(self.s.run().returncode, 0)
        second = self.s.write({"model": "two", "extraKnownMarketplaces": {"laravel-claude-skills": {"autoUpdate": False}}})
        self.assertEqual(self.s.run().returncode, 0)
        contents = sorted(p.read_bytes() for p in self.s.backups())
        self.assertEqual(contents, sorted([first, second]))


class Refused(unittest.TestCase):
    def setUp(self):
        self.s = Settings()
        self.addCleanup(self.s.cleanup)

    def assert_refused(self, raw: str):
        original = self.s.write(raw)
        before = self.s.files()
        proc = self.s.run()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("settings.json", proc.stdout + proc.stderr, "the refusal does not name the file")
        self.assertEqual(self.s.path.read_bytes(), original)
        self.assertEqual(self.s.files(), before, "a backup or temp file was left")

    def test_a_file_that_is_not_valid_json_is_refused_untouched(self):
        self.assert_refused('{"model": "opus",}\n')

    def test_an_empty_file_is_refused_untouched(self):
        self.assert_refused("")

    def test_a_top_level_that_is_not_an_object_is_refused_untouched(self):
        self.assert_refused('["not", "an", "object"]\n')

    def test_marketplaces_that_are_not_an_object_are_refused_untouched(self):
        self.assert_refused('{"extraKnownMarketplaces": ["laravel-claude-skills"]}\n')


class SetupSkillText(unittest.TestCase):
    """The report and the question: prose pins on the setup skill, not on one wording."""

    @classmethod
    def setUpClass(cls):
        cls.text = "\n".join(p.read_text(encoding="utf-8") for p in sorted(SETTINGS_SKILL.rglob("*.md")))

    def window(self) -> str:
        """The 2500 characters from the first mention of auto-update: where the skill treats the question."""
        match = re.search(r"auto-update|autoUpdate|marketplace_autoupdate", self.text, re.I)
        self.assertIsNotNone(match, "the setup skill never mentions auto-update")
        return self.text[match.start():match.start() + 2500]

    def test_the_skill_asks_once_about_auto_update_for_a_plugin_install(self):
        found = self.window()
        self.assertRegex(found, r"(?is)ask[^\n]{0,80}once|once[^\n]{0,80}ask")
        self.assertRegex(found, r"(?i)plugin install")
        self.assertIn("laravel-claude-skills", found)

    def test_a_yes_runs_the_script_and_only_a_yes(self):
        found = self.window()
        self.assertIn("scripts/marketplace_autoupdate.py", found)
        self.assertRegex(found, r"(?is)\byes\b.{0,300}marketplace_autoupdate|marketplace_autoupdate.{0,300}\byes\b")
        self.assertRegex(found, r"(?i)only (after|on|with|when)[^\n]{0,40}\byes\b")

    def test_a_no_a_manual_install_and_invalid_json_change_nothing_and_the_report_gives_the_plugin_steps(self):
        found = self.window()
        self.assertIn("/plugin", found)
        self.assertRegex(found, r"(?i)manual install")
        self.assertRegex(found, r"(?i)invalid JSON|not valid JSON")
        self.assertRegex(found, r"(?is)(\bno\b|manual install|invalid JSON).{0,400}(nothing|unchanged|not change)")

    def test_the_skill_names_the_settings_keys_it_writes(self):
        self.assertIn("extraKnownMarketplaces", self.text)
        self.assertIn("autoUpdate", self.text)
        self.assertRegex(self.text, r"CLAUDE_CONFIG_DIR|~/\.claude/settings\.json")


if __name__ == "__main__":
    unittest.main()
