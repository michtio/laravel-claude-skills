"""A test for a fix found in review or a fix round goes in the feature test file it belongs to, never in a file named
after the review or round; both reviewers flag a new test file so named.

R129 (AC237), row 591 of internal-docs/skills-gaps.md. Contract: tests/S12z/CONTRACT.md.

Each rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words. The builder is
read through its rules (agents/laravel-builder.md followed by its on-demand reference, `builder-procedures.md`, as the
earlier builder gates read them); the reviewers in their agent files.

Run: python3 -m unittest discover -s tests/gate -p 'test_review_fix_tests_belong_in_feature_files.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from builder_procedures import builder_rules  # noqa: E402
from skill_content import agent, line_in  # noqa: E402

NAMES = (r"HardeningTest", r"ReviewFixesTest")


class AReviewFixTestGoesInItsFeatureFile(unittest.TestCase):
    """R129, AC237 (row 591)."""

    def test_the_builder_puts_a_review_fix_test_in_the_feature_file_it_belongs_to(self):
        line_in(self, builder_rules(self), r"\btests?\b", r"\bfix\w*", r"\breview\b", r"\brounds?\b",
                r"feature (test )?files?", r"\bbelongs?\b", r"\bnever\b", *NAMES,
                label="the test for a fix from review or a fix round goes in the feature test file it belongs to, never "
                      "in a file named after the review or round (`*HardeningTest`, `*ReviewFixesTest`)")

    def test_the_reviewer_flags_a_new_test_file_named_after_a_review_or_round(self):
        line_in(self, agent(self, "laravel-reviewer"), r"\bflag\w*", r"\bnew\b", r"\btest files?\b", r"\breview\b",
                r"\brounds?\b", *NAMES,
                label="flag a new test file named after the review or round (`*HardeningTest`, `*ReviewFixesTest`)")

    def test_the_deep_reviewer_flags_a_new_test_file_named_after_a_review_or_round(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), r"\bflag\w*", r"\bnew\b", r"\btest files?\b", r"\breview\b",
                r"\brounds?\b", *NAMES,
                label="flag a new test file named after the review or round (`*HardeningTest`, `*ReviewFixesTest`)")


if __name__ == "__main__":
    unittest.main()
