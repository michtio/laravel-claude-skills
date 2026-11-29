"""Docs for release lines: a package (anything installed through a package manager) works on `develop` and releases
from `v<major>`, an application keeps `develop`, `uat` and `production`; and the release guidance says to cut a
release branch from the work line, open a pull request into `v<N>`, tag there and merge back.

Requirement R44 (AC77, AC78). Gaps row 397; owner ruling 2026-11-29 (decisions log).
Contract: tests/S12j/CONTRACT.md, section 3.

A rule counts only when one paragraph, bullet or table row (one line of the file) carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_release_lines_docs.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, line_in, read  # noqa: E402

PROFILE_DOCS = REPO / "docs/profile.md"
README = REPO / "README.md"

RELEASE_LINE = r"`?v(<N>|<major>|\d+)`?"


class BranchDefaultsPerKind(unittest.TestCase):
    """R44, AC77: docs/profile.md gives the `branches` default per kind: develop and v<major> for a package."""

    def test_the_profile_docs_give_a_package_develop_and_its_release_line(self):
        docs = read(PROFILE_DOCS)
        self.assertTrue(docs, "docs/profile.md is missing")
        line = line_in(self, docs, r"`branches`", r"\bpackage", r"`develop`", RELEASE_LINE,
                       label="docs/profile.md: branches defaults to develop and v<major> for a package")
        self.assertRegex(line, r"(?i)\bmajor\b", "the release line takes the package's major version")
        self.assertRegex(line, r"(?i)\btag", "the major comes from composer.json's version or the latest tag")
        self.assertRegex(line, r"`uat`", "an application keeps develop, uat and production")
        self.assertRegex(line, r"`production`", "an application keeps develop, uat and production")


class ReleaseGuidance(unittest.TestCase):
    """R44, AC78: README and docs/profile.md say: release branch from the work line, PR into v<N>, tag, merge back."""

    def assert_release_guidance(self, path: Path) -> None:
        text = read(path)
        self.assertTrue(text, f"{path.relative_to(REPO)} is missing")
        line = line_in(self, text, r"\brelease branch", RELEASE_LINE, r"\btag",
                       r"\bback-merge|\bmerge[sd]? (it |them )?back\b",
                       label=f"{path.relative_to(REPO)}: a release branch from the work line, a pull request into "
                             "v<N>, the tag there, then a merge back")
        self.assertRegex(line, r"`develop(-v(<N>|\d+))?`", "the release branch starts from the work line (develop)")
        self.assertRegex(line, r"(?i)\bpull request\b|\bPR\b", "the release branch goes into v<N> by pull request")
        self.assertRegex(line, r"(?i)\bpackage", "the guidance is for packages")

    def test_the_readme_gives_the_package_release_flow(self):
        self.assert_release_guidance(README)

    def test_the_profile_docs_give_the_package_release_flow(self):
        self.assert_release_guidance(PROFILE_DOCS)


if __name__ == "__main__":
    unittest.main()
