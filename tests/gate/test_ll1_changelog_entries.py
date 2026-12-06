"""AC18 (R19): the changelog follows the skill-pack rules: Highlights, then domain subheaders, one-sentence
past-tense entries ending in a period, no verb subheaders, no bold lead-ins, no dashes, at most 200 characters
before an optional PR link. `scripts/highlights_check.py --entries` fails naming the rule; the pack's own
Unreleased section passes.

Contract: tests/gate/CONTRACT.md, section LL1.2. Dashes are written as escapes so this file holds none.
"""
from __future__ import annotations

import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll1_support import (CHANGELOG, EM, EN, FIXTURES, HIGHLIGHTS_CHECK, changelog, output,  # noqa: E402
                         release_section, run_python, section, unreleased)

PR = "([#12](https://github.com/michtio/laravel-claude-skills/pull/12))"
ISSUE = "([#7](https://github.com/michtio/laravel-claude-skills/issues/7))"
GOOD = "- Added a reference for building from a static prototype."

# rule -> an entry line that breaks it.
BAD_ENTRIES = {
    "bold-lead-in": "- **Pitfalls**: added the pitfalls skill.",
    "no-final-period": "- Added a reference for building from a static prototype",
    "dash": f"- Added a reference {EM} for building from a static prototype.",
    "too-long": "- Added " + "a" * 195 + ".",
    "two-line-entry": GOOD + "\n  It also ships a marker helper.",
    "link-not-last": f"- Added a reference {PR} for building from a static prototype.",
    "imperative-verb": "- Add a reference for building from a static prototype.",
}


