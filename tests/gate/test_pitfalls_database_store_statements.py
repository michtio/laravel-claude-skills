"""Pitfall from a package's gate round: on the database cache store the statements a counter writes depend on whether
its key already exists (`DatabaseStore::add()` reads the key first and runs no INSERT when it exists; `increment()` and
`touch()` run UPDATEs), so a throttle that counts every unknown subject on one shared key writes different statements
than a fresh per-subject key, an enumeration difference that only a `database` cache store shows.

Requirement R42 (AC67); R1 and R2 for the item (a Gap line, a source row). Gaps row 392.
Contract: tests/S12i/CONTRACT.md, section 4.

The item counts when one paragraph or bullet of a laravel-pitfalls reference carries it by its operative words (the
first such line over the references in file order), the reference keeps its Gap line, and the reference's section of
the git-ignored internal-docs/pitfall-sources.md cites the row (checked where internal-docs/ exists).

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_database_store_statements.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import pitfall  # noqa: E402


class DatabaseStoreStatementsDependOnTheKey(unittest.TestCase):
    """R42, AC67 (row 392): a shared key for unknown subjects writes other statements than a fresh per-subject key."""

    def test_a_shared_key_for_unknown_subjects_writes_other_statements_than_a_fresh_per_subject_key(self):
        line = pitfall(self, 392, r"DatabaseStore", r"\badd\(\)", r"\bINSERT\b", r"\bUPDATE\b",
                       r"\b(shared|one) (cache )?(key|bucket)\b",
                       label="DatabaseStore::add() reads the key first and runs no INSERT when it exists, so a "
                             "counter on one shared key for unknown subjects writes UPDATEs where a fresh per-subject "
                             "key writes an INSERT")
        self.assertRegex(line, r"\bincrement\(\)", "increment() locks the row and runs an UPDATE")
        self.assertRegex(line, r"\btouch\(\)", "touch() runs an UPDATE")
        self.assertRegex(line, r"(?i)\bexist", "the statements depend on whether the key already exists")
        self.assertRegex(line, r"(?i)\benumerat", "the difference is an enumeration signal")
        self.assertRegex(line, r"(?i)\bper[ -]subject\b", "the fix keys both branches per subject")
        self.assertRegex(line, r"(?i)`?database`? (cache )?store", "the equal-write test also runs on a database cache "
                                                                    "store")


if __name__ == "__main__":
    unittest.main()
