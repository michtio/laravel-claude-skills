"""The pack changelog keeps entries made after 1.0.0 in an `## [Unreleased]` section at the top, above every dated
release, and that section holds at least one entry under a domain subheader. The readers that pin what 1.0.0
shipped read only the dated `## 1.0.0` section, so this file pins the Unreleased side: the entries for the
`laravel.ci_siblings` and `laravel.suite_budget` keys sit in Unreleased until a release dates them, then in a dated
release newer than 1.0.0, and never only in 1.0.0. R127, R130.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

CHANGELOG = Path(__file__).resolve().parents[2] / "CHANGELOG.md"
UNRELEASED = re.compile(r"(?m)^## \[?Unreleased\]?\s*$")
DATED = re.compile(r"(?m)^## (\d+\.\d+\.\d+) - \d{4}-\d\d-\d\d\s*$")
ANY_SECTION = re.compile(r"(?m)^## ")


def sections(text: str) -> list[tuple[str, str]]:
    """Every `## ` section as (heading line, body), in file order."""
    starts = [m.start() for m in ANY_SECTION.finditer(text)]
    result = []
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(text)
        heading, _, body = text[start:end].partition("\n")
        result.append((heading.strip(), body))
    return result


class UnreleasedSection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = CHANGELOG.read_text()
        cls.sections = sections(cls.text)

    def test_the_first_section_is_unreleased(self):
        self.assertTrue(self.sections, "CHANGELOG.md has no `## ` section")
        self.assertRegex(self.sections[0][0] + "\n", UNRELEASED, "the first `## ` section of CHANGELOG.md is not Unreleased")
        self.assertEqual(len([s for s in self.sections if UNRELEASED.match(s[0] + "\n")]), 1, "CHANGELOG.md has more than one Unreleased section")

    def test_unreleased_entries_sit_under_a_domain_subheader(self):
        body = self.sections[0][1]
        if not body.strip():
            # Right after a release the section is empty until the next change lands.
            return
        self.assertRegex(body, r"(?m)^### \S", "the Unreleased section has no domain subheader")
        self.assertRegex(body, r"(?m)^- \S", "the Unreleased section has no entry")

    def test_the_new_profile_keys_are_unreleased_or_in_a_release_after_1_0_0(self):
        for key in ("laravel.ci_siblings", "laravel.suite_budget"):
            with self.subTest(key=key):
                holders = []
                for heading, body in self.sections:
                    if f"`{key}`" not in body:
                        continue
                    dated = DATED.match(heading + "\n")
                    holders.append("Unreleased" if UNRELEASED.match(heading + "\n") else (dated.group(1) if dated else heading))
                self.assertTrue(holders, f"no changelog section names `{key}`")
                self.assertNotEqual(holders, ["1.0.0"], f"`{key}` is listed only under 1.0.0, which never shipped it")


if __name__ == "__main__":
    unittest.main()
