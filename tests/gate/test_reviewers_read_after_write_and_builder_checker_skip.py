"""Reviewer and builder rules from a package's review round: a read that must see this request's write, run outside
a transaction on a connection with a read replica, and a Checker gate that a brief forbidding agents skips.

Requirement R35 (AC49, AC50). Gaps rows 371 and 380.
Contract: tests/S12g/CONTRACT.md, section 3.

A rule counts only when one paragraph or bullet of the agent's own file carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_reviewers_read_after_write_and_builder_checker_skip.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in, section  # noqa: E402

READ_AFTER_WRITE = (r"read.after.write", r"`read`", r"useWritePdo\(\)", r"onWriteConnection\(\)", r"locking read",
                    r"(useWriteConnectionWhenReading|read on its write connection)", r"\bsticky\b", r"transaction")
LABEL = ("a read-after-write outside a transaction on a connection with a `read` config is a finding unless it uses "
         "useWritePdo(), onWriteConnection(), a locking read, or a connection set to read on its write connection; sticky "
         "after a write in the same request is the other escape; the reviewer first confirms the `read` key")


def assert_read_after_write(test: unittest.TestCase, stem: str) -> None:
    line = line_in(test, agent(test, stem), *READ_AFTER_WRITE, label=LABEL)
    test.assertRegex(line, r"(?i)\bconfirm", "the reviewer first confirms the connection has a `read` key")
    test.assertNotRegex(line, r"(?i)only other escape", "sticky is not the only other escape")


class ReadAfterWriteOnAReplica(unittest.TestCase):
    """R35, AC49 (row 371): both reviewers check read-after-write on a read/write split connection."""

    def test_the_deep_reviewer_flags_a_read_after_write_outside_a_transaction(self):
        assert_read_after_write(self, "laravel-reviewer-deep")

    def test_the_reviewer_flags_a_read_after_write_outside_a_transaction(self):
        assert_read_after_write(self, "laravel-reviewer")


class CheckerSkippedWhenAgentsAreForbidden(unittest.TestCase):
    """R35, AC50 (row 380): a brief forbidding agents skips the Checker gate's steps 1 to 3."""

    def test_the_checker_gate_says_a_brief_forbidding_agents_skips_steps_1_to_3(self):
        body = section(agent(self, "laravel-builder"), "Checker gate")
        self.assertTrue(body, "agents/laravel-builder.md has a `## Checker gate` section")
        line_in(self, body, r"orchestrat", r"forbid", r"\bagents\b", r"steps 1 to 3", r"diff range",
                label="in the Checker gate: an orchestrated brief forbidding agents skips steps 1 to 3 and the hand-back "
                      "names the diff range for the caller's review")


if __name__ == "__main__":
    unittest.main()
