"""Pitfalls and testing notes from a package's breaking build round: a faked Notification facade swallows queued
notifications, a single-use answer read after the burn needs two tokens sharing the deciding key, and Larastan types
a container binding as its bound concrete class.

Requirement R33 (AC46); R1 and R2 for each item (a Gap line, a source row). Gaps rows 354 (the pitfall half), 356 and
367 (the testing note), 359.
Contract: tests/S12f/CONTRACT.md, section 4.

An item counts when one paragraph or bullet of a laravel-pitfalls reference carries it by its operative words, the
reference keeps its Gap line, and the reference's section of the git-ignored internal-docs/pitfall-sources.md cites
the row (checked where internal-docs/ exists).

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_queued_notifications_shared_keys_and_bindings.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import note, pitfall  # noqa: E402

QUEUED_NOTIFICATIONS = (r"Notification::fake\(\)", r"Queue::fake\(\)", r"SendQueuedNotifications", r"ShouldQueue",
                        r"\balone\b")


class FakedNotificationsSwallowQueuedJobs(unittest.TestCase):
    """R33, AC46 (rows 356 and 367): the testing note on Notification::fake() and queued notification jobs."""

    def test_the_testing_note_says_a_notification_fake_never_queues_and_cites_row_356(self):
        note(self, *QUEUED_NOTIFICATIONS, row=356,
             label="Notification::fake() records a ShouldQueue notification and never queues SendQueuedNotifications: "
                   "count queued jobs with Queue::fake() alone, read sent mail with Notification::fake() alone")

    def test_the_testing_note_also_cites_row_367(self):
        note(self, *QUEUED_NOTIFICATIONS, row=367,
             label="the same testing note, its source section citing row 367")


class SingleUseAnswerAfterTheBurn(unittest.TestCase):
    """R33, AC46 (row 354, the pitfall half): two tokens sharing the deciding key each win their own burn."""

    def test_two_tokens_sharing_the_deciding_key_are_raced_and_interleaved_after_the_burn(self):
        pitfall(self, 354, r"\bburn", r"\b(two|distinct) tokens\b", r"(deciding|shared|same) key", r"interleav",
                label="an answer that reads another table after the burn: two tokens sharing the deciding key each win "
                      "their own burn; interleave after the burn and race two tokens of one key")


class LarastanTypesContainerBindings(unittest.TestCase):
    """R33, AC46 (row 359): an instanceof guard on a swappable binding and Larastan's alwaysTrue."""

    def test_an_instanceof_guard_on_a_swappable_binding_is_widened_with_var(self):
        pitfall(self, 359, r"instanceof", r"alwaysTrue", r"@var", r"make\(",
                label="Larastan types make(Contract::class) as the bound concrete class, so an instanceof guard reads "
                      "always true; widen with @var on the assignment and keep the guard")


if __name__ == "__main__":
    unittest.main()
