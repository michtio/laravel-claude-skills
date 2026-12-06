"""AC16 (R17): every released changelog section opens with a valid `### Highlights` block of one to four `New:`,
`Improved:` or `Fixed:` bullets; `scripts/highlights_check.py` fails on an invalid one and `scripts/check.sh` runs it.

Contract: tests/gate/CONTRACT.md, section LL1.2 and LL1.3. The checker is run through its command line on
changelogs written to a temp directory, and on the fixtures under tests/gate/fixtures/ll1/.
"""
from __future__ import annotations

import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll1_support import (CHECK_SH, CHANGELOG, FIXTURES, HIGHLIGHTS_CHECK, REPO, S100, VALID_BLOCK,  # noqa: E402
                         changelog, output, run, run_python, section, unreleased)

# name -> (block lines for the 1.0.0 section or None for no block, a substring of the printed reason)
INVALID_BLOCKS = {
    "no block": (None, "no `### Highlights` block"),
    "empty block": ([], "0 bullets (1 to 4 allowed)"),
    "five bullets": ([f"Fixed: Bug number {n} was fixed in this release." for n in range(1, 6)],
                     "5 bullets (1 to 4 allowed)"),
    "bullet over 100 characters": (["New: " + S100[:-1] + "s."], "over 100 characters"),
    "bullet without a prefix": (["The update notice shows what changed, with a link to the release."],
                                "not a `- New: `"),
    "bullet with an unknown prefix": (["Added: The update notice shows what changed, with a link to the release."],
                                      "not a `- New: `"),
    "bullet without a final period": (["New: The update notice shows what changed, with a link to the release"],
                                      "does not end with a period"),
    "bullet with a backtick": (["New: The `highlights` check shows what changed."], "backtick"),
}

OLD_SECTION = "## 0.9.0 - 2026-11-01\n\n### Added\n\n- **Old style** entries before 1.0.0 are never checked\n\n"


class HighlightsChecker(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, text: str, *options):
        self.assertTrue(HIGHLIGHTS_CHECK.is_file(), "scripts/highlights_check.py is missing")
        path = self.dir / "CHANGELOG.md"
        path.write_text(text)
        return run_python(HIGHLIGHTS_CHECK, *options, path)

    def test_each_invalid_block_fails_naming_the_version_and_the_fault(self):
        for name, (block, reason) in INVALID_BLOCKS.items():
            with self.subTest(fault=name):
                proc = self.check(changelog(section("1.0.0", block), OLD_SECTION))
                self.assertEqual(proc.returncode, 1, f"accepted a section with: {name}\n{output(proc)}")
                self.assertIn("1.0.0", output(proc))
                self.assertIn(reason, output(proc))

    def test_a_valid_block_passes(self):
        proc = self.check(changelog(section("1.0.0", VALID_BLOCK), OLD_SECTION))
        self.assertEqual(proc.returncode, 0, output(proc))

    def test_a_one_bullet_and_a_four_bullet_block_pass_and_a_100_character_sentence_passes(self):
        for block in (["Fixed: The hand-back check missed a line."],
                      [f"Fixed: Bug number {n} was fixed in this release." for n in range(1, 5)],
                      ["Improved: " + S100]):
            with self.subTest(bullets=len(block)):
                proc = self.check(changelog(section("1.0.0", block)))
                self.assertEqual(proc.returncode, 0, output(proc))

    def test_a_prerelease_section_is_checked(self):
        proc = self.check(changelog(section("1.0.0-beta.1", None)))
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("1.0.0-beta.1", output(proc))

    def test_a_block_that_is_not_the_first_subsection_fails(self):
        text = "## 1.0.0 - 2026-12-10\n\n### Skills\n\n- Added a skill.\n\n### Highlights\n\n- New: A new skill.\n"
        proc = self.check(changelog(text))
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("no `### Highlights` block", output(proc))

    def test_prose_before_the_block_is_allowed(self):
        text = section("1.0.0", VALID_BLOCK).replace("\n\n### Highlights", "\n\nA short intro.\n\n### Highlights", 1)
        proc = self.check(changelog(text))
        self.assertEqual(proc.returncode, 0, output(proc))

    def test_later_versions_are_checked_numerically(self):
        for version in ("1.4.0", "1.100.0", "2.0.0"):
            with self.subTest(version=version):
                proc = self.check(changelog(section(version, None), section("1.0.0", VALID_BLOCK), OLD_SECTION))
                self.assertEqual(proc.returncode, 1, output(proc))
                self.assertIn(version, output(proc))

    def test_sections_older_than_1_0_0_and_the_unreleased_section_are_not_checked(self):
        proc = self.check(changelog(unreleased(), section("1.0.0", VALID_BLOCK), OLD_SECTION))
        self.assertEqual(proc.returncode, 0, output(proc))

    def test_a_file_or_path_name_in_a_bullet_fails_and_and_or_passes(self):
        named = {
            "markdown file": "New: The notice now reads the CHANGELOG.md of the installed pack.",
            "shell file": "Fixed: The release.sh script printed the wrong line at the end.",
            "python file": "Improved: The check in highlights_check.py runs before a release.",
            "json file": "Fixed: A broken plugin.json no longer stops the update notice.",
            "yml file": "New: The release-validation.yml workflow ends the notes with a link.",
            "path": "Improved: The scripts/release script now refuses an empty block.",
            "url": "New: Sponsor the pack at https://github.com/sponsors/michtio today.",
        }
        for name, line in named.items():
            with self.subTest(kind=name):
                proc = self.check(changelog(section("1.0.0", [line])))
                self.assertEqual(proc.returncode, 1, output(proc))
                self.assertIn("names a file or path", output(proc))
        proc = self.check(changelog(section("1.0.0", ["Fixed: The notice and/or the message showed twice."])))
        self.assertEqual(proc.returncode, 0, output(proc))

    def test_version_option_checks_only_that_section(self):
        text = changelog(section("1.1.0", None), section("1.0.0", VALID_BLOCK), OLD_SECTION)
        proc = self.check(text, "--version", "1.0.0")
        self.assertEqual(proc.returncode, 0, output(proc))
        proc = self.check(text, "--version", "1.1.0")
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("1.1.0", output(proc))
        proc = self.check(text, "--version", "0.9.0")
        self.assertEqual(proc.returncode, 0, output(proc))

    def test_version_option_fails_for_a_version_with_no_section(self):
        proc = self.check(changelog(section("1.0.0", VALID_BLOCK)), "--version", "1.2.0")
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("1.2.0", output(proc))

    def test_a_usage_error_or_an_unreadable_file_exits_2(self):
        self.assertTrue(HIGHLIGHTS_CHECK.is_file(), "scripts/highlights_check.py is missing")
        proc = run_python(HIGHLIGHTS_CHECK, "--version", "not-a-version", self.dir / "CHANGELOG.md")
        self.assertEqual(proc.returncode, 2, output(proc))
        proc = run_python(HIGHLIGHTS_CHECK, "--no-such-option")
        self.assertEqual(proc.returncode, 2, output(proc))
        proc = run_python(HIGHLIGHTS_CHECK, self.dir / "missing.md")
        self.assertEqual(proc.returncode, 2, output(proc))

    def test_the_fixtures_behave_as_their_names_say(self):
        self.assertTrue(HIGHLIGHTS_CHECK.is_file(), "scripts/highlights_check.py is missing")
        proc = run_python(HIGHLIGHTS_CHECK, FIXTURES / "changelog-valid.md")
        self.assertEqual(proc.returncode, 0, output(proc))
        proc = run_python(HIGHLIGHTS_CHECK, FIXTURES / "changelog-invalid-highlights.md")
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("1.0.0", output(proc))


