"""Pitfalls: a throttle window kept in two keys, and custom guards built inside Auth::extend().

Requirements R1, R2. Gaps rows 300 and 301 (an auth package, S11d-a review gate writer).
Contract: tests/S11e/CONTRACT.md, sections 2 and 3.

Row 300 lands in laravel-pitfalls/references/single-use-and-counters.md (the brief names it), row 301 in
references/testing.md or references/sessions.md. As in the other pitfall gates, a rule counts only when one
line of the file carries all of its operative words, the file has a Gap: line (R1), and its section in the
git-ignored internal-docs/pitfall-sources.md cites the row (R2, checked where internal-docs/ exists).
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import GAP, PITFALL_REFS, assert_sourced, first_line, read  # noqa: E402

COUNTERS = PITFALL_REFS / "single-use-and-counters.md"
GUARD_REFS = [PITFALL_REFS / "testing.md", PITFALL_REFS / "sessions.md"]

# The stale-start step, `old + W * floor((now - old) / W)`, in any variable names (`$start`, `$window`, ...).
WHOLE_WINDOW_STEP = r"[$\w]+\s*\+\s*[$\w]+\s*\*\s*floor\(\s*\(\s*[$\w]+\s*-\s*[$\w]+\s*\)\s*/\s*[$\w]+\s*\)"


def counter_window_rule(test: unittest.TestCase, *patterns: str, label: str) -> str:
    """One line of single-use-and-counters.md carries the item; the file keeps its Gap: line and cites row 300."""
    found = first_line([COUNTERS], patterns)
    if found is None:
        test.fail(f"single-use-and-counters.md has no paragraph or bullet that states: {label}")
    test.assertRegex(read(COUNTERS), GAP, "single-use-and-counters.md carries the item but no Gap: line (R1)")
    assert_sourced(test, COUNTERS, row=300)
    return found[1]


def custom_guard_rule(test: unittest.TestCase, *patterns: str, label: str) -> str:
    """One line of testing.md or sessions.md carries the item; that file has a Gap: line and cites row 301."""
    found = first_line(GUARD_REFS, patterns)
    if found is None:
        test.fail(f"neither testing.md nor sessions.md has a paragraph or bullet that states: {label}")
    path, line = found
    test.assertRegex(read(path), GAP, f"{path.name} carries the item but no Gap: line (R1)")
    assert_sourced(test, path, row=301)
    return line


class CounterKeptInTwoKeys(unittest.TestCase):
    def test_a_counter_written_before_its_window_start_is_not_atomic(self):
        counter_window_rule(self, r"two keys", r"counter first|count first", r"(not atomic|ambiguous)",
                          label="a counter and its window start kept in two keys, written counter first, are not atomic")

    def test_the_window_start_is_written_first_with_add_and_decides_ownership(self):
        counter_window_rule(self, r"start", r"\bfirst\b", r"\badd\b", r"(owns?|ownership|arbiter|decides)",
                          label="the window start is written first with add, and that add decides who owns the window")

    def test_the_counter_key_is_keyed_by_the_window_start(self):
        counter_window_rule(self, r"counter", r"(keyed by|derives? from|carries|includes) (the |its |that )?(window )?start",
                          label="the counter's key is keyed by the window start")

    def test_a_stale_start_moves_on_by_whole_windows(self):
        counter_window_rule(self, r"stale", r"whole windows?", WHOLE_WINDOW_STEP,
                          label="a stale start moves on by whole windows: old + W * floor((now - old) / W)")

    def test_gates_assert_allowed_and_refused_hits_not_key_names(self):
        counter_window_rule(self, r"(allowed|let through|accepted)", r"refused", r"key names?",
                          label="tests assert a throttle window by allowed and refused hits, never by key names")


class CustomGuardsInAuthExtend(unittest.TestCase):
    def test_auth_extend_binds_its_closure_to_the_auth_manager(self):
        custom_guard_rule(self, r"Auth::extend\(\)", r"(?-i:AuthManager)", r"\bbinds?\b|\bbound\b",
                        r"`?\bself\b", r"`?\bstatic\b", r"\$this",
                        label="Auth::extend() binds its closure to the AuthManager, so self, static and $this inside it build the manager")

    def test_the_guard_class_is_named_explicitly_inside_the_closure(self):
        custom_guard_rule(self, r"Auth::extend\(\)", r"(name|names|naming) the guard class", r"explicit",
                        label="name the guard class explicitly inside the Auth::extend() closure")


if __name__ == "__main__":
    unittest.main()
