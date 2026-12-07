"""scripts/release_shoulds.py: an issue url counts as listed in ROADMAP.md only as a whole url (`issues/1` is not
listed by `issues/12`) and one followed by a full stop that ends a sentence is listed, a CRLF ROADMAP.md keeps its line endings, and a symlinked ROADMAP.md is refused.

Each case was red against the first version of the script. It runs the script directly in a temporary root.

Run: python3 -m unittest discover -s evals/selftests (scripts/check.sh runs it)
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts/release_shoulds.py"
ISSUES = "https://github.com/michtio/laravel-claude-skills/issues"
ROADMAP = f"# Roadmap\n\n## Unbuilt Shoulds\n\n| Requirement | Title | Issue | Release |\n|---|---|---|---|\n| R5 | Old | {ISSUES}/12 | 0.9.0 |\n"


class RoadmapIssueMatching(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.out = self.root / "out.md"
        self.out.write_text("")
        self.shoulds = self.root / "shoulds.txt"
        self.shoulds.write_text(f"R7 | A new Should | {ISSUES}/1\n")

    def run_script(self):
        return subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root), "--version", "1.0.0",
                               "--out", str(self.out), "--shoulds", str(self.shoulds)],
                              capture_output=True, text=True, timeout=60)

    def plan(self, roadmap_bytes: bytes):
        (self.root / "ROADMAP.md").write_bytes(roadmap_bytes)
        return self.run_script()

    def test_an_issue_is_not_listed_by_a_longer_issue_number(self):
        proc = self.plan(ROADMAP.encode())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(f"{ISSUES}/1 | 1.0.0 |", self.out.read_text())

    def test_the_same_issue_is_still_skipped(self):
        self.shoulds.write_text(f"R5 | Old | {ISSUES}/12\n")
        proc = self.plan(ROADMAP.encode())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(self.out.read_text(), "")

    def test_a_url_that_ends_a_sentence_counts_as_listed(self):
        self.shoulds.write_text(f"R5 | Old | {ISSUES}/12\n")
        proc = self.plan(f"# Roadmap\n\nTracked in {ISSUES}/12.\n".encode())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(self.out.read_text(), "")

    def test_a_full_stop_that_continues_the_url_is_another_url(self):
        self.shoulds.write_text(f"R5 | Old | {ISSUES}/12\n")
        proc = self.plan(f"# Roadmap\n\nTracked in {ISSUES}/12.5 only.\n".encode())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(f"{ISSUES}/12 | 1.0.0 |", self.out.read_text())

    def test_a_crlf_roadmap_keeps_crlf_on_every_line(self):
        proc = self.plan(ROADMAP.replace("\n", "\r\n").encode())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = self.out.read_bytes()
        self.assertIn(b"/issues/1 | 1.0.0 |\r\n", text)
        self.assertEqual(text.count(b"\n"), text.count(b"\r\n"))

    def test_a_symlinked_roadmap_is_refused(self):
        target = self.root / "elsewhere.md"
        target.write_text(ROADMAP)
        os.symlink(target, self.root / "ROADMAP.md")
        proc = self.run_script()
        self.assertEqual(proc.returncode, 65, proc.stdout + proc.stderr)
        self.assertIn("symlink", proc.stderr)


if __name__ == "__main__":
    unittest.main()
