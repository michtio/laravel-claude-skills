"""S12v field learnings, pitfalls half: the sessions entry names the revoked-session middleware rule and its red test.

R103 (AC208): a package middleware alias that refuses revoked sessions protects only the routes that carry it, so every
consumer route that reads or changes session-bound data names it; the test calls the route from a revoked session and
is red without the middleware. Row 545 of internal-docs/skills-gaps.md. Contract: tests/S12v/CONTRACT.md.

Each rule counts when ONE line (a paragraph or a bullet) of laravel-pitfalls/references/sessions.md carries it by its
operative words (AC208 names "the sessions entry", so no other reference counts). The reference keeps its Gap line (R1)
and, where internal-docs/ exists, its `## sessions` source section holds a line citing the row (R2).

Run: python3 -m unittest tests.gate.test_s12v_pitfalls -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import GAP, PITFALL_REFS, assert_sourced, first_line, read  # noqa: E402

SESSIONS = PITFALL_REFS / "sessions.md"
ROW = 545


def sessions_line(test: unittest.TestCase, *patterns: str, label: str) -> str:
    found = first_line([SESSIONS], patterns)
    if found is None:
        test.fail(f"laravel-pitfalls/references/sessions.md has no paragraph or bullet that states: {label}")
    test.assertRegex(read(SESSIONS), GAP, "sessions.md carries the item but no Gap: line (R1)")
    assert_sourced(test, SESSIONS, row=ROW)
    return found[1]


class ARevokedSessionMiddlewareProtectsOnlyTheRoutesThatCarryIt(unittest.TestCase):
    """R103, AC208 (row 545)."""

    def test_the_rule_says_the_alias_protects_only_routes_that_carry_it_and_every_session_route_names_it(self):
        sessions_line(self, r"\balias\b", r"\bmiddleware\b", r"\brevoked\b", r"\bsessions?\b", r"\bonly\b",
                      r"\broutes?\b", r"carr(y|ies|ied)", r"consumer", r"\bnames?\b",
                      label="a package middleware alias that refuses revoked sessions protects only the routes that "
                            "carry it, so every consumer route that reads or changes session-bound data names it")

    def test_the_test_calls_the_route_from_a_revoked_session_and_is_red_without_the_middleware(self):
        sessions_line(self, r"\btest", r"\brevoked session", r"\broute", r"\bmiddleware\b", r"\bred\b",
                      r"\bwithout\b",
                      label="the test calls the route from a revoked session and is red without the middleware")


if __name__ == "__main__":
    unittest.main()
