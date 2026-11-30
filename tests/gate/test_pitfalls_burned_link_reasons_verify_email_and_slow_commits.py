"""Two pitfalls and a testing note from a package's S4 gate and another package's S15 gate.

A single-use store that burns a link by replacing its token hash (with a claim value) finds no row on a second
consume, so it reports the link unknown, never already used: a gate that expected "already used" failed against a
correct consumer. The consumer passes the store's reason on as given, and a gate takes the expected reason from how the
store burns.

Laravel's base `Illuminate\\Foundation\\Auth\\User` uses the `MustVerifyEmail` trait without implementing the contract,
so every user model has `hasVerifiedEmail()` and `markEmailAsVerified()`: a check by `method_exists()` or by the trait
treats models that never opted in as verifying ones. The decision (row 417's lesson: pinned as phrases): check
`instanceof Illuminate\\Contracts\\Auth\\MustVerifyEmail`, never the methods or the trait. `markEmailAsVerified()`
dispatches no `Illuminate\\Auth\\Events\\Verified`; the caller dispatches it.

A parallel-process racer for "N issuances leave one live row" stayed green after the mutation that removes the
second burn of an insert-then-burn supersede, on MySQL, MariaDB and PostgreSQL: the window is a commit delay of
milliseconds. A slow-commit row turns it red on every engine: the racer opens a transaction in the model's `creating`
hook, sleeps in `created`, then commits, and the racers start each item in a fixed slot so they stay in step. Wrapping
the whole call in a transaction does not work on MySQL or MariaDB: REPEATABLE READ takes the snapshot at the first
read, so a correct supersede cannot see the later row.

Requirements R60 (AC113, AC114) and R61 (AC115); R1 and R2 for each (a Gap line, a source row). Gaps rows 421, 423
and 425.
Contract: tests/S12m/CONTRACT.md, section 3.

Each item counts when the first line over the laravel-pitfalls references in file order (testing.md alone for the
note) naming its leading patterns carries it; the reference keeps its Gap line and its section of the git-ignored
internal-docs/pitfall-sources.md cites the row (checked where internal-docs/ exists).

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_burned_link_reasons_verify_email_and_slow_commits.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import note, pitfall  # noqa: E402


class BurnedLinkReasonIsUnknown(unittest.TestCase):
    """R60, AC113 (row 421): a link burned by replacing its hash reads as unknown on a second consume."""

    def test_a_link_burned_by_replacing_its_hash_is_unknown_on_a_second_consume(self):
        line = pitfall(self, 421, r"\bburn", r"\bunknown\b", r"already[ _]used",
                       label="a store that burns a link by replacing its token hash reports a second consume as "
                             "unknown, never already used; the consumer passes the reason on as given")
        self.assertRegex(line, r"(?i)\bhash\b", "the burn replaces the token hash")
        self.assertRegex(line, r"(?i)\bsecond (consume|call|use)\b", "a second consume of the same link")
        self.assertRegex(line, r"(?i)\bno row\b|\bfinds? nothing\b", "finds no row")
        self.assertRegex(line, r"(?i)\bnever\b.{0,60}already[ _]used", "never already used")
        self.assertRegex(line, r"(?i)\breason\b", "the reason the store returns")
        self.assertRegex(line, r"(?i)\bas (given|returned|reported)\b", "passed on as given")
        self.assertRegex(line, r"(?i)\bgate\b", "and a gate expects the reason the store's burn produces")


class VerificationChecksTheContract(unittest.TestCase):
    """R60, AC114 (row 423): email verification checks the contract, never the methods, and dispatches Verified."""

    def test_a_verification_check_reads_the_contract_never_the_methods_or_the_trait(self):
        line = pitfall(self, 423, r"MustVerifyEmail", r"\binstanceof\b",
                       label="check instanceof Illuminate\\Contracts\\Auth\\MustVerifyEmail, never method_exists() or "
                             "the trait, since the base User model uses the trait")
        self.assertRegex(line, r"Illuminate\\Contracts\\Auth\\MustVerifyEmail", "the contract, fully qualified")
        self.assertRegex(line, r"(?i)\bnever\b.{0,80}(method_exists|\btrait\b)",
                         "the refusal phrase: never by method_exists() or the trait")
        self.assertRegex(line, r"Foundation\\Auth\\User|\bbase `?User`?", "the condition: the base User uses the trait")
        self.assertRegex(line, r"(?i)\b(every|each|all) user models?\b|\bevery model\b",
                         "so every user model has the methods")
        self.assertRegex(line, r"(?i)\bopt(ed|s)? in\b|\bimplements?\b", "only a model that implements the contract")

    def test_mark_email_as_verified_dispatches_no_verified_event(self):
        line = pitfall(self, 423, r"markEmailAsVerified\(", r"Auth\\Events\\Verified",
                       label="markEmailAsVerified() fires no Illuminate\\Auth\\Events\\Verified; the caller dispatches it")
        self.assertRegex(line, r"(?i)\b(no|never|does not|doesn't)\b.{0,60}(Verified|event)",
                         "markEmailAsVerified() dispatches no event")
        self.assertRegex(line, r"(?i)\bdispatch", "the caller dispatches it")
        self.assertRegex(line, r"(?i)\b(caller|yourself|your code|the code that)\b", "who dispatches it")


class SlowCommitRacer(unittest.TestCase):
    """R61, AC115 (row 425): a race whose window is a commit delay is held open from the model's creating hook."""

    def test_a_commit_delay_race_holds_the_row_uncommitted_from_the_model_hooks(self):
        line = note(self, r"\bcreating\b", r"\bcreated\b", row=425,
                    label="for a race whose window is a commit delay, hold the row uncommitted from the model's "
                          "creating and created hooks, slot the items, prove the mutation red per engine")
        self.assertRegex(line, r"(?i)\bcommit", "the window is a commit delay")
        self.assertRegex(line, r"(?i)\btransaction\b", "a transaction opened in creating, committed after created")
        self.assertRegex(line, r"(?i)\bslots?\b", "items run in slots so the racers stay in step")
        self.assertRegex(line, r"(?i)\bmutation\b", "the mutation is proven red")
        self.assertRegex(line, r"(?i)\b(per|each|every) engine\b", "on each engine")
        self.assertRegex(line, r"(?i)\bwhole call\b", "never a transaction around the whole call")
        self.assertRegex(line, r"(?i)REPEATABLE READ", "the reason: REPEATABLE READ")
        self.assertRegex(line, r"(?i)\bsnapshot\b", "takes the snapshot at the first read")


if __name__ == "__main__":
    unittest.main()
