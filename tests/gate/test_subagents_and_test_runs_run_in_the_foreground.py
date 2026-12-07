"""The builder, the deep reviewer and the gated-build docs say a subagent or test run runs in the foreground and is
waited for, and that the turn never ends while one is still running (a headless `claude -p` run dies with the turn).

R128 (AC236), rows 590 and 529 of internal-docs/skills-gaps.md. Contract: tests/S12z/CONTRACT.md.

Each rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words: `foreground`,
a wait word, `end the turn` and `hand back` (never), `still running`, and the headless case `claude -p`. The builder and
the deep reviewer are read in their agent files; "the gated-build docs" are every Markdown file of
resources/boost/skills/laravel-gated-build/ plus docs/outside-builders.md (as in the earlier gates), one line of them.

Run: python3 -m unittest discover -s tests/gate -p 'test_subagents_and_test_runs_run_in_the_foreground.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gated_build_docs import gated_build_docs  # noqa: E402
from skill_content import agent, line_in  # noqa: E402

RULE = (
    r"\bforeground\b",
    r"\bwait\w*",
    r"\bsubagents?\b|\btest runs?\b",
    r"\bnever\b",
    r"\bend\w* (the|its|your|a) turn\b",
    r"\bhand\w*[ -]back\b",
    r"\bstill running\b",
    r"`?claude -p`?",
)
LABEL = ("a subagent or test run you start runs in the foreground and is waited for; never end the turn or hand back "
         "while one is still running (a headless `claude -p` run ends the process with the turn and kills it)")


class AStartedRunIsWaitedForInTheForeground(unittest.TestCase):
    """R128, AC236 (rows 590, 529)."""

    def test_the_builder_waits_for_every_subagent_and_test_run_it_starts(self):
        line_in(self, agent(self, "laravel-builder"), *RULE, label=LABEL)

    def test_the_deep_reviewer_waits_for_every_subagent_and_test_run_it_starts(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), *RULE, label=LABEL)

    def test_the_gated_build_docs_say_a_started_run_is_waited_for_in_the_foreground(self):
        line_in(self, gated_build_docs(self), *RULE, label=LABEL)


if __name__ == "__main__":
    unittest.main()
