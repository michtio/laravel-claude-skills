"""AC19 (R20): `scripts/release.sh <version> [--shoulds FILE] [--dry-run]` moves every unbuilt Should to
`ROADMAP.md` under `## Unbuilt Shoulds` with its issue url, skips one whose issue is already listed, changes nothing
else, and `--dry-run` changes no file.

Contract: tests/gate/CONTRACT.md, section LL6. release.sh runs in a temporary git copy of the files it may touch
(never in the real repository) with `scripts/check.sh` replaced by a stub that exits 0.

Run: python3 -m unittest discover -s tests/gate -p 'test_ll6_shoulds.py'
"""
from __future__ import annotations

import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll1_support import REPO, RELEASE_SH, VALID_BLOCK, changelog, output, run, section  # noqa: E402

VERSION = "1.0.0"
ISSUES = "https://github.com/michtio/laravel-claude-skills/issues"
LISTED_URL = f"{ISSUES}/41"
NEW_URL = f"{ISSUES}/42"
SCAN_URL = f"{ISSUES}/43"
HEADING = "## Unbuilt Shoulds"
CHANGELOG = changelog(section(VERSION, VALID_BLOCK, dated=False))
ROADMAP_BEFORE = f"""# Roadmap

Plans beyond the first release.

{HEADING}

Should requirements not built when a release was cut.

| Requirement | Title | Issue | Release |
|---|---|---|---|
| R12 | Copyable chain for other repos | {LISTED_URL} | 0.9.0 |

## Later

- A dashboard.
"""
SHOULDS = f"""# unbuilt Shoulds at this release
R12 | Copyable chain for other repos | {LISTED_URL}

R7 | Harvest learnings across repos | {NEW_URL}
"""
PRD = f"""# PRD

- **R1** A MUST that is built. (MUST)
- **R7** A built Should that carries no back-link. (SHOULD)
- **R8** Reuse the queue across worktrees, one list for all of them. (SHOULD) (not built in 1.0.0: #43)
- **R9** Offer a copyable chain for other repos.
  (SHOULD) (not built in 1.0.0: {NEW_URL})
- **R10** Another Should already on the roadmap. (SHOULD) (not built in 1.0.0: {LISTED_URL})
"""
STAMPABLE = {"CHANGELOG.md", ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"}


class ShouldsTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.copy = base / "repo"
        self.copy.mkdir()
        for name in (".claude-plugin", "agents", "docs"):
            shutil.copytree(REPO / name, self.copy / name)
        shutil.copytree(REPO / "scripts", self.copy / "scripts", ignore=shutil.ignore_patterns("data", "__pycache__"))
        for name in ("composer.json", "README.md"):
            shutil.copy(REPO / name, self.copy / name)
        (self.copy / "scripts/check.sh").write_text("#!/bin/sh\nexit 0\n")
        (self.copy / "CHANGELOG.md").write_text(CHANGELOG)
        (self.copy / "ROADMAP.md").write_text(ROADMAP_BEFORE)
        self.shoulds = base / "shoulds.txt"
        self.shoulds.write_text(SHOULDS)
        self.commit()

    def git(self, *args):
        return run(["git", "-C", str(self.copy), "-c", "user.name=gate", "-c", "user.email=gate@example.invalid",
                    "-c", "commit.gpgsign=false", *args])

    def commit(self):
        for args in (["init", "-q", "-b", "develop"], ["add", "-A"], ["commit", "-q", "-m", "base"]):
            self.git(*args)

    def snapshot(self) -> dict:
        return {str(p.relative_to(self.copy)): p.read_bytes() for p in sorted(self.copy.rglob("*"))
                if p.is_file() and ".git" not in p.relative_to(self.copy).parts}

    def release(self, *args):
        self.assertTrue(RELEASE_SH.is_file(), "scripts/release.sh is missing")
        before = self.snapshot()
        proc = run(["bash", str(self.copy / "scripts/release.sh"), VERSION, *[str(a) for a in args]],
                   cwd=self.copy, timeout=120)
        return proc, before, self.snapshot()

    def roadmap(self) -> list:
        return (self.copy / "ROADMAP.md").read_text().splitlines()

    @staticmethod
    def rows_under_heading(lines: list) -> list:
        start = lines.index(HEADING)
        end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        return [line for line in lines[start + 1:end] if line.startswith("|")]


class ShouldsFile(ShouldsTestCase):
    def test_one_row_is_added_with_its_issue_url_and_the_already_listed_should_is_skipped(self):
        proc, before, after = self.release("--shoulds", self.shoulds)
        self.assertEqual(proc.returncode, 0, output(proc))
        rows = self.rows_under_heading(self.roadmap())
        added = [r for r in rows if NEW_URL in r]
        self.assertEqual(len(added), 1, rows)
        self.assertIn("R7", added[0])
        self.assertIn("Harvest learnings across repos", added[0])
        self.assertEqual(sum(LISTED_URL in line for line in self.roadmap()), 1, "the listed Should was added again")
        self.assertEqual(len(rows), 4, rows)

    def test_every_earlier_roadmap_line_is_kept_in_its_place(self):
        proc, _, _ = self.release("--shoulds", self.shoulds)
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertIn(NEW_URL, (self.copy / "ROADMAP.md").read_text())
        kept = [line for line in self.roadmap() if line in ROADMAP_BEFORE.splitlines()]
        self.assertEqual(kept, ROADMAP_BEFORE.splitlines())

    def test_nothing_else_changes_but_the_changelog_heading_stamp_and_the_manifest_versions(self):
        proc, before, after = self.release("--shoulds", self.shoulds)
        self.assertEqual(proc.returncode, 0, output(proc))
        changed = {name for name in set(before) | set(after) if before.get(name) != after.get(name)}
        self.assertEqual(changed - STAMPABLE, {"ROADMAP.md"})
        old, new = before["CHANGELOG.md"].decode().splitlines(), after["CHANGELOG.md"].decode().splitlines()
        diff = [(a, b) for a, b in zip(old, new) if a != b]
        self.assertEqual(len(old), len(new))
        self.assertEqual(len(diff), 1)
        self.assertEqual(diff[0][0], f"## {VERSION}")
        self.assertRegex(diff[0][1], rf"^## {re.escape(VERSION)} - \d{{4}}-\d{{2}}-\d{{2}}$")

    def test_a_roadmap_without_the_section_gets_it_at_the_end_with_every_should(self):
        (self.copy / "ROADMAP.md").write_text("# Roadmap\n\n- A dashboard.\n")
        self.git("commit", "-qam", "roadmap")
        proc, _, _ = self.release("--shoulds", self.shoulds)
        self.assertEqual(proc.returncode, 0, output(proc))
        lines = self.roadmap()
        self.assertEqual(lines[:3], ["# Roadmap", "", "- A dashboard."])
        self.assertEqual(lines.count(HEADING), 1)
        self.assertGreater(lines.index(HEADING), 2)
        rows = [r for r in self.rows_under_heading(lines) if LISTED_URL in r or NEW_URL in r]
        self.assertEqual(len(rows), 2, rows)

    def test_a_missing_roadmap_is_created_with_the_section_and_the_rows(self):
        (self.copy / "ROADMAP.md").unlink()
        self.git("commit", "-qam", "no roadmap")
        proc, _, _ = self.release("--shoulds", self.shoulds)
        self.assertEqual(proc.returncode, 0, output(proc))
        rows = self.rows_under_heading(self.roadmap())
        self.assertEqual(len([r for r in rows if LISTED_URL in r or NEW_URL in r]), 2, rows)

    def test_comment_and_blank_lines_of_the_file_are_not_copied(self):
        proc, _, _ = self.release("--shoulds", self.shoulds)
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertIn(NEW_URL, (self.copy / "ROADMAP.md").read_text())
        self.assertNotIn("unbuilt Shoulds at this release", (self.copy / "ROADMAP.md").read_text())

    def test_a_second_run_with_the_same_file_adds_nothing(self):
        self.release("--shoulds", self.shoulds)
        text = (self.copy / "ROADMAP.md").read_text()
        for url in (LISTED_URL, NEW_URL):
            self.assertEqual(text.count(url), 1)
        (self.copy / "CHANGELOG.md").write_text(CHANGELOG)
        proc, _, _ = self.release("--shoulds", self.shoulds)
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertEqual((self.copy / "ROADMAP.md").read_text(), text)


class DryRun(ShouldsTestCase):
    def test_dry_run_changes_no_file_and_reports_the_version_and_the_should_it_would_move(self):
        proc, before, after = self.release("--shoulds", self.shoulds, "--dry-run")
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertEqual(after, before)
        self.assertEqual(self.git("status", "--porcelain").stdout.strip(), "")
        self.assertIn(VERSION, proc.stdout)
        line = next((l for l in proc.stdout.splitlines() if NEW_URL in l), None)
        self.assertIsNotNone(line, proc.stdout)
        self.assertIn("R7", line)

    def test_dry_run_does_not_report_a_should_whose_issue_is_already_listed(self):
        proc, _, _ = self.release("--shoulds", self.shoulds, "--dry-run")
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertNotIn(LISTED_URL, proc.stdout)

    def test_dry_run_with_no_shoulds_file_changes_no_file(self):
        proc, before, after = self.release("--dry-run")
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertEqual(after, before)


class Refusals(ShouldsTestCase):
    def test_a_malformed_line_is_refused_naming_the_file_and_the_line_and_no_file_changes(self):
        self.shoulds.write_text(f"R7 | Harvest learnings across repos | {NEW_URL}\nthis line has no separators\n")
        proc, before, after = self.release("--shoulds", self.shoulds)
        self.assertEqual(proc.returncode, 65, output(proc))
        self.assertEqual(after, before)
        self.assertIn(str(self.shoulds), output(proc))
        self.assertIn("2", output(proc))

    def test_a_line_without_an_issue_url_is_refused_and_no_file_changes(self):
        self.shoulds.write_text("R7 | Harvest learnings across repos | #42\n")
        proc, before, after = self.release("--shoulds", self.shoulds)
        self.assertEqual(proc.returncode, 65, output(proc))
        self.assertEqual(after, before)

    def test_an_unreadable_file_is_refused_with_exit_66_and_no_file_changes(self):
        proc, before, after = self.release("--shoulds", self.copy.parent / "no-such-file.txt")
        self.assertEqual(proc.returncode, 66, output(proc))
        self.assertEqual(after, before)

    def test_the_shoulds_option_without_a_file_is_a_usage_error(self):
        proc, before, after = self.release("--shoulds")
        self.assertEqual(proc.returncode, 64, output(proc))
        self.assertEqual(after, before)


class ScanOfTheSpecs(ShouldsTestCase):
    def prd(self, text: str = PRD, origin: str | None = "https://github.com/michtio/laravel-claude-skills.git"):
        spec = self.copy / "internal-docs/specs/2026-12-03-learning-loop-and-updates"
        spec.mkdir(parents=True)
        (spec / "prd.md").write_text(text)
        if origin:
            self.git("remote", "add", "origin", origin)
        self.git("add", "-f", "-A")
        self.git("commit", "-qm", "specs")

    def test_without_a_shoulds_file_each_should_with_a_not_built_link_moves_and_nothing_else_does(self):
        self.prd()
        proc, _, _ = self.release()
        self.assertEqual(proc.returncode, 0, output(proc))
        rows = self.rows_under_heading(self.roadmap())
        by_url = {url: [r for r in rows if url in r] for url in (SCAN_URL, NEW_URL)}
        self.assertEqual({url: len(r) for url, r in by_url.items()}, {SCAN_URL: 1, NEW_URL: 1})
        self.assertIn("R8", by_url[SCAN_URL][0])
        self.assertIn("Reuse the queue across worktrees", by_url[SCAN_URL][0])
        self.assertIn("R9", by_url[NEW_URL][0])
        self.assertIn("Offer a copyable chain for other repos", by_url[NEW_URL][0])
        self.assertEqual(sum(LISTED_URL in line for line in self.roadmap()), 1, "a listed Should was added again")
        self.assertEqual(len(rows), 5, rows)

    def test_a_hash_link_with_an_origin_that_is_not_github_is_refused_and_no_file_changes(self):
        self.prd(origin="https://example.invalid/team/repo.git")
        proc, before, after = self.release()
        self.assertEqual(proc.returncode, 65, output(proc))
        self.assertEqual(after, before)

    def test_a_shoulds_file_replaces_the_scan(self):
        self.prd()
        proc, _, _ = self.release("--shoulds", self.shoulds)
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertNotIn(SCAN_URL, (self.copy / "ROADMAP.md").read_text())


class NoShouldsNoRoadmapChange(ShouldsTestCase):
    def test_without_a_shoulds_file_or_specs_the_roadmap_is_left_alone(self):
        proc, before, after = self.release()
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertEqual(after["ROADMAP.md"], before["ROADMAP.md"])


if __name__ == "__main__":
    unittest.main()
