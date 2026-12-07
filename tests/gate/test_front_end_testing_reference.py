"""The front-end testing reference of `laravel-gated-build`, and the pointers to it from the gate writer and the builder.

A field build of an Inertia and Vue app found that the pack said nothing about how to test a front end: which tools,
how a component's keyboard behavior is pinned, when a jsdom test is enough, and how the browser runs inside DDEV. The
pack ships no testing skill of its own and Boost's testing skill is not the pack's to edit, so the reference lives
beside the gated-build procedures.

Requirement R91 (AC196).
Contract: tests/S12t/CONTRACT.md.

Each rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words, as in the
earlier skill gates. Where the reference is missing every rule fails with its own label, never with a bootstrap error.

Run: python3 -m unittest tests.gate.test_front_end_testing_reference -v
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from builder_procedures import REFERENCE as BUILDER_PROCEDURES  # noqa: E402
from skill_content import REPO, SKILLS, agent, line_in, read  # noqa: E402
from test_skill_content_hygiene import FIELD_TEST_NAMES  # noqa: E402

REFERENCE = SKILLS / "laravel-gated-build/references/front-end-testing.md"
KEYBOARD_COLUMNS = ["key", "focus before", "result", "focus after"]


def reference() -> str:
    return read(REFERENCE)


def table_rows(text: str) -> list:
    """The cells of every Markdown table row of the text (a line that starts with a pipe), lower-cased."""
    rows = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("|"):
            rows.append([cell.strip().strip("`*").lower() for cell in stripped.strip("|").split("|")])
    return rows


class TheReferenceExists(unittest.TestCase):
    """R91, AC196: the file is where the pack's other references are, and says something."""

    def test_the_front_end_testing_reference_is_shipped_with_laravel_gated_build(self):
        self.assertTrue(REFERENCE.is_file(), f"{REFERENCE.relative_to(REPO)} does not exist")
        self.assertGreater(len(reference().strip()), 0, "the reference is empty")


class TheReferenceNamesTheTools(unittest.TestCase):
    """R91, AC196: Vitest with @vue/test-utils, the Storybook Vitest addon, the accessibility addon."""

    def test_it_names_vitest_with_vue_test_utils_for_component_tests(self):
        line = line_in(self, reference(), r"\bVitest\b", r"@vue/test-utils",
                       label="component tests are Vitest tests that mount Vue components with @vue/test-utils")
        self.assertRegex(line, r"(?i)\b(mount|component)s?\b", "the line says what @vue/test-utils is for")

    def test_it_names_the_storybook_vitest_addon(self):
        line_in(self, reference(), r"\bStorybook\b", r"\bVitest\b", r"\baddon\b",
                label="the Storybook Vitest addon runs the stories as Vitest tests")

    def test_it_names_the_accessibility_addon_with_zero_violations_in_light_and_dark(self):
        line_in(self, reference(), r"\b(accessibility|a11y)\b", r"\baddon\b", r"\b(0|zero) violations\b", r"\blight\b", r"\bdark\b",
                label="the accessibility addon must report 0 violations in light and dark")


class TheReferenceGivesAKeyboardTable(unittest.TestCase):
    """R91, AC196: a keyboard table per interactive component: key, focus before, result, focus after."""

    def test_it_says_each_interactive_component_gets_its_own_keyboard_table(self):
        line_in(self, reference(), r"\bkeyboard\b", r"\btable\b", r"\b(per|each|every) interactive component\b",
                label="each interactive component gets a keyboard table")

    def test_it_shows_the_table_with_its_four_columns_in_order_and_one_row(self):
        rows = table_rows(reference())
        headers = [i for i, row in enumerate(rows) if row[:4] == KEYBOARD_COLUMNS]
        self.assertTrue(headers, "no table row has the columns key, focus before, result, focus after, in that order")
        body = rows[headers[0] + 1:]
        separator = [cell for cell in body[0] if cell] if body else []
        self.assertTrue(separator and all(re.fullmatch(r":?-+:?", cell) for cell in separator),
                        "the table has no separator row under its header")
        data = [row for row in body[1:] if len(row) >= 4 and row[0] and not re.fullmatch(r":?-+:?", row[0])]
        self.assertTrue(data, "the keyboard table shows no example row that names a key")


class TheReferenceSaysWhereTestsRun(unittest.TestCase):
    """R91, AC196: jsdom against Vitest browser mode, and DDEV with Playwright's Chromium."""

    def test_it_says_when_to_use_jsdom_and_when_vitest_browser_mode(self):
        line_in(self, reference(), r"\bjsdom\b", r"\bbrowser mode\b", r"\b(when|use|choose|instead|only)\b",
                label="when to use jsdom and when to use Vitest browser mode")

    def test_it_runs_everything_through_ddev_with_playwrights_chromium_in_the_web_container(self):
        line_in(self, reference(), r"\bDDEV\b", r"\bPlaywright\b", r"\bChromium\b", r"\bweb container\b",
                label="everything runs through DDEV, with Playwright's Chromium installed in the web container")


class TheReferenceIsNeutral(unittest.TestCase):
    """R91, AC196: the pack's neutral-wording check: no team, client or vendor names."""

    def test_the_reference_names_no_field_test_project_or_vendor(self):
        self.assertTrue(REFERENCE.is_file(), "the reference does not exist, so there is nothing to check")
        match = FIELD_TEST_NAMES.search(reference())
        self.assertIsNone(match, "the reference names a field-test project or vendor")

    def test_the_reference_passes_the_deny_list_check_where_the_list_exists(self):
        self.assertTrue(REFERENCE.is_file(), "the reference does not exist, so there is nothing to check")
        deny_list = REPO / "internal-docs/deny-list.txt"
        if not deny_list.is_file():
            return  # a public clone or CI has no deny list; the check script skips the same way
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "front-end-testing.md"
            copy.write_text(reference(), encoding="utf-8")
            run = subprocess.run([sys.executable, str(REPO / "scripts/check_deny_list.py"), "--root", tmp, "--list", str(deny_list)],
                                 capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, "the reference names a deny-listed term (the term is not echoed here)")


class ThePointersToTheReference(unittest.TestCase):
    """R91, AC196: the gate writer and the builder point to the reference for a front-end slice.

    The gate writer's pointer goes in agents/laravel-gate-writer.md (it has the room: at least 1 KB must stay free
    under its budget, which the budget gate pins). The builder's pointer goes in the on-demand reference
    builder-procedures.md, since agents/laravel-builder.md sits at its startup limit (the budget gate pins that too)."""

    def test_the_gate_writer_points_to_the_reference_for_a_front_end_slice(self):
        line = line_in(self, agent(self, "laravel-gate-writer"), r"front-end-testing\.md", r"laravel-gated-build", r"resources/js|front[- ]end",
                       label="the gate writer reads references/front-end-testing.md of laravel-gated-build for a slice whose layers include resources/js/**")
        self.assertRegex(line, r"\.claude/skills/", "where Boost installs it, as the builder's pointer says")

    def test_the_builder_procedures_point_to_the_reference_for_a_front_end_slice(self):
        self.assertTrue(BUILDER_PROCEDURES.is_file(), "builder-procedures.md is missing")
        line_in(self, read(BUILDER_PROCEDURES), r"front-end-testing\.md", r"\bVitest\b",
                label="builder-procedures.md sends the builder to front-end-testing.md when the gate holds Vitest tests")


if __name__ == "__main__":
    unittest.main()
