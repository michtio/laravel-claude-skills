"""Suite isolation is judged on a `DB_DATABASE` pin the process environment cannot beat. PHPUnit writes a `<server>`
pin into `$_SERVER`, which Laravel reads first, while a forced `<env>` pin only reaches `putenv()` and `$_ENV`, so a
`DB_DATABASE` the process carries (a DDEV `web_environment` entry, a shell export) wins over it. A forced `<env>` pin
alone is therefore not isolation: the suite is isolated when a `<server>` pin (twin) pins `DB_DATABASE`, or when the
forced `<env>` pin goes with a check that DDEV's `web_environment` and the shell set no `DB_DATABASE`.

Requirement R46 (AC82). A found defect from the S12j gate (gaps row 398's precedence), ruled for this slice by the
orchestrator 2026-11-29 (decisions log). Every agent that judges isolation before running tests carries the rule:
the builder, the gate writer, the reviewer, the deep reviewer and the debugger.
Contract: tests/S12j/CONTRACT.md, section 9.

A rule counts only when one paragraph or bullet of the agent file carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_isolation_pins_the_process_env_cannot_beat.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402

AGENTS = ("laravel-builder", "laravel-gate-writer", "laravel-reviewer", "laravel-reviewer-deep", "laravel-debugger")


class IsolationPinTheProcessEnvCannotBeat(unittest.TestCase):
    """R46, AC82: a forced <env> DB_DATABASE pin alone is not isolation; a <server> twin, or the forced pin plus a
    check that DDEV's web_environment and the shell set no DB_DATABASE, is."""

    def assert_rule(self, stem: str) -> None:
        line = line_in(self, agent(self, stem), r"\bDB_DATABASE\b", r"<server\b", r"\bweb_environment\b",
                       label=f"agents/{stem}.md: a forced <env> DB_DATABASE pin alone is not isolation; a <server> "
                             "twin, or the forced pin plus a check that DDEV's web_environment and the shell set no "
                             "DB_DATABASE")
        self.assertRegex(line, r"(?i)\bforce", "the forced <env> pin is named")
        self.assertRegex(line, r"(?i)\b(shell|process env)", "the shell or process environment is checked too")
        self.assertRegex(line, r"(?i)\balone\b|\bnot enough\b|\bnot isolated\b|\bnot by itself\b",
                         "a forced <env> pin alone is not isolation")

    def test_the_builder_judges_isolation_on_a_pin_the_process_env_cannot_beat(self):
        self.assert_rule("laravel-builder")

    def test_the_gate_writer_judges_isolation_on_a_pin_the_process_env_cannot_beat(self):
        self.assert_rule("laravel-gate-writer")

    def test_the_reviewer_judges_isolation_on_a_pin_the_process_env_cannot_beat(self):
        self.assert_rule("laravel-reviewer")

    def test_the_deep_reviewer_judges_isolation_on_a_pin_the_process_env_cannot_beat(self):
        self.assert_rule("laravel-reviewer-deep")

    def test_the_debugger_judges_isolation_on_a_pin_the_process_env_cannot_beat(self):
        self.assert_rule("laravel-debugger")


if __name__ == "__main__":
    unittest.main()
