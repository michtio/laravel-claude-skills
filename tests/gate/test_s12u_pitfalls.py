"""S12u field learnings, pitfalls half: four items of laravel-pitfalls, each carried by ONE line.

R93 (AC198): a random value kept in a cache entry is made non-numeric and checked on read (DynamoDbStore).
R94 (AC199): the lockout-in-its-own-key lines (settled after the lock is stored, `add`, the count at the limit without a
lock, the escalation memory measured from the end).
R95 (AC200): `afterCommit` and a connection (any connection, the package's own, a throwing callback, sessions ended
inside the transaction).
R96 (AC201): `#[\\SensitiveParameter]` and framework frames (`setAttribute`, rethrow, no `previous`).
Contract: tests/S12u/CONTRACT.md. Rows 479 to 481, 484 and 485 of internal-docs/skills-gaps.md.

Each rule counts when ONE line (a paragraph or a bullet) of a laravel-pitfalls reference carries it by its operative
words; the reference keeps its Gap line (R1) and, where internal-docs/ exists, its source line cites the gaps row (R2),
through the shared `pitfall` helper.

Run: python3 -m unittest tests.gate.test_s12u_pitfalls -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import pitfall  # noqa: E402


class ARandomValueInACacheEntryIsNonNumeric(unittest.TestCase):
    """R93, AC198 (row 479)."""

    def test_the_dynamodb_generation_line_names_is_numeric_int_or_float_a_letter_prefix_and_a_check_on_read(self):
        pitfall(self, 479, r"DynamoDb", r"generation", r"\bis_numeric\b", r"\bint\b", r"\bfloat\b",
                r"letter prefix", r"on read",
                label="DynamoDbStore stores an is_numeric string as a number and returns int or float, so a generation "
                      "is made non-numeric with a letter prefix and checked on read")


class ALockoutKeptInItsOwnKey(unittest.TestCase):
    """R94, AC199 (rows 480, 481)."""

    def test_the_slot_is_marked_settled_only_after_the_lock_is_stored(self):
        pitfall(self, 480, r"\bsettled\b", r"after the lock is (stored|written|set)",
                label="the slot that reached the limit is marked settled only after the lock is stored")

    def test_the_lock_is_stored_with_add_so_one_winner_escalates(self):
        pitfall(self, 480, r"`add`", r"one winner|single winner|only one", r"escalat",
                label="the lock is stored with add, so one winner escalates and fires")

    def test_the_next_refusal_locks_when_the_count_sits_at_the_limit_without_a_lock(self):
        pitfall(self, 480, r"count\W+(\w+\W+){0,3}at the limit", r"without a lock|no lock",
                label="the next refusal locks when the count sits at the limit without a lock")

    def test_an_escalation_memory_is_measured_from_the_end_of_the_lockout(self):
        pitfall(self, 481, r"escalation memory", r"\bfrom\W+(\w+\W+){0,3}end\b",
                label="an escalation memory is measured from the lockout's end, not its start")


class AfterCommitAttachesToAnyConnection(unittest.TestCase):
    """R95, AC200 (row 484)."""

    def test_the_after_commit_line_names_any_connection_the_own_connection_a_throwing_callback_and_sessions(self):
        pitfall(self, 484, r"afterCommit", r"connection", r"\bany (other )?connection|every connection",
                r"own connection", r"\bthrow\w*", r"\bskip\w*|later ones|later callbacks", r"\bsessions?\b",
                r"(inside|within|in) the transaction",
                label="afterCommit attaches to the last pending transaction of any connection and a throwing "
                      "callback skips the later ones: defer only when the package's own connection is in a "
                      "transaction, end sessions inside the transaction")


class SensitiveParameterDoesNotCoverFrameworkFrames(unittest.TestCase):
    """R96, AC201 (row 485)."""

    def test_the_sensitive_parameter_line_names_framework_frames_set_attribute_a_rethrow_and_no_previous(self):
        pitfall(self, 485, r"SensitiveParameter", r"framework\W+frames?", r"setAttribute", r"re-?throw",
                r"`?previous`?",
                label="#[SensitiveParameter] does not cover framework frames (setAttribute): rethrow a new exception "
                      "without previous")


if __name__ == "__main__":
    unittest.main()