class EntryRules(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, text: str, *options, script: Path = HIGHLIGHTS_CHECK):
        self.assertTrue(script.is_file(), "scripts/highlights_check.py is missing")
        path = self.dir / "CHANGELOG.md"
        path.write_text(text)
        return run_python(script, *options, path)

    def entries(self, text: str):
        return self.check(text, "--entries")

    def assert_rule(self, proc, version: str, rule: str):
        out = output(proc)
        self.assertEqual(proc.returncode, 1, out)
        self.assertRegex(out, rf"{re.escape(version)}: {re.escape(rule)}:", f"the output does not name {rule} for {version}\n{out}")

    def test_each_broken_entry_rule_fails_naming_the_rule_in_a_released_section(self):
        for rule, entry in BAD_ENTRIES.items():
            with self.subTest(rule=rule):
                self.assert_rule(self.entries(changelog(release_section(entry))), "1.0.0", rule)

    def test_each_broken_entry_rule_fails_naming_the_rule_in_the_unreleased_section(self):
        for heading in ("## Unreleased", "## [Unreleased]"):
            for rule, entry in BAD_ENTRIES.items():
                with self.subTest(heading=heading, rule=rule):
                    text = changelog(unreleased("### Skills\n\n" + entry + "\n\n", heading=heading))
                    self.assert_rule(self.entries(text), "Unreleased", rule)

    def test_an_em_dash_and_an_en_dash_both_fail(self):
        for dash in (EM, EN):
            with self.subTest(dash=repr(dash)):
                self.assert_rule(self.entries(changelog(release_section(f"- Added a thing {dash} and another."))),
                                 "1.0.0", "dash")

    def test_every_verb_subheader_fails_in_any_case(self):
        for name in ("Added", "Changed", "Fixed", "added", "FIXED"):
            with self.subTest(heading=name):
                text = changelog(section("1.0.0", entries=f"### {name}\n\n{GOOD}\n\n"))
                self.assert_rule(self.entries(text), "1.0.0", "verb-subheader")

    def test_a_subheader_that_is_not_a_known_domain_fails(self):
        text = changelog(section("1.0.0", entries=f"### Miscellany\n\n{GOOD}\n\n"))
        self.assert_rule(self.entries(text), "1.0.0", "unknown-subheader")

    def test_the_four_domains_pass(self):
        for domain in ("Skills", "Agents", "Setup", "Installation and updates"):
            with self.subTest(domain=domain):
                proc = self.entries(changelog(section("1.0.0", entries=f"### {domain}\n\n{GOOD}\n\n")))
                self.assertEqual(proc.returncode, 0, output(proc))

    def test_a_domain_named_in_the_contributing_docs_passes_and_another_still_fails(self):
        tree = self.dir / "pack"
        (tree / "scripts").mkdir(parents=True)
        (tree / "docs").mkdir()
        self.assertTrue(HIGHLIGHTS_CHECK.is_file(), "scripts/highlights_check.py is missing")
        shutil.copy(HIGHLIGHTS_CHECK, tree / "scripts/highlights_check.py")
        (tree / "docs/contributing.md").write_text(
            "# Contributing\n\n<!-- changelog-domains -->\n- Evals\n<!-- /changelog-domains -->\n")
        for heading, code in (("Evals", 0), ("Miscellany", 1)):
            with self.subTest(heading=heading):
                path = tree / "CHANGELOG.md"
                path.write_text(changelog(section("1.0.0", entries=f"### {heading}\n\n{GOOD}\n\n")))
                proc = run_python(tree / "scripts/highlights_check.py", "--entries", path)
                self.assertEqual(proc.returncode, code, output(proc))

    def test_valid_entries_pass_with_or_without_a_pull_request_or_issue_link(self):
        lines = "\n".join([GOOD, f"{GOOD} {PR}", f"- Fixed a bug where the release notes ended early. {ISSUE}",
                           "- Setup now writes the gate command into the workflow."])
        proc = self.entries(changelog(unreleased("### Skills\n\n" + lines + "\n\n"), release_section(lines)))
        self.assertEqual(proc.returncode, 0, output(proc))

    def test_a_patch_section_with_a_flat_list_after_its_highlights_passes(self):
        text = ("## 1.0.1 - 2026-12-12\n\n### Highlights\n\n- Fixed: The hand-back check missed a line.\n\n"
                f"{GOOD}\n- Fixed a bug where the release notes ended early.\n\n")
        proc = self.entries(changelog(text))
        self.assertEqual(proc.returncode, 0, output(proc))

    def test_prose_and_a_warning_callout_after_a_blank_line_are_allowed(self):
        entries = f"> [!WARNING]\n> The agents file moved.\n\n### Agents\n\n{GOOD}\n\nA closing note.\n\n"
        proc = self.entries(changelog(section("1.0.0", entries=entries)))
        self.assertEqual(proc.returncode, 0, output(proc))

    def test_200_characters_pass_and_201_fail_with_or_without_a_link(self):
        ok = "- Added " + "a" * 193 + "."
        long = "- Added " + "a" * 194 + "."
        self.assertEqual(len(ok) - 2, 200)
        for suffix in ("", f" {PR}"):
            with self.subTest(suffix=suffix, length=200):
                proc = self.entries(changelog(release_section(ok + suffix)))
                self.assertEqual(proc.returncode, 0, output(proc))
            with self.subTest(suffix=suffix, length=201):
                self.assert_rule(self.entries(changelog(release_section(long + suffix))), "1.0.0", "too-long")

    def test_length_is_counted_in_characters_not_bytes(self):
        entry = "- Added " + "é" * 193 + "."
        self.assertEqual(len(entry) - 2, 200)
        proc = self.entries(changelog(release_section(entry)))
        self.assertEqual(proc.returncode, 0, output(proc))

    def test_each_imperative_verb_fails_and_a_past_tense_verb_or_now_passes(self):
        for verb in ("Add", "Adds", "Fix", "Fixes", "Update", "Remove", "Improve", "Change", "Rename", "Deprecate"):
            with self.subTest(verb=verb):
                self.assert_rule(self.entries(changelog(release_section(f"- {verb} the reference for prototypes."))),
                                 "1.0.0", "imperative-verb")
        for entry in ("- Added the reference for prototypes.", "- Setup now asks which servers to deny."):
            with self.subTest(entry=entry):
                proc = self.entries(changelog(release_section(entry)))
                self.assertEqual(proc.returncode, 0, output(proc))

    def test_a_section_without_highlights_still_fails_in_entries_mode(self):
        proc = self.entries(changelog(section("1.0.0", None)))
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("no `### Highlights` block", output(proc))

    def test_entry_rules_apply_only_with_the_entries_option(self):
        text = changelog(unreleased("### Added\n\n- **Bold** entry without a period\n\n"),
                         release_section(BAD_ENTRIES["dash"]))
        proc = self.check(text)
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertEqual(self.entries(text).returncode, 1)

    def test_sections_older_than_1_0_0_are_ignored_by_the_entry_rules(self):
        old = "## 0.9.0 - 2026-11-01\n\n### Added\n\n- **Old style** entries\n\n"
        proc = self.entries(changelog(release_section(GOOD), old))
        self.assertEqual(proc.returncode, 0, output(proc))

    def test_the_fixtures_behave_as_their_names_say(self):
        self.assertTrue(HIGHLIGHTS_CHECK.is_file(), "scripts/highlights_check.py is missing")
        proc = run_python(HIGHLIGHTS_CHECK, "--entries", FIXTURES / "changelog-valid.md")
        self.assertEqual(proc.returncode, 0, output(proc))
        proc = run_python(HIGHLIGHTS_CHECK, "--entries", FIXTURES / "changelog-invalid-entries.md")
        self.assertEqual(proc.returncode, 1, output(proc))
        for rule in ("verb-subheader", "bold-lead-in", "no-final-period"):
            self.assertIn(f"1.0.0: {rule}:", output(proc))