class CheckShRunsTheChangelogChecks(unittest.TestCase):
    """check.sh fails on an invalid changelog: its lines run the checker, and each runs as its kind demands."""

    EXPECTED = (
        ("gate", ["python3", "scripts/highlights_check.py", "--entries", "CHANGELOG.md"]),
        ("gate", ["python3", "scripts/highlights_check.py", "--entries", "tests/gate/fixtures/ll1/changelog-valid.md"]),
        ("must_fail", ["python3", "scripts/highlights_check.py", "tests/gate/fixtures/ll1/changelog-invalid-highlights.md"]),
        ("must_fail", ["python3", "scripts/highlights_check.py", "--entries",
                       "tests/gate/fixtures/ll1/changelog-invalid-entries.md"]),
    )

    def wired(self) -> list:
        """(kind, pattern or None, command) for each gate or must_fail line that runs highlights_check.py."""
        found = []
        for line in CHECK_SH.read_text().splitlines():
            if "highlights_check.py" not in line or not line.startswith(("gate", "must_fail")):
                continue
            tokens = shlex.split(line)
            if tokens[0] == "gate":
                found.append(("gate", None, tokens[2:]))
            else:
                found.append(("must_fail", tokens[2], tokens[3:]))
        return found

    def test_check_sh_wires_the_checker_on_the_changelog_and_on_each_fixture(self):
        wired = {(kind, tuple(command)) for kind, _, command in self.wired()}
        for kind, command in self.EXPECTED:
            self.assertIn((kind, tuple(command)), wired, f"scripts/check.sh has no {kind} line running: {' '.join(command)}")

    def test_each_wired_line_runs_as_written_with_the_exit_code_of_its_kind(self):
        wired = self.wired()
        self.assertTrue(wired, "scripts/check.sh has no line running scripts/highlights_check.py")
        for kind, pattern, command in wired:
            with self.subTest(kind=kind, command=" ".join(command)):
                proc = run([sys.executable if command[0] == "python3" else command[0], *command[1:]], cwd=REPO)
                if kind == "gate":
                    self.assertEqual(proc.returncode, 0, output(proc))
                else:
                    self.assertEqual(proc.returncode, 1, output(proc))
                    self.assertIn(pattern, output(proc))

    def test_the_pack_changelog_passes_the_highlights_check(self):
        self.assertTrue(HIGHLIGHTS_CHECK.is_file(), "scripts/highlights_check.py is missing")
        proc = run_python(HIGHLIGHTS_CHECK, CHANGELOG)
        self.assertEqual(proc.returncode, 0, output(proc))


if __name__ == "__main__":
    unittest.main()
