"""The gated-build orchestration docs say a headless run is finished only when its process exits, not at its first
`result` event.

R120 (AC225), row 570 of internal-docs/skills-gaps.md. Contract: tests/S12y/CONTRACT.md.

The rule counts when ONE line (a paragraph, a bullet or a table row) of the gated-build docs (the laravel-gated-build
skill and docs/outside-builders.md) carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_headless_run_ends_at_process_exit.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gated_build_docs import gated_build_docs  # noqa: E402
from skill_content import line_in  # noqa: E402


class AHeadlessRunEndsWhenItsProcessExits(unittest.TestCase):
    """R120, AC225 (row 570)."""

    def test_a_headless_run_is_finished_only_when_its_process_exits_never_at_its_first_result_event(self):
        line_in(self, gated_build_docs(self), r"\bheadless\b", r"\bprocess\b[^.;]{0,40}\bexit\w*|\bexit\w*[^.;]{0,40}\bprocess\b",
                r"`?result`? events?", r"\bfirst\b", r"\b(only|never|not)\b",
                label="a headless run is finished only when its process exits, not at its first `result` event")


if __name__ == "__main__":
    unittest.main()
