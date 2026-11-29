"""Reviewers read the pack's own skill references from its source tree when the repository under review is the pack.

Gaps row 366: the reviewers are told to read each pitfall reference from `.claude/skills/<name>/`, and to report a
reference that is not installed there. In the pack's own repository the shipped source lives at
`resources/boost/skills/<name>/references/` and `.claude/skills/` may hold no installed copy, so a review of the
pack looked in the wrong place and reported the reference as missing.

Each reviewer's own file carries, in one paragraph or bullet: the repository that ships `resources/boost/skills/`
(the pack itself) reads `resources/boost/skills/<name>/references/`, and does not report the reference as missing
from `.claude/skills/`.

Run: python3 -m unittest discover -s tests/gate -p 'test_reviewer_pack_reference_paths.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402

PACK_PATHS = (r"resources/boost/skills/<name>/references/", r"\bpack\b", r"\.claude/skills/",
              r"(not|never) (report|reported)")
LABEL = ("in the pack's own repository, read resources/boost/skills/<name>/references/ and do not report the "
         "reference as missing from .claude/skills/")


class Reviewer(unittest.TestCase):
    def test_the_pack_repository_reads_references_from_its_source_tree(self):
        line_in(self, agent(self, "laravel-reviewer"), *PACK_PATHS, label=LABEL)


class DeepReviewer(unittest.TestCase):
    def test_the_pack_repository_reads_references_from_its_source_tree(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), *PACK_PATHS, label=LABEL)


if __name__ == "__main__":
    unittest.main()
