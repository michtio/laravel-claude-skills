"""AC1 (R1): `scripts/handback_check.py` rejects a hand-back with no `Learnings:` line or two, and passes one with
`Learnings: none` or `Learnings: <text>`; `docs/brief-format.md` defines the line.

Contract: tests/gate/CONTRACT.md, section LL1.1. The hand-backs are built here in a temp directory so the locked
hand-back fixtures stay as they are.
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll1_support import BRIEF_DOC, HANDBACK_CHECK, output, run_python  # noqa: E402

BRIEF = "# Brief\n\nGate commit: none\n\n## R1: Greeting\n\nGiven a name, then it greets.\n"
BODY = ["Gate flow: builder-written (no gate tests for this slice)", "R1: PASS", "Builder: sample-builder"]


class LearningsLine(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.brief = self.dir / "brief.md"
        self.brief.write_text(BRIEF)

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, lines: list):
        self.assertTrue(HANDBACK_CHECK.is_file(), "scripts/handback_check.py is missing")
        path = self.dir / "handback.md"
        path.write_text("\n".join(lines) + "\n")
        return run_python(HANDBACK_CHECK, "--brief", self.brief, path)

    def test_a_hand_back_with_no_learnings_line_is_refused_naming_the_line(self):
        proc = self.check(BODY)
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("missing line: Learnings", output(proc))

    def test_a_hand_back_with_two_learnings_lines_is_refused_naming_the_line(self):
        proc = self.check(BODY + ["Learnings: none", "Learnings: a gap in the rules"])
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("duplicate line: Learnings", output(proc))

    def test_a_learnings_line_with_nothing_after_the_colon_is_refused(self):
        for line in ("Learnings:", "Learnings: "):
            with self.subTest(line=repr(line)):
                proc = self.check(BODY + [line])
                self.assertEqual(proc.returncode, 1, output(proc))
                self.assertIn("bad line: Learnings", output(proc))

    def test_a_learnings_line_that_is_not_the_last_line_is_refused(self):
        proc = self.check(BODY[:2] + ["Learnings: none", BODY[2]])
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("bad line: Learnings", output(proc))

    def test_a_learnings_line_inside_a_code_fence_does_not_count(self):
        proc = self.check(BODY + ["```", "Learnings: none", "```"])
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("missing line: Learnings", output(proc))

    def test_learnings_none_passes(self):
        proc = self.check(BODY + ["Learnings: none"])
        self.assertEqual(proc.returncode, 0, output(proc))

    def test_learnings_with_text_passes(self):
        proc = self.check(BODY + ["Learnings: the gate writer rules never say where a probe copy goes; stack: Pest 4 reads a comma list as one group"])
        self.assertEqual(proc.returncode, 0, output(proc))

    def test_the_brief_format_doc_defines_the_line(self):
        text = BRIEF_DOC.read_text()
        lines = [line for line in text.splitlines() if "Learnings:" in line]
        self.assertTrue(lines, "docs/brief-format.md never mentions the Learnings: line")
        self.assertTrue(any("none" in line for line in lines), "no Learnings: line of docs/brief-format.md shows the none form")
        lower = text.lower()
        self.assertTrue("exactly once" in lower or "exactly one" in lower, "docs/brief-format.md does not say the line appears exactly once")
        self.assertIn("last", lower, "docs/brief-format.md does not say the Learnings: line comes last")


if __name__ == "__main__":
    unittest.main()
