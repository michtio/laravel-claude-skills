"""The builder's startup budget leaves room for the next rule: the builder agent plus its preloaded skills (the
laravel-pitfalls SKILL.md) sit at least 3 KB under the 48 KB startup budget that scripts/agent_budget.py enforces,
every other agent keeps at least 1 KB under its own budget, and the builder points at the laravel-pitfalls `testing`
reference before it writes or runs tests, so a test rule that moves out of the agent file into that reference stays
reachable.

Requirement R43 (AC68, AC69, AC70).
Contract: tests/S12j/CONTRACT.md, section 2.

Startup bytes are counted as scripts/agent_budget.py counts them: the agent file plus the SKILL.md of every skill its
`skills:` frontmatter preloads, against 48 KB (a checker 16 KB). The script is imported, never copied, so the gate
and the budget check cannot drift apart.

Run: python3 -m unittest discover -s tests/gate -p 'test_builder_startup_headroom.py'
"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, agent, line_in  # noqa: E402

BUILDER_HEADROOM = 3 * 1024  # bytes the builder's startup keeps free under the budget after S12j
OTHER_HEADROOM = 1024  # bytes every other agent keeps free under its own budget


def budget_module():
    spec = importlib.util.spec_from_file_location("agent_budget", REPO / "scripts/agent_budget.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def startup(module, path: Path) -> tuple[int, int]:
    """(startup bytes, budget) for one agent file, as scripts/agent_budget.py counts them."""
    data = module.parse_frontmatter(path) or {}
    skills_dir = REPO / "resources/boost/skills"
    total = path.stat().st_size
    for skill in module.as_list(data, "skills"):
        skill_file = skills_dir / skill / "SKILL.md"
        if skill_file.is_file():
            total += skill_file.stat().st_size
    name = module.as_scalar(data, "name")
    labels = (path.stem, name) if name else (path.stem,)
    budget = module.CHECKER_BUDGET if any("checker" in label for label in labels) else module.BUDGET
    return total, budget


class BuilderStartupHeadroom(unittest.TestCase):
    """R43, AC68: the builder plus its preloaded skills leaves at least 3 KB of the 48 KB startup budget free."""

    def test_the_builder_startup_leaves_three_kilobytes_free_under_the_budget(self):
        module = budget_module()
        path = REPO / "agents/laravel-builder.md"
        self.assertTrue(path.is_file(), "agents/laravel-builder.md is missing")
        total, budget = startup(module, path)
        self.assertEqual(budget, 48 * 1024, "the builder is counted against the 48 KB agent budget")
        self.assertLessEqual(total, budget - BUILDER_HEADROOM,
                             f"builder startup is {total} of {budget} bytes, {budget - total} bytes free; "
                             f"at least {BUILDER_HEADROOM} bytes must stay free")


class OtherAgentsHeadroom(unittest.TestCase):
    """R43, AC69: every other agent keeps at least 1 KB free under its own startup budget."""

    def test_every_other_agent_keeps_a_kilobyte_free_under_its_budget(self):
        module = budget_module()
        agents = sorted(p for p in (REPO / "agents").glob("*.md") if p.stem != "laravel-builder")
        self.assertTrue(agents, "agents/ holds no agent file besides the builder")
        tight = []
        for path in agents:
            total, budget = startup(module, path)
            if total > budget - OTHER_HEADROOM:
                tight.append(f"{path.stem}: {total} of {budget} bytes, {budget - total} free")
        self.assertEqual(tight, [], f"agents with less than {OTHER_HEADROOM} bytes free:\n" + "\n".join(tight))


class TestingReferenceReachable(unittest.TestCase):
    """R43, AC70: the builder reads the laravel-pitfalls `testing` reference before it writes or runs tests."""

    def test_the_builder_reads_the_testing_reference_before_writing_or_running_tests(self):
        text = agent(self, "laravel-builder")
        line_in(self, text, r"`testing`( reference)?|references/testing\.md", r"laravel-pitfalls", r"\bbefore\b",
                r"\b(writ|runn?)\w*\b[^.]{0,60}\btests?\b",
                label="read the `testing` reference of laravel-pitfalls before writing or running tests")


if __name__ == "__main__":
    unittest.main()
