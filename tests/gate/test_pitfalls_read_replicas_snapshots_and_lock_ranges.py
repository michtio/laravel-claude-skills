"""Pitfalls and a testing note from a package's review-round build: a read after a write on a connection with a read
replica, useWritePdo() inside a transaction, a lagging replica simulated with a snapshot connection, and an InnoDB
locking read whose predicate has no leading index.

Requirement R36 (AC51 to AC53); R1 and R2 for each item (a Gap line, a source row). Gaps rows 372, 373 (the testing
note), 378, 379.
Contract: tests/S12g/CONTRACT.md, section 4.

An item counts when one paragraph or bullet of a laravel-pitfalls reference carries it by its operative words, the
reference keeps its Gap line, and the reference's section of the git-ignored internal-docs/pitfall-sources.md cites
the row (checked where internal-docs/ exists).

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_read_replicas_snapshots_and_lock_ranges.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import note, pitfall  # noqa: E402


class ReadAfterWriteOnAReplica(unittest.TestCase):
    """R36, AC51 (row 372): a SELECT reads the replica unless one of three escapes holds."""

    def test_a_read_after_a_write_reads_the_replica_unless_transaction_write_pdo_or_sticky(self):
        line = pitfall(self, 372, r"replica", r"read.after.write|read your (own )?writes?", r"transaction",
                       r"useWritePdo\(\)", r"\bsticky\b",
                       label="a SELECT goes to the read PDO unless the connection is in a transaction, the query uses "
                             "useWritePdo(), or the connection is sticky and already wrote in this request")
        self.assertRegex(line, r"(?i)\brequest\b", "sticky holds per connection instance and request")


class WritePdoInsideATransaction(unittest.TestCase):
    """R36, AC51 (row 378): inside a transaction every SELECT already uses the write PDO."""

    def test_use_write_pdo_is_redundant_inside_a_transaction_and_under_lock_for_update(self):
        pitfall(self, 378, r"useWritePdo\(\)", r"inside (a|the) transaction", r"(redundant|needs no|not needed)",
                r"lockForUpdate\(\)",
                label="useWritePdo() is redundant inside a transaction (the read PDO is the write PDO there) and under "
                      "lockForUpdate(), which sets it itself")


class LaggingReplicaSnapshot(unittest.TestCase):
    """R36, AC52 (row 373): a lagging replica simulated with a REPEATABLE READ snapshot connection."""

    def test_the_testing_note_simulates_a_lagging_replica_with_a_snapshot_connection(self):
        line = note(self, r"REPEATABLE READ", r"snapshot", r"setReadPdo\(", r"\bfinally\b", r"PostgreSQL", row=373,
                    label="a lagging replica: a second connection to the test database in a REPEATABLE READ transaction, "
                          "read once to fix the snapshot, set with setReadPdo(), rolled back in a finally")
        self.assertRegex(line, r"(?i)\bMySQL\b", "the recipe works on MySQL and MariaDB as on PostgreSQL")


class LockingReadWithoutALeadingIndex(unittest.TestCase):
    """R36, AC53 (row 379): an InnoDB locking read takes gap locks over the range its index scans."""

    def test_a_locking_read_without_a_leading_index_locks_a_range_on_innodb_not_on_postgresql(self):
        pitfall(self, 379, r"FOR UPDATE", r"gap locks?", r"InnoDB", r"PostgreSQL", r"\bleading\b", r"\bindex",
                label="a locking read whose predicate has no leading index locks the scanned range with gap locks on "
                      "InnoDB, unlike PostgreSQL: index the lock predicate's leading columns")


if __name__ == "__main__":
    unittest.main()