UNRELEASED_HEADING = re.compile(r"(?m)^## \[?Unreleased\]?\s*$")
VERB_HEADING = re.compile(r"(?mi)^###\s+(added|changed|fixed)\s*$")


class PackChangelog(unittest.TestCase):
    def test_the_changelog_has_an_unreleased_section_and_no_verb_subheader(self):
        text = CHANGELOG.read_text()
        self.assertRegex(text, UNRELEASED_HEADING, "CHANGELOG.md has no Unreleased section")
        self.assertIsNone(VERB_HEADING.search(text), "CHANGELOG.md still has a `### Added`, `### Changed` or `### Fixed` subheader")

    def test_the_unreleased_section_passes_the_entry_rules(self):
        self.assertTrue(HIGHLIGHTS_CHECK.is_file(), "scripts/highlights_check.py is missing")
        proc = run_python(HIGHLIGHTS_CHECK, "--entries", CHANGELOG)
        self.assertEqual(proc.returncode, 0, output(proc))

    def test_the_check_reads_the_real_unreleased_section(self):
        # A bad entry appended to the real Unreleased section must fail: the pass above is not vacuous.
        self.assertTrue(HIGHLIGHTS_CHECK.is_file(), "scripts/highlights_check.py is missing")
        text = CHANGELOG.read_text()
        match = UNRELEASED_HEADING.search(text)
        self.assertIsNotNone(match, "CHANGELOG.md has no Unreleased section")
        following = re.search(r"(?m)^## ", text[match.end():])
        end = match.end() + following.start() if following else len(text)
        bad = text[:end].rstrip("\n") + f"\n\n### Setup\n\n- Added a thing {EM} here.\n\n" + text[end:]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "CHANGELOG.md"
            path.write_text(bad)
            proc = run_python(HIGHLIGHTS_CHECK, "--entries", path)
        self.assert_failed_on_unreleased_dash(proc)

    def assert_failed_on_unreleased_dash(self, proc):
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertRegex(output(proc), r"Unreleased: dash:")


if __name__ == "__main__":
    unittest.main()
