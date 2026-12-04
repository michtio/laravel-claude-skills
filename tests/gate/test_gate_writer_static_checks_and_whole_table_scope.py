"""The gate writer runs PHPStan and Pint on every gate file before it commits, and reads a dependency's write path before
pinning a whole-table comparison.

R112 (AC217) and R113 (AC218), rows 566 and 567 of internal-docs/skills-gaps.md. Contract: tests/S12x/CONTRACT.md.

Rules of agents/laravel-gate-writer.md, each counted when ONE line (a paragraph, a bullet or a table row) carries it by
its operative words; the wording around them is the builder's:
- PHPStan and Pint run on every gate file before the commit, and both results go in the report (AC217);
- a gate file that fails either check is not committed (AC217);
- before a whole-table comparison the writer reads the dependency's write path for the rows its seed creates, and scopes
  the comparison to rows that carry data, so rows written anonymously by design (decoys) cannot make a gate unpassable
  (AC218).

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_static_checks_and_whole_table_scope.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


class PhpstanAndPintRunOnEveryGateFileBeforeTheCommit(unittest.TestCase):
    """R112, AC217 (row 566)."""

    def text(self):
        return agent(self, "laravel-gate-writer")

    def test_phpstan_and_pint_run_on_every_gate_file_before_the_commit(self):
        line_in(self, self.text(), r"\bphpstan\b", r"\bpint\b", r"(every|each) gate files?", r"\bbefore\b", r"\bcommit",
                label="PHPStan and Pint run on every gate file before the commit")

    def test_both_results_go_in_the_report(self):
        line_in(self, self.text(), r"\bphpstan\b", r"\bpint\b", r"\b(report|hand-?back)\b", r"\bresults?\b",
                label="the report carries both the PHPStan result and the Pint result")

    def test_a_gate_file_that_fails_either_check_is_not_committed(self):
        line_in(self, self.text(), r"\bphpstan\b", r"\bpint\b", r"\bfail\w*", r"\b(not|never|n't) commit\w*",
                label="a gate file that fails PHPStan or Pint is not committed")


class AWholeTableComparisonIsScopedToRowsThatCarryData(unittest.TestCase):
    """R113, AC218 (row 567)."""

    def text(self):
        return agent(self, "laravel-gate-writer")

    def test_the_dependencys_write_path_is_read_before_a_whole_table_comparison_is_pinned(self):
        line_in(self, self.text(), r"(whole|entire)[- ]table", r"\bwrite path", r"\bdependenc\w+", r"\bread\w*",
                r"\bbefore\b",
                label="before pinning a whole-table comparison, read the dependency's write path for the rows its seed creates")

    def test_the_comparison_is_scoped_to_rows_that_carry_data(self):
        line_in(self, self.text(), r"(whole|entire)[- ]table", r"\bscope\w*", r"\brows?\b", r"\bcarr(y|ies|ying)\b",
                r"\bdata\b",
                label="the whole-table comparison is scoped to the rows that carry data")

    def test_rows_a_dependency_writes_anonymously_never_make_a_gate_unpassable(self):
        line_in(self, self.text(), r"\b(anonymous\w*|decoys?)\b", r"\bdependenc\w+", r"(whole|entire)[- ]table",
                label="rows a dependency writes anonymously by design (decoys) are left out of a whole-table comparison")


if __name__ == "__main__":
    unittest.main()
