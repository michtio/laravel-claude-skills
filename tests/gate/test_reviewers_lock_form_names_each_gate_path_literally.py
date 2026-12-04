"""Both reviewers' working-tree lock form names each gate path literally and forbids a directory pathspec.

R117 (AC222), row 565 of internal-docs/skills-gaps.md. Contract: tests/S12x/CONTRACT.md.

Read in agents/laravel-reviewer.md and agents/laravel-reviewer-deep.md, in the Lock check text, each rule counted when ONE
line (a paragraph or a bullet) carries it by its operative words; the wording around them is the agent author's:
- each gate path is named literally in the command;
- a directory pathspec (`tests/`) is never used for the gate: a directory compares every file under it, the changes of
  other work included.

Run: python3 -m unittest discover -s tests/gate -p 'test_reviewers_lock_form_names_each_gate_path_literally.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402

EACH_PATH = (r"\b(each|every) gate (path|file)s?\b", r"\bliteral(ly)?\b", r"\b(name|names|named|naming|written|write|list\w*)\b")
NO_DIRECTORY = (r"\bdirector(y|ies)\b", r"\bpathspec", r"\bgate\b", r"\b(never|forbid\w*|not|no)\b")
EACH_PATH_LABEL = "the working-tree lock form names each gate path literally"
NO_DIRECTORY_LABEL = "the lock form never uses a directory pathspec such as tests/ for the gate"


class TheLockFormNamesEachGatePathLiterally(unittest.TestCase):
    """R117, AC222 (row 565)."""

    def test_the_reviewer_names_each_gate_path_literally(self):
        line_in(self, agent(self, "laravel-reviewer"), *EACH_PATH, label=EACH_PATH_LABEL)

    def test_the_deep_reviewer_names_each_gate_path_literally(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), *EACH_PATH, label=EACH_PATH_LABEL)

    def test_the_reviewer_forbids_a_directory_pathspec(self):
        line_in(self, agent(self, "laravel-reviewer"), *NO_DIRECTORY, label=NO_DIRECTORY_LABEL)

    def test_the_deep_reviewer_forbids_a_directory_pathspec(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), *NO_DIRECTORY, label=NO_DIRECTORY_LABEL)


if __name__ == "__main__":
    unittest.main()
