"""Shared reader for the gated-build orchestration docs: every Markdown file of the laravel-gated-build skill (SKILL.md and
its references) followed by the outside-builders protocol page (docs/outside-builders.md).

Standard library only. Contract: tests/S12y/CONTRACT.md.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, SKILLS, read  # noqa: E402

GATED_BUILD = SKILLS / "laravel-gated-build"
PROTOCOL = REPO / "docs/outside-builders.md"


def gated_build_docs(test: unittest.TestCase) -> str:
    """The gated-build docs as one text; the test fails when the skill holds no Markdown file."""
    files = sorted(GATED_BUILD.rglob("*.md"))
    test.assertTrue(files, "resources/boost/skills/laravel-gated-build holds no Markdown file")
    return "\n".join(read(p) for p in files) + "\n" + read(PROTOCOL)
