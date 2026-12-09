"""The gate writer's small rules: `php -l` only inside DDEV, a `Format:` line that names the type check and linter of
non-PHP gate files, the earlier locked tests a move or rewrite gate lists under Open, and no failure artifacts in the
gate commit.

R132 (AC241), rows 488, 503, 580, 582 and 507 of internal-docs/skills-gaps.md. Contract: tests/S12z/CONTRACT.md.

Each rule counts when ONE line (a paragraph, a bullet or a table row) of agents/laravel-gate-writer.md carries it by its
operative words. The agent file keeps 1 KB under its budget (tests/gate/test_builder_startup_headroom.py).

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_ddev_syntax_format_line_and_artifacts.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


class TheGateWritersSmallRules(unittest.TestCase):
    """R132, AC241 (rows 488, 503, 580, 582, 507)."""

    def test_syntax_checks_with_php_l_run_only_inside_ddev_like_every_php_command(self):
        line_in(self, agent(self, "laravel-gate-writer"), r"php -l", r"\bsyntax\b", r"\bDDEV\b", r"\bonly\b|\bnever\b",
                label="`php -l` syntax checks run only inside DDEV, like every PHP command")

    def test_the_format_line_names_the_type_check_and_linter_of_non_php_gate_files(self):
        line_in(self, agent(self, "laravel-gate-writer"), r"`?Format:`?", r"\btype[- ]?check\w*", r"\blinters?\b|\blint\b",
                r"non-PHP", label="the `Format:` line also names the project's type check and linter for non-PHP gate files")

    def test_a_gate_that_moves_or_rewrites_a_section_lists_every_earlier_locked_test_that_pins_the_old_text(self):
        line_in(self, agent(self, "laravel-gate-writer"), r"\bOpen\b", r"\bearlier\b", r"\blocked tests?\b",
                r"\bpins?\b|\bpinned\b|\bpinning\b", r"old (text|wording|format)", r"\bmov\w+|\brewrit\w+|\brewrote\b",
                label="a gate that moves or rewrites a section or a format lists under Open every earlier locked test "
                      "that pins the old text")

    def test_the_gate_commit_holds_no_failure_artifacts(self):
        line_in(self, agent(self, "laravel-gate-writer"), r"failure artifacts?", r"\bscreenshots?\b", r"\bcommit\w*",
                r"\bnever\b|\bno\b|\bnot\b",
                label="the gate commit holds no failure artifacts (screenshots, runner output folders)")


if __name__ == "__main__":
    unittest.main()
