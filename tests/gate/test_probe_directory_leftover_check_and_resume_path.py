"""The gate writer never puts a probe in a copy under internal-docs/ or /tmp and reverts what it probed with, the builder
checks for a leftover probe at hand-back, and the gated-build docs name the resume path when a gate is committed and the
gate writer stopped.

R119 (AC224), rows 572 and 577 of internal-docs/skills-gaps.md. Contract: tests/S12y/CONTRACT.md.
Amended by R134 (tests/S12aa/CONTRACT.md, Round 2): the `.gate-probe` directory is gone; the two gate-writer tests now pin
the old route forbidden and the probe reverted.

Each rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words; the wording around
them is the author's:
- gate writer: a probe is never made in a copy, under `internal-docs/` or /tmp; and a probe is reverted, with `git status`
  clean, before the commit;
- builder (agent file plus builder-procedures.md): at hand-back it checks for a leftover probe;
- gated-build docs (the laravel-gated-build skill and docs/outside-builders.md): when the gate is committed and the gate
  writer stopped, resume without a new gate writer, after reading every gate file.

Run: python3 -m unittest discover -s tests/gate -p 'test_probe_directory_leftover_check_and_resume_path.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from builder_procedures import builder_rules  # noqa: E402
from gated_build_docs import gated_build_docs  # noqa: E402
from skill_content import agent, line_in  # noqa: E402


class TheGateWriterNeverProbesInACopyAndLeavesNothingBehind(unittest.TestCase):
    """R119, AC224 (row 572); R134."""

    def text(self):
        return agent(self, "laravel-gate-writer")

    def test_a_probe_is_never_made_in_a_copy_under_internal_docs_or_tmp(self):
        line_in(self, self.text(), r"internal-docs/", r"/tmp", r"\b(never|forbid\w*)\b", r"\bprobe\b", r"\bcopy\b",
                r"not at all", label="a probe is never made in a copy of the repository, under internal-docs/ or /tmp "
                                     "or anywhere else: it runs in the checkout itself or not at all")

    def test_a_probe_is_reverted_and_git_status_is_clean_before_the_commit(self):
        line_in(self, self.text(), r"\bprobe\b", r"\bnever committed\b", r"\brevert\w*", r"git status", r"before the commit",
                label="a probe is never committed: it is reverted and `git status` is clean before the commit")


class TheBuilderChecksForALeftoverProbeAtHandBack(unittest.TestCase):
    """R119, AC224 (row 572)."""

    def test_the_builder_checks_for_a_leftover_probe_at_hand_back(self):
        line_in(self, builder_rules(self), r"\bleftover\b", r"\bprobe\b", r"hand-?back", r"\.gate-probe|probe (directory|dir|path)",
                r"\bcheck\w*",
                label="at hand-back the builder checks for a leftover gate probe (internal-docs/.gate-probe/)")


class TheGatedBuildDocsNameTheResumePath(unittest.TestCase):
    """R119, AC224 (row 577)."""

    def test_a_committed_gate_with_a_stopped_gate_writer_resumes_without_a_new_gate_writer(self):
        line_in(self, gated_build_docs(self), r"\bresum\w+", r"gate (is |was )?committed|committed gate", r"\bgate[- ]writer\b",
                r"\b(stopped|stops)\b", r"\b(no|never|not|without)\b[^.;]{0,60}\b(new|second|another|fresh)\b[^.;]{0,30}gate[- ]writer",
                label="when a gate is committed and the gate writer stopped, resume with no new gate writer")

    def test_every_gate_file_is_read_before_the_resume(self):
        line_in(self, gated_build_docs(self), r"\bresum\w+", r"\bread\w*\b[^.;]{0,60}\b(every|each|all) gate files?\b",
                r"\b(first|before)\b", r"\bgate[- ]writer\b",
                label="a resume reads every gate file first")


if __name__ == "__main__":
    unittest.main()
