"""A test asserts the literal text a view shows; every key a view uses exists in the language file.

R109 (AC214), row 556 of internal-docs/skills-gaps.md. Contract: tests/S12w/CONTRACT.md.

A test that builds its expected text from the same translation key as the view cannot catch a missing key: the lookup
returns the key itself, on both sides. Two rules, each in laravel-pitfalls/references/testing.md (with its Gap line, and
where internal-docs/ exists, a source line citing row 556 in its `## testing` section) and in
agents/laravel-review-checker.md. Each counts when ONE line (a paragraph, a bullet or a table row) carries it.

Run: python3 -m unittest discover -s tests/gate -p 'test_literal_text_assertions_and_missing_lang_keys.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in, note  # noqa: E402

ROW = 556
LITERAL = (r"\bliteral\b", r"translation key|\btrans\(|__\(|lang key", r"\bnever\b", r"\bassert\w*", r"\bview\b",
           r"\bsame\b")
LITERAL_LABEL = "a test asserts the literal text a view shows, never text built from the same translation key"
MISSING_KEY = (r"\b(every|each|all) (translation )?keys?\b", r"\bview\b", r"\bexists?\b|\bpresent\b|\bdefined\b",
               r"language files?|\blang/|translation files?")
MISSING_KEY_LABEL = "every key a view uses exists in the language file"


class ThePitfallsNameTheLiteralTextAssertionAndTheMissingKeyCheck(unittest.TestCase):
    """R109, AC214: laravel-pitfalls `testing`."""

    def test_the_testing_notes_say_to_assert_the_literal_text_never_text_built_from_the_same_key(self):
        note(self, *LITERAL, label=LITERAL_LABEL, row=ROW)

    def test_the_testing_notes_say_every_key_a_view_uses_exists_in_the_language_file(self):
        note(self, *MISSING_KEY, label=MISSING_KEY_LABEL, row=ROW)


class TheReviewCheckerNamesTheLiteralTextAssertionAndTheMissingKeyCheck(unittest.TestCase):
    """R109, AC214: laravel-review-checker."""

    def test_the_checker_flags_a_test_that_builds_its_expected_text_from_the_views_own_key(self):
        line_in(self, agent(self, "laravel-review-checker"), *LITERAL, label=LITERAL_LABEL)

    def test_the_checker_checks_that_every_key_a_view_uses_exists_in_the_language_file(self):
        line_in(self, agent(self, "laravel-review-checker"), *MISSING_KEY, label=MISSING_KEY_LABEL)


if __name__ == "__main__":
    unittest.main()
