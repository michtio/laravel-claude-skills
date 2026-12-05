"""The gate writer probes passability in a named git-ignored directory inside the project and removes it, the builder
checks for a leftover probe at hand-back, and the gated-build docs name the resume path when a gate is committed and the
gate writer stopped.

R119 (AC224), rows 572 and 577 of internal-docs/skills-gaps.md. Contract: tests/S12y/CONTRACT.md.

Each rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words; the wording around
them is the author's:
- gate writer: the probe goes in `internal-docs/.gate-probe/` (or the project's own ignored scratch path), a git-ignored
  directory inside the project, never under /tmp; and the probe is removed before the hand-back;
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


class TheGateWriterProbesInANamedIgnoredDirectoryInsideTheProject(unittest.TestCase):
    """R119, AC224 (row 572)."""

    def text(self):
        return agent(self, "laravel-gate-writer")

    def test_the_probe_goes_in_the_gate_probe_directory_inside_the_project_never_under_tmp(self):
        line_in(self, self.text(), r"internal-docs/\.gate-probe", r"/tmp", r"\bnever\b", r"\bprobe\b",
                r"git-?ignored|ignored (path|directory|scratch)",
                label="the probe goes in internal-docs/.gate-probe/ (or the project's own ignored scratch path), "
                      "a git-ignored directory inside the project, never under the system temp directory")

    def test_the_probe_directory_is_removed_before_the_hand_back(self):
        line_in(self, self.text(), r"\bremov\w+", r"\bprobe\b", r"\bbefore\b", r"hand-?back", r"\.gate-probe|probe (directory|dir|path)",
                label="the probe directory is removed before the hand-back")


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
