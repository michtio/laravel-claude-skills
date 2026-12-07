"""Docs and skill text from the second field-test pass: the environment branches instead of `main`, setup-owned
workflows, the outside-builder call form, the benchmark recipe and a failed reset in the gated build.

Requirements R8, R11 (setup and its docs), R18 (outside builders), R20 (evals). Gaps rows 186, 236, 259, 271 and
276.
Contract: tests/S11d/CONTRACT.md, section 6.

A rule counts only when one paragraph or bullet carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_branches_docs_and_gated_build_reset.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, line_in, read  # noqa: E402

PROFILE_DOCS = REPO / "docs/profile.md"
OUTSIDE_DOCS = REPO / "docs/outside-builders.md"
EVALS_DOCS = REPO / "docs/evals.md"
GATED = REPO / "resources/boost/skills/laravel-gated-build"

# Shipped text that people and agents read. A `main` branch never appears in it as a branch to push to,
# test on or pin (owner ruling, git workflow: develop, staging where it exists, uat, production).
SHIPPED = ("agents", "docs", "resources/boost", "README.md")
MAIN_AS_BRANCH = re.compile(r"dev-main|origin/main|`main`|branches: \[main\]|--base main|\bmain branch\b|default branch[^.\n]{0,40}\bmain\b")


def shipped_files() -> list:
    out = []
    for name in SHIPPED:
        path = REPO / name
        out.extend(sorted(p for p in path.rglob("*") if p.is_file() and p.suffix in (".md", ".php")) if path.is_dir() else [path])
    return out


class EnvironmentBranches(unittest.TestCase):
    def test_the_profile_docs_name_the_long_lived_branches(self):
        # Row 186
        docs = read(PROFILE_DOCS)
        line_in(self, docs, r"`branches`", r"develop", r"uat", r"production",
                label="docs/profile.md: laravel.branches, default develop, uat and production")
        line_in(self, docs, r"`branches`", r"staging",
                label="docs/profile.md: staging is pushed when the profile names it in branches")

    def test_no_shipped_text_names_main_as_a_branch(self):
        # Row 186
        hits = []
        for path in shipped_files():
            for number, line in enumerate(read(path).splitlines(), 1):
                if MAIN_AS_BRANCH.search(line):
                    hits.append(f"{path.relative_to(REPO)}:{number}: {line.strip()[:160]}")
        self.assertEqual(hits, [], "shipped text still names main as a branch:\n" + "\n".join(hits))


class SetupOwnedWorkflows(unittest.TestCase):
    def test_setup_owned_workflows_take_no_hand_comments(self):
        # Row 236
        line_in(self, read(PROFILE_DOCS), r"setup-owned", r"(hand|by hand)", r"comment", r"(overwrit|refresh|replac)",
                label="docs/profile.md: setup-owned workflows take no hand comments; the next setup run overwrites them")


class OutsideBuilderCallForm(unittest.TestCase):
    def test_the_command_is_shell_source(self):
        # Row 259
        line_in(self, read(OUTSIDE_DOCS), r"sh -c", r"shell source", r"(operator|substitution|redirect)",
                label="docs/outside-builders.md: run_builder.py runs the command through sh -c, so it is shell source, not an argument vector")


class BenchmarkRecipe(unittest.TestCase):
    def test_a_new_task_is_mutated_once_per_requirement(self):
        # Row 271
        line_in(self, read(EVALS_DOCS), r"mutat", r"(each|every|once per) (requirement|acceptance test|AC)", r"(wrong solution|red)",
                label="docs/evals.md: a new benchmark task mutates its reference solution once per requirement and sees that AC red")


class GatedBuildReset(unittest.TestCase):
    def test_a_failed_reset_is_a_harness_error_not_a_builder_failure(self):
        # Row 276
        text = read(GATED / "SKILL.md") + "\n" + read(GATED / "references/report.md")
        line = line_in(self, text, r"reset", r"(fails|failed|nonzero)", r"(harness|error)", r"(never|not)[^.]{0,40}builder",
                       label="a reset step that fails stops the build as a harness error, never counted as the builder's failure")
        self.assertRegex(line, r"(?i)(stop|Stopped)", "the failed reset stops the build")


if __name__ == "__main__":
    unittest.main()
