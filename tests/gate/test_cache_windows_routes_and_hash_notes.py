"""Pitfalls and testing notes from a package's second gate, build and review: a check-then-act across a package boundary,
the cache-store fixed window and RateLimiter::hit(), package routes on an already-booted app, and counting hash checks.

Requirements R1, R2 (pitfalls and notes). Gaps rows 334 and 348 (one ruling), 341 (the concurrency half of the 333 and
341 ruling), 343 and 345.
Contract: tests/S12d/CONTRACT.md, section 4.

A pitfall counts only when one line of the named laravel-pitfalls reference carries it, the reference has its Gap line
and its section in the git-ignored internal-docs/pitfall-sources.md cites the row (checked where internal-docs/
exists). A testing note lives in laravel-pitfalls/references/testing.md, under the same rules.

Run: python3 -m unittest discover -s tests/gate -p 'test_cache_windows_routes_and_hash_notes.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import GAP, PITFALL_REFS, assert_sourced, line_in, note, read  # noqa: E402

CONCURRENCY = PITFALL_REFS / "concurrency.md"
PACKAGE_AUTHORING = PITFALL_REFS / "package-authoring.md"


def in_reference(test: unittest.TestCase, path: Path, row: int, *patterns: str, label: str) -> str:
    """One line of this reference carries the item; the reference keeps its Gap line and its source section cites the row."""
    text = read(path)
    test.assertTrue(text, f"{path.name} is missing")
    line = line_in(test, text, *patterns, label=f"{path.name}: {label}")
    test.assertRegex(text, GAP, f"{path.name} carries the item but no Gap: line (R1)")
    assert_sourced(test, path, row=row)
    return line


def fixed_window(test: unittest.TestCase) -> str:
    """The concurrency reference's fixed-window recipe: from the heading that names it to the next heading of its level
    or above."""
    lines = read(CONCURRENCY).splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^(#{2,4}) ", line)
        if m and re.search(r"(?i)fixed.window", line):
            level = len(m.group(1))
            body = []
            for rest in lines[i + 1:]:
                n = re.match(r"^(#{1,6}) ", rest)
                if n and len(n.group(1)) <= level:
                    break
                body.append(rest)
            return "\n".join(body)
    test.fail("concurrency.md has no heading naming a cache-store fixed window")


class CheckThenActAcrossPackages(unittest.TestCase):
    def test_a_check_then_act_across_a_package_boundary_needs_one_atomic_call_or_one_lock(self):
        # Rows 341 and 333 (ruling): one atomic call from the dependency (preferred), or one lock per subject over both
        line = in_reference(self, CONCURRENCY, 341, r"check.then.act", r"(package|dependenc)", r"atomic",
                            r"\block\b", r"prefer",
                            label="a check-then-act across a package boundary needs one atomic call from the dependency "
                                  "(preferred) or one lock per subject held across both steps")
        self.assertRegex(line, r"(?i)(per subject|each subject|one lock per)", "the lock is one per subject")
        self.assertRegex(line, r"(?i)(both steps|across both|the check and the act|ask and (the )?(act|issue))",
                         "the lock is held across both steps")


class CacheStoreFixedWindow(unittest.TestCase):
    def test_the_recipe_adds_the_start_and_counts_keyed_by_it(self):
        # Rows 334 and 348 (ruling): `add` the start; `add` or `increment` the counter keyed by the start
        body = fixed_window(self)
        line_in(self, body, r"\badd\b", r"\bstart\b", label="the window start is written with add")
        line_in(self, body, r"\bincrement\b", r"counter", r"(keyed|key)", r"\bstart\b",
                label="the counter is added or incremented under a key that holds the window start")

    def test_the_recipe_touches_the_counter_with_the_remaining_ttl(self):
        # Row 348: an increment on a key that expired after a lost add creates it with no TTL on Redis
        line_in(self, fixed_window(self), r"\btouch\b", r"remaining",
                label="the counter is touched with the remaining TTL after the increment")

    def test_the_recipe_guards_against_a_start_in_the_future(self):
        # Row 348
        line_in(self, fixed_window(self), r"future", r"\bstart\b",
                label="a window start in the future is guarded against (replaced)")

    def test_the_recipe_is_sourced(self):
        fixed_window(self)
        assert_sourced(self, CONCURRENCY, row=334)
        assert_sourced(self, CONCURRENCY, row=348)

    def test_ratelimiter_hit_is_not_atomic_across_processes(self):
        # Row 334 (ruling): said in the concurrency reference
        in_reference(self, CONCURRENCY, 334, r"RateLimiter::hit\(\)", r"not atomic", r"process",
                     label="RateLimiter::hit() is not atomic across processes")


class PackageRoutesOnABootedApp(unittest.TestCase):
    def test_package_routes_refresh_the_name_and_action_lookups_on_a_booted_app(self):
        # Row 343
        in_reference(self, PACKAGE_AUTHORING, 343, r"refreshNameLookups\(\)", r"refreshActionLookups\(\)", r"booted",
                     label="package routes loaded on an already-booted app need refreshNameLookups() and refreshActionLookups()")


class CountingHashChecks(unittest.TestCase):
    def test_counting_hash_checks_needs_a_counting_hash_manager_subclass(self):
        # Row 345
        note(self, r"HashManager", r"subclass", r"Hash::partialMock", r"hash\.driver", row=345,
             label="counting hash checks needs a counting HashManager subclass: Hash::partialMock breaks, and the "
                   "Hasher contract resolves hash.driver")


if __name__ == "__main__":
    unittest.main()
