"""AC17 (R18): the release workflow's release body ends with the sponsorship line.

Contract: tests/gate/CONTRACT.md, section LL1.5. The workflow cannot run here, so the test reads it: the notes file
that `gh release create --notes-file` publishes is written from the changelog, then the sponsorship line is appended,
and nothing is written to the file after that.
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll1_support import WORKFLOWS  # noqa: E402

SPONSORS = ("github.com/sponsors/michtio", "buymeacoffee.com/michtio")


def release_workflows() -> list:
    return [p for p in sorted(WORKFLOWS.glob("*.y*ml")) if "gh release create" in p.read_text()]


class SponsorshipLine(unittest.TestCase):
    def test_a_workflow_creates_the_github_release_from_a_notes_file(self):
        found = release_workflows()
        self.assertTrue(found, "no workflow under .github/workflows runs gh release create")
        for path in found:
            with self.subTest(workflow=path.name):
                self.assertRegex(path.read_text(), r"--notes-file\s+\S+", f"{path.name}: gh release create has no --notes-file")

    def test_the_sponsorship_line_is_the_last_thing_written_to_the_notes_file(self):
        found = release_workflows()
        self.assertTrue(found, "no workflow under .github/workflows runs gh release create")
        for path in found:
            with self.subTest(workflow=path.name):
                text = path.read_text()
                create = text.find("gh release create")
                notes = re.search(r"--notes-file\s+(\S+)", text[create:])
                self.assertTrue(notes, f"{path.name}: gh release create has no --notes-file")
                target = re.escape(notes.group(1))
                before = text[:create]
                writes = [m for m in re.finditer(rf"(?<!>)>\s*{target}(?![\w.\-/])", before)]
                self.assertTrue(writes, f"{path.name}: nothing writes the changelog section into {notes.group(1)}")
                between = before[writes[-1].end():]
                appends = list(re.finditer(rf">>\s*{target}", between))
                self.assertTrue(appends, f"{path.name}: nothing is appended to {notes.group(1)} after the changelog section is written")
                for sponsor in SPONSORS:
                    self.assertIn(sponsor, between, f"{path.name}: {sponsor} is not written to the notes before gh release create")
                # No later append hides the sponsorship line: it sits on, or after, the last append.
                line_start = between.rfind("\n", 0, appends[-1].start()) + 1
                for sponsor in SPONSORS:
                    self.assertGreaterEqual(between.rfind(sponsor), line_start,
                                            f"{path.name}: a later append follows the line holding {sponsor}")
                self.assertFalse(re.search(rf"(?<!>)>\s*{target}(?![\w.\-/])", between[appends[-1].end():]),
                                 f"{path.name}: the notes file is overwritten after the sponsorship line")


if __name__ == "__main__":
    unittest.main()
