"""Group flags and sibling worktrees from a package's gate round: Pest 4 on PHPUnit 12 reads a comma list in one
`--group=` flag as a single group name, so a multi-group gate is one `--group=` flag per id; and a DDEV scratch
worktree of a project with a relative Composer path repository needs the sibling reachable at the same relative path.

Requirement R37 (AC54 to AC56). Gaps rows 383 and 384.
Contract: tests/S12h/CONTRACT.md, section 2.

A rule counts only when one paragraph or bullet of the agent's own file, or of laravel-pitfalls/references/testing.md,
carries it by its operative words. The shipped-command scan is green by design: it guards that no shipped Pest command
uses a comma list, and turns red when one is added.

Run: python3 -m unittest discover -s tests/gate -p 'test_group_flags_and_sibling_worktrees.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, agent, line_in, note, read  # noqa: E402

# One line names the trap (a comma list read as one group) and the fix (one --group= flag per id).
GROUP_FLAGS = (r"--group", r"\bcomma", r"\b(one|single|a single) group\b",
               r"(repeat|one `?--group=?`? (flag )?(per|for each)|per id|each id)")

# A Pest command with a comma list in one --group flag, within one code span or line. Prose that only names the
# trap (`--group=R3,R4` with no pest command in the same span) is not a command.
COMMA_COMMAND = re.compile(r"pest[^`\n]*--group[= ]['\"]?[^\s`'\",]+,")

# Shipped files a reader copies a gate command from: agents, skills and guidelines, docs, README and the setup's
# own templates and stubs.
SHIPPED_GLOBS = ("agents/*.md", "resources/**/*.md", "resources/**/*.php", "docs/**/*.md", "README.md",
                 "src/**/*.php", "src/**/*.stub", "src/**/*.md")


def shipped_files() -> list:
    paths = []
    for pattern in SHIPPED_GLOBS:
        paths.extend(p for p in sorted(REPO.glob(pattern)) if p.is_file())
    return paths


class OneGroupFlagPerId(unittest.TestCase):
    """R37, AC54 (row 383): the planner, the gate writer and the builder write one --group= flag per id."""

    def test_the_planner_writes_a_multi_group_gate_as_one_group_flag_per_id(self):
        line_in(self, agent(self, "laravel-planner"), *GROUP_FLAGS,
                label="a multi-group verification gate is one --group= flag per id: a comma list is read as one group")

    def test_the_gate_writer_writes_one_group_flag_per_id_and_lists_the_plans_literal_command(self):
        line = line_in(self, agent(self, "laravel-gate-writer"), *GROUP_FLAGS,
                       label="a multi-group gate is one --group= flag per id: a comma list is read as one group")
        self.assertRegex(line, r"--list-tests", "the plan's literal gate command is checked with --list-tests")
        self.assertRegex(line, r"(?i)\bplan", "the command checked is the plan's own gate line")

    def test_the_builder_runs_a_multi_group_gate_as_one_group_flag_per_id(self):
        line_in(self, agent(self, "laravel-builder"), *GROUP_FLAGS,
                label="a multi-group gate is one --group= flag per id: a comma list is read as one group")


class CommaListTestingNote(unittest.TestCase):
    """R37, AC55 (row 383): the testing note names the trap, and no shipped Pest command uses a comma list."""

    def test_the_testing_note_says_a_comma_list_is_one_group_name(self):
        line = note(self, *GROUP_FLAGS, r"(PHPUnit 12|Pest 4)", row=383,
                    label="Pest 4 on PHPUnit 12 reads --group=A,B as one group named A,B; repeat --group= per id")
        self.assertRegex(line, r"No tests found", "the symptom: the run answers No tests found")

    def test_the_comma_command_pattern_catches_a_comma_list_and_passes_repeated_flags(self):
        cases = {
            "`ddev exec vendor/bin/pest --group=R3,R4` green": True,
            "`vendor/bin/pest --group R3,R4`": True,
            "`vendor/bin/pest --group='AC1,AC2'`": True,
            "`ddev exec vendor/bin/pest --group=R3 --group=R4` green": False,
            "Pest reads `--group=R3,R4` as one group; run `vendor/bin/pest --group=R3 --group=R4`": False,
            "`ddev exec vendor/bin/pest --group=AC1` green, then `--filter=Foo`": False,
        }
        for text, caught in cases.items():
            with self.subTest(text=text):
                self.assertEqual(COMMA_COMMAND.search(text) is not None, caught)

    def test_no_shipped_pest_command_uses_a_comma_list_in_one_group_flag(self):
        paths = shipped_files()
        commands = [p for p in paths if re.search(r"pest[^`\n]*--group", read(p))]
        self.assertTrue(commands, "the scan found no shipped Pest command with --group, so it would pass vacuously")
        hits = [f"{p.relative_to(REPO)}:{n}: {line.strip()[:160]}"
                for p in paths for n, line in enumerate(read(p).splitlines(), 1) if COMMA_COMMAND.search(line)]
        self.assertEqual(hits, [], "a shipped Pest command runs a comma list in one --group flag")


class SiblingPathRepositoryInAWorktree(unittest.TestCase):
    """R37, AC56 (row 384): a relative path repository resolves from the scratch worktree's own path."""

    def test_a_scratch_worktree_reaches_a_relative_sibling_path_repository(self):
        line = line_in(self, agent(self, "laravel-gate-writer"), r"worktree", r"path repositor", r"\brelative",
                       r"\bsibling", r"(symlink|\blink)", r"\bremov",
                       label="a relative Composer path repository resolves from the scratch worktree's path: link the "
                             "sibling there for the probe, remove the link after")
        self.assertRegex(line, r"(?i)\bmount", "the sibling is reached inside the project mount")


if __name__ == "__main__":
    unittest.main()
