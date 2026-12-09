"""The builder's citations of builder-procedures.md name real headings, the page's wrap-up names the hand-back lines it
fills, and the builder treats a cited section missing from the installed page as a stale skills copy.

R126 (AC231), row 588 of internal-docs/skills-gaps.md. Contract: tests/S12z/CONTRACT.md.

Reading:
- A citation is a phrase `the reference's <name> section` in agents/laravel-builder.md. `<name>` must open a `## `
  heading of resources/boost/skills/laravel-gated-build/references/builder-procedures.md (the heading starts with the
  name, case-insensitive). The builder cites at least 5 sections today, so a count under 5 means the scan found nothing.
- The wrap-up section is the page's `## Wrap-up...` section. One of its lines holds `hand-back`, `Checker:`, a lens
  word and `size`; the section also names at least one more hand-back line label (a label of the builder's own
  `## Hand-back` block, such as `Manual checks:`), so "the hand-back lines it fills" is a list, `Checker:` among them.
- The stale-copy rule counts when ONE line of agents/laravel-builder.md (the agent file only: the page cannot say what
  to do when it lacks a section) holds `stale`, `skills`, `missing`, `section`, `Composer`, `boost:install`, `stop` and
  `report`.

Run: python3 -m unittest discover -s tests/gate -p 'test_builder_procedure_citations_and_stale_skills_copy.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from builder_procedures import REFERENCE  # noqa: E402
from skill_content import agent, line_in, read, section  # noqa: E402

MIN_CITATIONS = 5  # the builder cites the Lock-check loop, Layer gates, Revert-to-prove, Consolidation mode and Wrap-up sections today
CITATION = re.compile(r"the reference's ([^\n.:;`]{3,60}?) section")
LABEL = re.compile(r"^([A-Z][A-Za-z -]*?):", re.M)


def headings(page: str) -> list:
    return [m.group(1).strip() for m in re.finditer(r"^## (.+)$", page, re.M)]


def hand_back_labels(builder: str) -> set:
    block = builder.split("## Hand-back", 1)[1] if "## Hand-back" in builder else ""
    fence = re.search(r"```\n(.*?)```", block, re.S)
    return {m.group(1) for m in LABEL.finditer(fence.group(1) if fence else "")}


class EveryCitationOpensAHeadingOfThePage(unittest.TestCase):
    """R126, AC231 (row 588)."""

    def test_each_section_the_builder_cites_opens_a_heading_of_the_page(self):
        builder = agent(self, "laravel-builder")
        page = read(REFERENCE)
        self.assertTrue(page, "builder-procedures.md is missing")
        cited = CITATION.findall(builder)
        self.assertGreaterEqual(len(cited), MIN_CITATIONS,
                                f"the scan found {len(cited)} citations of the form `the reference's <name> section`")
        names = headings(page)
        for name in sorted(set(cited)):
            with self.subTest(cited=name):
                opens = [h for h in names if h.lower().startswith(name.lower())]
                self.assertTrue(opens, f"the builder cites the reference's {name!r} section, but no `## ` heading of "
                                       f"builder-procedures.md opens with those words; headings: {names}")


class TheWrapUpNamesTheHandBackLinesItFills(unittest.TestCase):
    """R126, AC231 (row 588)."""

    def test_the_wrap_up_section_names_the_checker_line_with_its_lens_by_diff_size(self):
        body = section(read(REFERENCE), "Wrap-up")
        self.assertTrue(body.strip(), "builder-procedures.md has no `## Wrap-up...` section")
        line_in(self, body, r"hand-back", r"\bChecker:", r"\blens\w*", r"\bsize\b|\bdiff\b",
                label="the wrap-up names the hand-back lines it fills, the `Checker:` line with the lens chosen by diff size among them")

    def test_the_wrap_up_section_names_more_than_the_checker_line(self):
        builder = agent(self, "laravel-builder")
        body = section(read(REFERENCE), "Wrap-up")
        labels = hand_back_labels(builder) - {"Checker"}
        self.assertTrue(labels, "the builder's `## Hand-back` block lists no line label to compare with")
        named = sorted(l for l in labels if f"{l}:" in body)
        self.assertTrue("Checker:" in body and named,
                        "the wrap-up section names `Checker:` but no other hand-back line it fills "
                        "(for example `Manual checks:`)")


class ASectionMissingFromTheInstalledPageIsAStaleSkillsCopy(unittest.TestCase):
    """R126, AC231 (row 588)."""

    def test_the_builder_stops_and_reports_a_stale_skills_copy_with_the_composer_update_and_boost_install(self):
        line_in(self, agent(self, "laravel-builder"), r"\bstale\b", r"\bskills?\b", r"\bmissing\b", r"\bsection\b",
                r"\bComposer\b", r"boost:install", r"\bstop\b", r"\breport\w*",
                label="a cited section missing from the installed page is a stale skills copy: stop and report it, "
                      "update the pack through Composer, then rerun boost:install")


if __name__ == "__main__":
    unittest.main()
