"""Pitfalls and testing notes from a package's review and build rounds: a locking read through a secondary index that
the same transaction's write moves deadlocks parallel lockers, so the rows are locked by primary key; an IPv6 /64
bucket swallows every IPv4-mapped and NAT64 address unless they are unwrapped first; an ArrayStore subclass stages the
counter-expired race in-process; and a service typed on the Hasher contract is counted through `hash.driver`.

Requirement R39 (AC60 to AC62); R1 and R2 for each item (a Gap line, a source row). Gaps rows 381, 385, 386 and 387.
Contract: tests/S12h/CONTRACT.md, section 4.

An item counts when one paragraph or bullet of a laravel-pitfalls reference carries it by its operative words (the
first such line over the references in file order), the reference keeps its Gap line, and the reference's section of
the git-ignored internal-docs/pitfall-sources.md cites the row (checked where internal-docs/ exists). A testing note
lives in laravel-pitfalls/references/testing.md under the same rules (`## testing`).

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_secondary_index_locks_ipv6_buckets_and_store_doubles.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import note, pitfall  # noqa: E402


class LockByPrimaryKey(unittest.TestCase):
    """R39, AC60 (row 381): a locking read on a secondary index whose columns the write moves deadlocks."""

    def test_a_locking_read_on_a_secondary_index_the_write_moves_locks_by_primary_key_instead(self):
        line = pitfall(self, 381, r"secondary index", r"deadlock", r"primary key", r"whereKey\(", r"lockForUpdate\(\)",
                       label="a locking read through a secondary index whose columns the same transaction's write moves "
                             "deadlocks a second locker: read the ids unlocked, then lock them by primary key "
                             "(whereKey(ids)->lockForUpdate())")
        self.assertRegex(line, r"(?i)(unlocked|without (a )?lock)", "the ids are read through the index without a lock")
        self.assertRegex(line, r"(?i)\bracer\b", "a new index on a lock predicate is trusted only after the racer")
        self.assertRegex(line, r"(?i)\b(several|repeated|many|multiple) runs\b", "the racer runs several times")


class Ipv6BucketsUnwrapIpv4(unittest.TestCase):
    """R39, AC61 (row 386): a /64 bucket puts every IPv4-mapped (and NAT64) address in one bucket."""

    def test_an_ipv6_slash_64_bucket_unwraps_ipv4_mapped_and_nat64_addresses_first(self):
        line = pitfall(self, 386, r"IPv6", r"/64", r"::ffff:", r"64:ff9b::",
                       label="a per-IP throttle bucketing IPv6 by /64 unwraps IPv4-mapped (::ffff:0:0/96) and NAT64 "
                             "(64:ff9b::/96) addresses to their IPv4 first")
        self.assertRegex(line, r"(?i)IPv4-mapped", "the mapped form is named")
        self.assertRegex(line, r"NAT64", "the NAT64 well-known prefix is named")
        self.assertRegex(line, r"(?i)\bbucket", "the item is about the throttle bucket")
        self.assertRegex(line, r"(?i)(unwrap|map(s|ped)? (them )?back|extract)", "the embedded IPv4 is taken out first")


class StoreAndHasherDoubles(unittest.TestCase):
    """R39, AC62 (rows 385, 387): an ArrayStore subclass double, and counting through the Hasher contract."""

    def test_an_arraystore_subclass_stages_the_counter_expired_race_in_process(self):
        line = note(self, r"ArrayStore", r"\badd\(\)", r"\bsubclass", r"\bincrement",
                    r"(no expiry|no TTL|without (an )?(expiry|TTL)|forever)", row=385,
                    label="ArrayStore has no add() (get then put) and increment() on a missing key creates it with no "
                          "expiry; a subclass with an atomic add() that drops the key once stages the race in-process")
        self.assertRegex(line, r"(?i)\btouch\b", "the double pins the fixed window's touch step")
        self.assertRegex(line, r"(?i)(in-process|without Redis)", "no Redis is needed")
        self.assertRegex(line, r"(?i)\bfuture\b", "the clock-back step stages a window start in the future")

    def test_a_service_typed_on_the_hasher_contract_is_counted_through_hash_driver(self):
        line = note(self, r"Hasher", r"hash\.driver", r"\bdecorat", r"forgetInstance\(", row=387,
                    label="a service typed on the Hasher contract resolves hash.driver: bind a counting decorator as "
                          "hash.driver and forgetInstance() the singleton that already captured it")
        self.assertRegex(line, r"(?i)\bsingleton\b", "the consumer is a singleton that keeps the hasher it was built with")


if __name__ == "__main__":
    unittest.main()
