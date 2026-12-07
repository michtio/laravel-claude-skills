"""Gate writer rules from a package's S3 and S11 rounds and the pack's S12k review: a Livewire fixture that touches the
session starts it, since `Livewire::test()` runs without middleware; a form-post enumeration comparison (status,
body, headers, cookie names) also compares the flashed session keys, since a redirect back with validation errors and
a redirect back with a status both answer 302 to the same Location; and a gate on a text rule about security pins the
rule's decision as phrases (the default branch, the condition, the refusal), since a gate that only checked the
symbols a rule named passed while the rule left its condition undefined.

Requirement R55 (AC102 to AC104). Gaps rows 413, 415 and 417.
Contract: tests/S12l/CONTRACT.md, section 3.

A rule counts only when one paragraph or bullet of agents/laravel-gate-writer.md carries it by its operative words
(the first such line).

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_livewire_sessions_flashed_keys_and_security_phrases.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


def gate_writer(test: unittest.TestCase) -> str:
    return agent(test, "laravel-gate-writer")


class LivewireFixturesStartTheSession(unittest.TestCase):
    """R55, AC102 (row 413): a Livewire fixture that touches the session starts it explicitly."""

    def test_a_livewire_fixture_that_touches_the_session_starts_it(self):
        line = line_in(self, gate_writer(self), r"\bLivewire\b", r"\bsession\b", r"->start\(\)",
                       label="a Livewire fixture that touches the session starts it explicitly "
                             "(app('session.store')->start()), since Livewire::test() runs without middleware")
        self.assertRegex(line, r"(?i)(withoutMiddleware|without (the )?middleware|without the web group)",
                         "the reason: Livewire's test harness runs without middleware")
        self.assertRegex(line, r"(?i)\b(fixture|test)", "the rule is about the test's own setup")


class FormPostEnumerationComparesFlashedKeys(unittest.TestCase):
    """R55, AC103 (row 415): a form-post enumeration comparison also compares the flashed session keys."""

    def test_a_form_post_enumeration_comparison_compares_the_flashed_session_keys(self):
        line = line_in(self, gate_writer(self), r"\bform", r"\benumerat", r"\bflash",
                       label="a form-post enumeration comparison also compares the flashed session keys, since both "
                             "redirects back answer the same 302")
        self.assertRegex(line, r"(?i)\bsession\b", "the flashed keys are session keys")
        self.assertRegex(line, r"(?i)\berrors\b", "a validation error flashes errors")
        self.assertRegex(line, r"(?i)\bstatus\b", "a success flashes a status")
        self.assertRegex(line, r"(?i)(\b302\b|\bredirect)", "both branches redirect back the same way")


class SecurityTextRulesPinTheirDecision(unittest.TestCase):
    """R55, AC104 (row 417): a gate on a security text rule pins its default and refusal as phrases."""

    def test_a_gate_on_a_security_text_rule_pins_the_decision_as_phrases(self):
        line = line_in(self, gate_writer(self), r"\bsecurity\b", r"\bphrases?\b", r"\bdefault\b",
                       label="a gate on a text rule about security pins the default branch, the condition and the "
                             "refusal as phrases, never only the symbols the rule names")
        self.assertRegex(line, r"(?i)\brefus", "the refusal branch is pinned")
        self.assertRegex(line, r"(?i)\bcondition\b", "the condition that picks the branch is pinned")
        self.assertRegex(line, r"(?i)\bsymbols?\b", "symbol presence alone is not enough")
        self.assertRegex(line, r"(?i)\b(never|not) only\b|\bonly\b.{0,40}\bnot enough\b",
                         "never only the symbols")


if __name__ == "__main__":
    unittest.main()
