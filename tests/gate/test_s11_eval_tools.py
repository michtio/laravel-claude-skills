"""Builder tests for S11 details the gate does not pin (R19, R20, R21).

    python3 -m unittest discover -s tests/gate -p 'test_s11_eval_tools.py'

- A `setup` case copy keeps its symlinks, and a relative one that leaves the copy (the fixtures'
  `.claude/skills` link) is pointed at its absolute target, so the skills still resolve in the copy.
- An agent's `skills:` preloads are read in each YAML form (one name, a [list], a block list).
- The lexical rank allowance stays below the skill count, so the check can always fail.
- The benchmark names the failing tests from PHPUnit's text output and from laravel/pao's JSON.
- An unknown --only id is a usage error, not an empty run.
Standard library only; no model, no DDEV.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

import lexical_route  # noqa: E402
import release_evals  # noqa: E402


def benchmark_module():
    loader = importlib.machinery.SourceFileLoader("lcs_benchmark_run", str(REPO / "evals/benchmark/run"))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class SetupCopyKeepsWorkingLinks(unittest.TestCase):
    def test_a_link_out_of_the_fixture_is_made_absolute_and_an_inner_link_stays_relative(self):
        root = Path(tempfile.mkdtemp(prefix="lcs-s11-links-"))
        self.addCleanup(subprocess.run, ["rm", "-rf", str(root)])
        (root / "skills/one").mkdir(parents=True)
        (root / "skills/one/SKILL.md").write_text("one\n", encoding="utf-8")
        fixture = root / "evals/fixture"
        (fixture / ".claude").mkdir(parents=True)
        (fixture / "README.md").write_text("fixture\n", encoding="utf-8")
        os.symlink("../../../skills", fixture / ".claude/skills")
        os.symlink("README.md", fixture / "readme-link.md")

        copy = Path(tempfile.mkdtemp(prefix="lcs-s11-copy-")) / "project"
        self.addCleanup(subprocess.run, ["rm", "-rf", str(copy.parent)])
        release_evals.copy_keeping_links(fixture, copy)

        self.assertTrue((copy / ".claude/skills").is_symlink(), "the link is kept as a link")
        self.assertEqual((copy / ".claude/skills/one/SKILL.md").read_text(encoding="utf-8"), "one\n",
                         "the skills resolve from the copy")
        self.assertTrue(os.path.isabs(os.readlink(copy / ".claude/skills")))
        self.assertEqual(os.readlink(copy / "readme-link.md"), "README.md", "a link inside the fixture stays relative")


class AgentPreloads(unittest.TestCase):
    def preloads(self, frontmatter: str) -> list:
        root = Path(tempfile.mkdtemp(prefix="lcs-s11-agents-"))
        self.addCleanup(subprocess.run, ["rm", "-rf", str(root)])
        (root / "agents").mkdir()
        (root / "agents/probe.md").write_text(f"---\nname: probe\n{frontmatter}\n---\n\nBody.\n", encoding="utf-8")
        original = release_evals.REPO
        release_evals.REPO = root
        try:
            return release_evals.preloads("probe")
        finally:
            release_evals.REPO = original

    def test_each_yaml_form_is_read(self):
        self.assertEqual(self.preloads("skills: laravel-pitfalls"), ["laravel-pitfalls"])
        self.assertEqual(self.preloads("skills: [laravel-pitfalls, laravel-package-verdicts]"),
                         ["laravel-pitfalls", "laravel-package-verdicts"])
        self.assertEqual(self.preloads("skills:\n  - laravel-pitfalls\n  - 'laravel-package-verdicts'\nmodel: opus"),
                         ["laravel-pitfalls", "laravel-package-verdicts"])
        self.assertEqual(self.preloads("model: opus"), [])


class LexicalAllowance(unittest.TestCase):
    def test_the_allowance_is_below_the_skill_count(self):
        for count in range(2, 25):
            with self.subTest(skills=count):
                self.assertLess(lexical_route.allowance(count), count)
                self.assertGreaterEqual(lexical_route.allowance(count), 1)
        self.assertEqual(lexical_route.allowance(3), 1)
        self.assertEqual(lexical_route.allowance(40), 3, "never looser than the Craft pack's 3")


class BenchmarkFailingTests(unittest.TestCase):
    def test_names_come_from_pao_json_and_from_phpunit_text(self):
        bench = benchmark_module()
        pao = '{"failures":[{"test":"Tests\\\\Feature\\\\Exports\\\\ExportTest::test_ac1_one"},' \
              '{"test":"Tests\\\\Feature\\\\Exports\\\\ExportTest::test_ac2_two"}]}'
        text = "1) Tests\\Feature\\Reports\\SignupsTest::test_ac3_three\nFailed asserting that false is true."
        self.assertEqual(bench.failing_tests(pao), ["Tests\\Feature\\Exports\\ExportTest::test_ac1_one",
                                                    "Tests\\Feature\\Exports\\ExportTest::test_ac2_two"])
        self.assertEqual(bench.failing_tests(text), ["Tests\\Feature\\Reports\\SignupsTest::test_ac3_three"])
        self.assertEqual(bench.failing_tests(pao + pao), bench.failing_tests(pao), "each name once")


class ReleaseOnlyIds(unittest.TestCase):
    def test_an_unknown_only_id_is_a_usage_error(self):
        proc = subprocess.run([sys.executable, "scripts/release_evals.py", "--dry-run", "--no-cache",
                               "--only", "planner-avoid-verdict,no-such-case"], cwd=REPO, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("unknown case id(s): no-such-case", proc.stderr)


if __name__ == "__main__":
    unittest.main()
