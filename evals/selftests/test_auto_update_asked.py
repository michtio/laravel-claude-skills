"""scripts/marketplace_autoupdate.py --asked / --record-asked: laravel-project-setup asks about auto-update once.

`--record-asked PROJECT` writes `"auto_update_asked": true` under `laravel` in PROJECT/.ai/skills-profile.json
(a new profile `{"version": 1, "laravel": {...}}`, or merged with every other key kept, in the file's own
indentation) for a yes and for a no alike; `--asked PROJECT` prints `asked` when it is true and `not asked`
otherwise, an unreadable profile included. A profile that is not valid JSON, or whose `laravel` is not an object,
is refused (exit 1) and left as it is; a symlinked profile is refused. Neither option touches the user settings.

Run: python3 -m unittest discover -s evals/selftests (scripts/check.sh runs it)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts/marketplace_autoupdate.py"


class AutoUpdateAsked(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name)
        self.project = base / "project"
        self.project.mkdir()
        self.conf = base / "conf"
        self.conf.mkdir()
        self.profile = self.project / ".ai/skills-profile.json"

    def run_script(self, *args: str) -> subprocess.CompletedProcess:
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(self.conf),
               "CLAUDE_CONFIG_DIR": str(self.conf)}
        return subprocess.run([sys.executable, str(SCRIPT), *args], env=env, capture_output=True, text=True,
                              timeout=20)

    def asked(self) -> str:
        result = self.run_script("--asked", str(self.project))
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def test_a_project_without_a_profile_is_not_asked_and_recording_creates_one(self):
        self.assertEqual(self.asked(), "not asked")
        result = self.run_script("--record-asked", str(self.project))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.profile.read_text()), {"version": 1, "laravel": {"auto_update_asked": True}})
        self.assertEqual(self.asked(), "asked")
        self.assertEqual(list(self.conf.iterdir()), [], "the user settings were touched")

    def test_recording_keeps_every_other_key_and_the_indentation(self):
        self.profile.parent.mkdir()
        original = {"version": 1, "verdicts": {"a/b": {"use": "avoid"}}, "laravel": {"runner": "ddev", "x": 1}}
        self.profile.write_text(json.dumps(original, indent=2) + "\n")
        self.assertEqual(self.asked(), "not asked")
        self.assertEqual(self.run_script("--record-asked", str(self.project)).returncode, 0)
        text = self.profile.read_text()
        data = json.loads(text)
        self.assertEqual(data["verdicts"], original["verdicts"])
        self.assertEqual(data["laravel"], {"runner": "ddev", "x": 1, "auto_update_asked": True})
        self.assertIn('\n  "version": 1', text)

    def test_false_counts_as_not_asked(self):
        self.profile.parent.mkdir()
        self.profile.write_text('{"version": 1, "laravel": {"auto_update_asked": false}}\n')
        self.assertEqual(self.asked(), "not asked")

    def test_an_invalid_profile_is_not_asked_and_recording_refuses_it(self):
        self.profile.parent.mkdir()
        self.profile.write_text('{"laravel": ')
        self.assertEqual(self.asked(), "not asked")
        result = self.run_script("--record-asked", str(self.project))
        self.assertEqual(result.returncode, 1)
        self.assertIn("skills-profile.json", result.stderr)
        self.assertEqual(self.profile.read_text(), '{"laravel": ')

    def test_a_laravel_value_that_is_not_an_object_is_refused(self):
        self.profile.parent.mkdir()
        self.profile.write_text('{"version": 1, "laravel": "ddev"}\n')
        self.assertEqual(self.run_script("--record-asked", str(self.project)).returncode, 1)
        self.assertEqual(self.profile.read_text(), '{"version": 1, "laravel": "ddev"}\n')

    def test_a_symlinked_profile_is_refused(self):
        target = self.conf / "elsewhere.json"
        target.write_text('{"version": 1}\n')
        self.profile.parent.mkdir()
        self.profile.symlink_to(target)
        self.assertEqual(self.run_script("--record-asked", str(self.project)).returncode, 1)
        self.assertEqual(target.read_text(), '{"version": 1}\n')

    def test_a_missing_project_argument_is_a_usage_error(self):
        result = self.run_script("--record-asked")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.profile.exists())


if __name__ == "__main__":
    unittest.main()
