"""AC16 (R17): `scripts/release.sh <version>` refuses a version whose changelog section has no valid `### Highlights`
block, exits non-zero and changes no file; a valid block lets the release through.

Contract: tests/gate/CONTRACT.md, section LL1.4. release.sh runs in a temporary copy of the files it may touch (a
git repository) with `scripts/check.sh` replaced by a stub that exits 0, never in the real repository.
"""
from __future__ import annotations

import os
import re
import shutil
import stat
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll1_support import (REPO, RELEASE_SH, S100, VALID_BLOCK, changelog, output, run, section)  # noqa: E402

VERSION = "1.0.0-beta.1"
OLD_SECTION = "## 0.9.0 - 2026-11-01\n\n### Added\n\n- **Old style** entries before 1.0.0 are never checked\n\n"
UNRELEASED = "## Unreleased\n\n### Skills\n\n- Added a reference for building from a static prototype.\n\n"

# name -> block for the version's section (None: no block).
INVALID_BLOCKS = {
    "no block": None,
    "five bullets": [f"Fixed: Bug number {n} was fixed in this release." for n in range(1, 6)],
    "bullet over 100 characters": ["New: " + S100[:-1] + "s."],
    "bullet without a prefix": ["The update notice shows what changed, with a link to the release."],
    "bullet with an unknown prefix": ["Added: The update notice shows what changed, with a link to the release."],
    "bullet without a final period": ["New: The update notice shows what changed, with a link to the release"],
}


class ReleaseRefusal(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.copy = Path(self.tmp.name) / "repo"
        self.copy.mkdir()
        for name in (".claude-plugin", "agents", "docs"):
            shutil.copytree(REPO / name, self.copy / name)
        shutil.copytree(REPO / "scripts", self.copy / "scripts", ignore=shutil.ignore_patterns("data", "__pycache__"))
        for name in ("composer.json", "README.md"):
            shutil.copy(REPO / name, self.copy / name)
        # Never the real check.sh (minutes): a stub that passes.
        (self.copy / "scripts/check.sh").write_text("#!/bin/sh\nexit 0\n")
        (self.copy / "CHANGELOG.md").write_text(changelog(UNRELEASED, OLD_SECTION))
        git = ["git", "-C", str(self.copy), "-c", "user.name=gate", "-c", "user.email=gate@example.invalid",
               "-c", "commit.gpgsign=false"]
        for args in (["init", "-q", "-b", "develop"], ["add", "-A"], ["commit", "-q", "-m", "base"]):
            run(git + args)

    def tearDown(self):
        self.tmp.cleanup()

    def snapshot(self) -> dict:
        return {str(p.relative_to(self.copy)): p.read_bytes() for p in sorted(self.copy.rglob("*"))
                if p.is_file() and ".git" not in p.relative_to(self.copy).parts}

    def release(self, text: str, version: str = VERSION, env=None):
        self.assertTrue(RELEASE_SH.is_file(), "scripts/release.sh is missing")
        (self.copy / "CHANGELOG.md").write_text(text)
        before = self.snapshot()
        proc = run(["bash", str(self.copy / "scripts/release.sh"), version], cwd=self.copy, env=env, timeout=120)
        return proc, before, self.snapshot()

    def test_a_section_without_a_valid_block_is_refused_and_no_file_changes(self):
        for name, block in INVALID_BLOCKS.items():
            with self.subTest(fault=name):
                proc, before, after = self.release(changelog(section(VERSION, block, dated=False), OLD_SECTION))
                self.assertNotEqual(proc.returncode, 0, f"release.sh accepted a section with: {name}\n{output(proc)}")
                self.assertEqual(after, before, f"release.sh changed files while refusing ({name})")

    def test_a_version_with_no_changelog_section_is_refused_and_no_file_changes(self):
        proc, before, after = self.release(changelog(UNRELEASED, OLD_SECTION))
        self.assertNotEqual(proc.returncode, 0, output(proc))
        self.assertEqual(after, before, "release.sh changed files while refusing")

    def test_a_version_that_is_not_semver_is_refused_and_no_file_changes(self):
        for version in ("1.0", "v1.0.0", "one"):
            with self.subTest(version=version):
                proc, before, after = self.release(changelog(section("1.0.0", VALID_BLOCK, dated=False)), version)
                self.assertNotEqual(proc.returncode, 0, output(proc))
                self.assertEqual(after, before, "release.sh changed files while refusing")

    def test_no_working_python3_is_refused_naming_python3_and_no_file_changes(self):
        fake = Path(self.tmp.name) / "fake-bin"
        fake.mkdir()
        shim = fake / "python3"
        shim.write_text("#!/bin/sh\nexit 127\n")
        shim.chmod(shim.stat().st_mode | stat.S_IXUSR)
        env = dict(os.environ, PATH=f"{fake}:{os.environ.get('PATH', '/usr/bin:/bin')}")
        proc, before, after = self.release(changelog(section(VERSION, VALID_BLOCK, dated=False), OLD_SECTION), env=env)
        out = output(proc)
        self.assertNotEqual(proc.returncode, 0, "release.sh went on without python3")
        self.assertEqual(after, before, "release.sh changed files while refusing")
        self.assertIn("python3", out, f"the refusal does not name python3: {out!r}")
        self.assertNotRegex(out, r"(?i)\bwrite\b[^\n]*highlights", f"the refusal blames the block, not python3: {out!r}")

    def test_a_valid_block_lets_the_release_through_and_stamps_the_heading(self):
        proc, before, _ = self.release(changelog(section(VERSION, INVALID_BLOCKS["five bullets"], dated=False), OLD_SECTION))
        self.assertNotEqual(proc.returncode, 0, "release.sh accepted five highlight bullets")
        proc, before, after = self.release(changelog(section(VERSION, VALID_BLOCK, dated=False), OLD_SECTION))
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertNotEqual(after, before, "release.sh succeeded and changed nothing")
        self.assertRegex((self.copy / "CHANGELOG.md").read_text(),
                         rf"(?m)^## {re.escape(VERSION)} - \d{{4}}-\d{{2}}-\d{{2}}$")


if __name__ == "__main__":
    unittest.main()
