"""scripts/release_evals.py: every `claude -p` call gets a throwaway LARAVEL_CLAUDE_SKILLS_TRUST_FILE, so a gated-build
case that confirms an outside builder never records it in the maintainer's own trust file, and the folder is gone after
the call.

Red against the runner before this change: the stub saw no LARAVEL_CLAUDE_SKILLS_TRUST_FILE. A stub claude records the
value it gets; no model is called. Standard library only.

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
RUNNER = REPO / "scripts/release_evals.py"

STUB = """#!/bin/sh
printf '%s\\n' "${LARAVEL_CLAUDE_SKILLS_TRUST_FILE-unset}" >> "$STUB_TRUST_LOG"
printf '%s\\n' "$(dirname "${LARAVEL_CLAUDE_SKILLS_TRUST_FILE-/unset/x}")" >> "$STUB_TRUST_DIRS"
printf '%s\\n' '{"type":"result","result":"no skill"}'
"""


class EvalTrustFile(unittest.TestCase):
    def test_each_call_gets_its_own_throwaway_trust_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stub = root / "claude"
            stub.write_text(STUB)
            stub.chmod(0o755)
            log, dirs = root / "trust.log", root / "dirs.log"
            env = {k: v for k, v in os.environ.items() if k != "LARAVEL_CLAUDE_SKILLS_TRUST_FILE"}
            env.update(STUB_TRUST_LOG=str(log), STUB_TRUST_DIRS=str(dirs))
            trigger = json.loads((REPO / "evals/trigger-sets/laravel-pitfalls.json").read_text(encoding="utf-8"))
            self.assertTrue(trigger)
            proc = subprocess.run([sys.executable, str(RUNNER), "--only", "laravel-pitfalls#0,laravel-pitfalls#1",
                                   "--no-cache", "--retries", "0", "--workers", "1", "--claude-bin", str(stub),
                                   "--no-plugin-dir"],
                                  capture_output=True, text=True, timeout=120, env=env, cwd=REPO)
            self.assertIn("model calls: 2", proc.stdout, proc.stdout + proc.stderr)
            seen = log.read_text().split()
            self.assertEqual(len(seen), 2, seen)
            home = str(Path.home() / ".config")
            for value in seen:
                self.assertNotEqual(value, "unset")
                self.assertTrue(value.endswith("/trusted-builders.json"), value)
                self.assertFalse(value.startswith(home), value)
            self.assertNotEqual(seen[0], seen[1], "each call has its own trust file")
            for folder in dirs.read_text().split():
                self.assertFalse(os.path.exists(folder), f"{folder} was left behind")


if __name__ == "__main__":
    unittest.main()
