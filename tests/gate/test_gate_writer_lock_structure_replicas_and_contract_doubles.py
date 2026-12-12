"""Gate writer rules from a package's review-round gate: a race that only a row lock fixes is pinned by structure, a
read-after-write criterion gets the lagging-replica recipe, an interface that grows a method breaks file-level test
doubles, a DDEV project is probed in the checkout (R134: no scratch worktree with its own vendor directory), and a
convention test pins intent, not a literal needle.

Requirement R34 (AC47, AC48). Gaps rows 373 (the gate writer pointer), 374, 375, 376 (the DDEV worktree mechanics;
the refusal itself is S12f's ordered chain) and 377.
Contract: tests/S12g/CONTRACT.md, section 2.
Amended by R134 (tests/S12aa/CONTRACT.md, Round 2): the DDEV scratch-worktree rule is replaced by its negative form.

A rule counts only when one paragraph or bullet of the agent's own file carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_lock_structure_replicas_and_contract_doubles.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


def writer(test: unittest.TestCase) -> str:
    return agent(test, "laravel-gate-writer")


class LockPinnedByStructure(unittest.TestCase):
    """R34, AC47 (row 374): the one-connection interleave harness cannot express a race that a row lock fixes."""

    def test_a_race_fixed_by_a_lock_is_pinned_by_its_structure_from_the_query_log(self):
        line = line_in(self, writer(self), r"DB::listen", r"\b(one|single|same) connection\b", r"structur",
                       r"FOR UPDATE", r"no outermost commit between",
                       label="the interleave harness (DB::listen) runs on one connection, so a race a row lock fixes is "
                             "pinned by structure: FOR UPDATE inside the transaction before the write, no outermost commit "
                             "between")
        self.assertRegex(line, r"(?i)\bracer", "the racer pattern still applies when a shared service exists")
        self.assertRegex(line, r"(?i)shared service", "the racer pattern still applies when a shared service exists")
        self.assertRegex(line, r"(?i)transaction.event", "the structure is read from a query and transaction-event log")
        self.assertRegex(line, r"\bOpen\b", "the structural pin is named under Open")


class LaggingReplicaRecipe(unittest.TestCase):
    """R34, AC47 (row 373, the gate writer half): a read-after-write criterion uses the lagging-replica recipe."""

    def test_a_read_after_write_criterion_uses_the_lagging_replica_recipe(self):
        line_in(self, writer(self), r"read.after.write", r"replica", r"setReadPdo\(\)", r"\btesting\b",
                label="a read-after-write criterion on a connection with a read replica gets the lagging-replica recipe of "
                      "the testing reference (setReadPdo())")


class InterfaceGrowsAMethod(unittest.TestCase):
    """R34, AC47 (row 375): a method added to an interface fatals every double that implements it."""

    def test_a_gate_adding_an_interface_method_greps_the_implementing_doubles_and_amends_them(self):
        line = line_in(self, writer(self), r"implements <Interface>", r"\bmethod\b", r"\bdoubles?\b", r"\bon load\b",
                       r"\bamend",
                       label="a gate that adds a method to an interface greps `implements <Interface>` across the tests and "
                             "amends every double, because a double missing the method fatals its file on load")
        self.assertRegex(line, r"(?i)same (gate )?round", "the doubles are amended in the same gate round")
        self.assertRegex(line, r"(?i)\bunlocked\b", "unlocked doubles are amended in the same round")
        self.assertRegex(line, r"Amendment mode", "locked doubles are amended only under Amendment mode")
        self.assertRegex(line, r"(?i)stop and ask", "without an amendment ruling, stop and ask")


class DdevProbeNeedsNoScratchWorktree(unittest.TestCase):
    """R34, AC48 (row 376); R134: a DDEV project is probed in the checkout, so no worktree needs its own vendor directory."""

    def test_a_ddev_project_is_probed_through_ddev_exec_in_the_checkout_and_no_line_builds_a_worktree_with_its_own_vendor(self):
        text = writer(self)
        line_in(self, text, r"\bDDEV\b", r"`ddev exec vendor/bin/pest", r"\bNever run\b", r"\bhost\b",
                label="a DDEV project runs the tests through ddev exec in the container, never on the host")
        line_in(self, text, r"\bpassab\w+", r"\bcheckout\b", r"\bnever\b", r"worktree",
                label="the probe runs in the checkout itself, never in a git worktree")
        offenders = [row.strip()[:100] for row in text.splitlines()
                     if re.search(r"own `?vendor/?`?|composer install -d|--dir=<path>", row, re.I)]
        self.assertEqual([], offenders, "a line still tells the writer to give a probe copy its own vendor/")


class ConventionPinnedByIntent(unittest.TestCase):
    """R34, AC48 (row 377): a convention test that checks a literal string misses its intent."""

    def test_a_convention_test_pins_structure_or_intent_never_a_literal_needle(self):
        line = line_in(self, writer(self), r"convention", r"\bliteral\b", r"\bneedle\b", r"(structur|intent)",
                       label="a convention test pins the convention's structure or intent, never a literal needle that "
                             "another spelling passes")
        self.assertRegex(line, r"(?i)\bnever\b", "a literal needle is refused, not discouraged")


if __name__ == "__main__":
    unittest.main()
