"""S12u field learnings, the agent tools check: an agent whose `tools` list resolves to nothing fails the agent check.

Claude Code 2.1.332 registers no `Grep`, `Glob` or `TodoWrite` tool, so entries naming them are dropped silently; a list
made only of such names would fail to launch. R100 (AC205): the agent check (`scripts/agent_budget.py`, run by
`scripts/check.sh`) fails an agent whose tools list holds no entry the running version registers, naming the agent, and
the docs name the silent drop. Row 478 of internal-docs/skills-gaps.md. Contract: tests/S12u/CONTRACT.md.

The check runs on fixture agents written into a temp tree (`--root`), never on the real agents/. Two controls pass today
by design: a list that also holds an always-present built-in (`Read`, `Bash`) is not refused.

Run: python3 -m unittest tests.gate.test_s12u_agent_tools_check -v
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, line_in, read  # noqa: E402

CHECK = REPO / "scripts/agent_budget.py"

# A debugger that passes the budget check at cap 0 (as evals/fixtures/agent-debugger-valid), with the tools line varied.
TEMPLATE = """---
name: laravel-debugger
description: Fixture debugger whose tools list is the case under test.
model: sonnet
effort: high
tools: {tools}
disallowedTools: Agent, mcp__laravel-boost__record-rule
---

Debug.
"""


def run_check(test: unittest.TestCase, tools: str) -> subprocess.CompletedProcess:
    with tempfile.TemporaryDirectory() as tmp:
        agents = Path(tmp) / "agents"
        agents.mkdir()
        (agents / "laravel-debugger.md").write_text(TEMPLATE.format(tools=tools), encoding="utf-8")
        return subprocess.run([sys.executable, str(CHECK), "--root", tmp], capture_output=True, text=True)


class AnAgentWithOnlyUnregisteredToolsFails(unittest.TestCase):
    """R100, AC205: the agent check fails a tools list that holds no registered entry, and names the agent."""

    def test_a_tools_list_of_only_grep_and_glob_fails_naming_the_agent(self):
        run = run_check(self, "Grep, Glob")
        out = run.stdout + run.stderr
        self.assertNotEqual(run.returncode, 0, "the agent check passed an agent whose tools list names only Grep and Glob\n" + out)
        fail_lines = [l for l in out.splitlines() if l.startswith("FAIL")]
        self.assertTrue(any("laravel-debugger" in l for l in fail_lines), "no FAIL line names the agent\n" + out)

    def test_the_failure_says_the_tools_are_not_registered(self):
        out = run_check(self, "Grep, Glob").stdout
        fail = "\n".join(l for l in out.splitlines() if l.startswith("FAIL"))
        self.assertRegex(fail, r"(?i)not registered|unregistered|dropped|no (registered )?tool",
                         "no FAIL line says why (the tools Grep and Glob are not registered)\n" + out)

    def test_a_block_list_of_only_grep_and_glob_fails_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            agents = Path(tmp) / "agents"
            agents.mkdir()
            text = TEMPLATE.format(tools="\n  - Grep\n  - Glob")
            (agents / "laravel-debugger.md").write_text(text, encoding="utf-8")
            run = subprocess.run([sys.executable, str(CHECK), "--root", tmp], capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0, "a block list of only Grep and Glob passed\n" + run.stdout)

    def test_a_list_of_grep_glob_and_todowrite_fails(self):
        run = run_check(self, "Grep, Glob, TodoWrite")
        self.assertNotEqual(run.returncode, 0, "a list of only Grep, Glob and TodoWrite passed\n" + run.stdout)

    def test_a_list_that_keeps_read_still_passes(self):
        run = run_check(self, "Read, Grep, Glob")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_a_list_that_keeps_bash_still_passes(self):
        run = run_check(self, "Bash, Grep")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


class TheDocsNameTheSilentDrop(unittest.TestCase):
    """R100, AC205: a line of the docs says entries naming Grep, Glob or TodoWrite are dropped silently."""

    def test_the_docs_say_unregistered_tool_entries_are_dropped_silently(self):
        text = "\n".join(read(p) for p in sorted((REPO / "docs").glob("*.md")) + [REPO / "README.md"])
        line_in(self, text, r"\bGrep\b", r"\bGlob\b", r"silent\w*", r"\bdrop\w*|ignored|removed",
                label="tools entries naming Grep, Glob or TodoWrite are dropped silently by Claude Code")


if __name__ == "__main__":
    unittest.main()
