"""The pitfalls say which deletes fire Eloquent model events, and that a listener-driven feature's docs name the deletes
it does not see.

R115 (AC220), row 569 of internal-docs/skills-gaps.md. Contract: tests/S12x/CONTRACT.md.

Four rules, each counted when ONE line (a paragraph or a bullet) of a laravel-pitfalls reference carries it by its
operative words. The reference that carries them keeps its Gap line (R1) and, where internal-docs/ exists, its
`## <reference>` section of internal-docs/pitfall-sources.md holds a line citing `skills-gaps row 569` (R2).

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_delete_events.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import pitfall  # noqa: E402

ROW = 569


class WhichDeletesFireModelEvents(unittest.TestCase):
    """R115, AC220 (row 569)."""

    def test_a_force_delete_without_soft_deletes_fires_deleted_only(self):
        pitfall(self, ROW, r"\bforce[- ]?delete\b", r"without\b.*\bSoftDeletes", r"\bdeleted\b", r"\bonly\b",
                label="forceDelete() without SoftDeletes fires `deleted` only")

    def test_a_soft_deletes_force_delete_fires_deleted_and_force_deleted(self):
        pitfall(self, ROW, r"\bforce[- ]?delete\b", r"\bSoftDeletes\b", r"\bforceDeleted\b", r"\bdeleted\b",
                label="a SoftDeletes force delete fires `deleted` and `forceDeleted`")

    def test_query_builder_deletes_quiet_deletes_without_events_and_cascades_fire_none(self):
        pitfall(self, ROW, r"query[- ]builder", r"\bdeleteQuietly\b", r"\bwithoutEvents\b", r"\bcascades?\b",
                r"\b(none|no (model )?events?|neither)\b",
                label="query-builder deletes, deleteQuietly(), withoutEvents() and database cascades fire none")

    def test_the_docs_of_a_listener_driven_feature_name_the_deletes_it_does_not_see(self):
        pitfall(self, ROW, r"\b(docs|documentation)\b", r"\blisteners?\b", r"\bdeletes\b",
                r"\b(not see|never sees?|cannot see|misses|does not catch|does not hear)\b",
                label="the docs of a listener-driven feature name the deletes it does not see")


if __name__ == "__main__":
    unittest.main()
