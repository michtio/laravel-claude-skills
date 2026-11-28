"""The deterministic tier of the evals: lexical routing baseline, trigger sets, scenarios, smoke set, facts.

Requirement R19 (a facts pin for every behaviour case; a lexical routing baseline; a fixture each check
must fail on). Plan S11 gate: `sh scripts/check.sh` green with the lexical baseline recorded
(evals/routing-baseline.json, trigger sets, scenarios.json with at least one scenario per skill,
smoke.json). Contract: tests/Evals/CONTRACT.md, section 1. Standard library only, no model calls.

    python3 -m unittest discover -s tests/gate -p 'test_routing_baseline.py'
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SKILLS = REPO / "resources/boost/skills"
TRIGGERS = REPO / "evals/trigger-sets"
BASELINE = REPO / "evals/routing-baseline.json"
SCENARIOS = REPO / "evals/scenarios.json"
SMOKE = REPO / "evals/smoke.json"
LEXICAL = "scripts/lexical_route.py"
FACTS = "scripts/facts_check.py"
FACT_FIXTURES = {
    # fixture -> the substring its failure message must carry
    "evals/fixtures/facts/builder-runs-2.json": "on a builder case",
    "evals/fixtures/facts/no-facts.json": "no facts",
    "evals/fixtures/facts/stale-fact.json": "no longer contains",
}
MIN_POSITIVE, MIN_NEGATIVE = 5, 3
MAX_SMOKE = 10
SCENARIO_KEYS = {"id", "cwd", "prompt", "expect_any", "expect_none", "max_turns"}


def skills() -> list[str]:
    return sorted(p.parent.name for p in SKILLS.glob("*/SKILL.md"))


def load(path: Path):
    if not path.is_file():
        raise AssertionError(f"{path.relative_to(REPO)} is missing")
    return json.loads(path.read_text(encoding="utf-8"))


def run(*args: str, cwd: Path = REPO) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True, timeout=300)


def behaviour_ids() -> set[str]:
    out = set()
    for f in sorted((REPO / "evals/behavior-sets").glob("*.json")):
        out |= {c["id"] for c in json.loads(f.read_text(encoding="utf-8"))}
    return out


class TriggerSets(unittest.TestCase):
    def test_every_skill_has_a_trigger_set_and_no_set_lacks_a_skill(self):
        names = sorted(p.stem for p in TRIGGERS.glob("*.json"))
        self.assertTrue(skills())
        self.assertEqual(names, skills())

    def test_each_set_has_positives_and_near_miss_negatives(self):
        for skill in skills():
            with self.subTest(skill=skill):
                queries = load(TRIGGERS / f"{skill}.json")
                self.assertIsInstance(queries, list)
                for q in queries:
                    self.assertEqual(set(q), {"query", "should_trigger"})
                    self.assertIsInstance(q["should_trigger"], bool)
                    self.assertTrue(isinstance(q["query"], str) and q["query"].strip())
                texts = [q["query"] for q in queries]
                self.assertEqual(len(texts), len(set(texts)), "duplicate query")
                self.assertGreaterEqual(sum(q["should_trigger"] for q in queries), MIN_POSITIVE)
                self.assertGreaterEqual(sum(not q["should_trigger"] for q in queries), MIN_NEGATIVE)


class LexicalBaseline(unittest.TestCase):
    """R19: the lexical routing baseline is recorded, current, and the check bites."""

    def test_the_baseline_covers_every_trigger_query_exactly(self):
        base = load(BASELINE)
        expected = {f"{s}\t{q['query']}" for s in skills() for q in load(TRIGGERS / f"{s}.json")}
        self.assertEqual(set(base), expected)
        for key, value in base.items():
            self.assertEqual(set(value), {"rank", "top"}, key)
            self.assertIsInstance(value["rank"], int)
            self.assertGreaterEqual(value["rank"], 1)
            self.assertIn(value["top"], skills(), key)

    def test_the_check_passes_on_the_repo(self):
        self.assertTrue((REPO / LEXICAL).is_file(), f"{LEXICAL} is missing")
        proc = run(LEXICAL)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertRegex(proc.stdout, r"(?m)^0 routing regression\(s\)")

    def test_the_recorded_baseline_is_what_the_check_computes_now(self):
        self.assertTrue((REPO / LEXICAL).is_file(), f"{LEXICAL} is missing")
        before = load(BASELINE)
        tmp = Path(tempfile.mkdtemp(prefix="lcs-lexical-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        for rel in ("scripts", "evals/trigger-sets", "resources/boost/skills"):
            shutil.copytree(REPO / rel, tmp / rel, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy2(BASELINE, tmp / "evals/routing-baseline.json")
        proc = run(LEXICAL, "--baseline", cwd=tmp)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(json.loads((tmp / "evals/routing-baseline.json").read_text(encoding="utf-8")), before,
                         "evals/routing-baseline.json is stale: rerun scripts/lexical_route.py --baseline and review the diff")

    def test_the_self_test_fails_on_a_flooded_listing(self):
        self.assertTrue((REPO / LEXICAL).is_file(), f"{LEXICAL} is missing")
        proc = run(LEXICAL, "--self-test")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("routing regression", proc.stdout)

    def test_a_skill_whose_listing_loses_its_words_is_reported(self):
        # With three skills a rank allowance of 3 would let anything pass: the check must bite at this size.
        self.assertTrue((REPO / LEXICAL).is_file(), f"{LEXICAL} is missing")
        tmp = Path(tempfile.mkdtemp(prefix="lcs-listings-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        for skill in skills():
            (tmp / skill).mkdir()
            text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
            if skill == "laravel-pitfalls":
                text = re.sub(r"(?m)^description:.*$", "description: A skill.", text, count=1)
                text = re.sub(r"(?m)^when_to_use:.*$", "when_to_use: Use it.", text, count=1)
            (tmp / skill / "SKILL.md").write_text(text, encoding="utf-8")
        proc = run(LEXICAL, "--listings", str(tmp))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertRegex(proc.stdout, r"(?m)^laravel-pitfalls: positive ranks #\d+")
        self.assertIn("routing regression", proc.stdout)


class Scenarios(unittest.TestCase):
    def test_at_least_one_scenario_per_skill(self):
        scenarios = load(SCENARIOS)
        covered = {s for sc in scenarios for s in sc.get("expect_any", [])}
        self.assertEqual(sorted(set(skills()) - covered), [], "skills without a scenario that expects them")

    def test_each_scenario_is_well_formed(self):
        scenarios = load(SCENARIOS)
        ids = [s.get("id") for s in scenarios]
        self.assertEqual(len(ids), len(set(ids)), "duplicate scenario id")
        for s in scenarios:
            with self.subTest(scenario=s.get("id")):
                self.assertTrue(set(s) <= SCENARIO_KEYS, f"unknown keys {sorted(set(s) - SCENARIO_KEYS)}")
                self.assertRegex(s["id"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
                self.assertTrue((REPO / s["cwd"]).is_dir(), f"cwd {s['cwd']} does not exist")
                self.assertGreaterEqual(len(s["prompt"]), 20)
                for key in ("expect_any", "expect_none"):
                    for name in s.get(key, []):
                        self.assertIn(name, skills(), f"{key} names an unknown skill")

    def test_the_scenario_ids_do_not_collide_with_behaviour_cases(self):
        self.assertEqual({s["id"] for s in load(SCENARIOS)} & behaviour_ids(), set())


class SmokeSet(unittest.TestCase):
    def test_the_smoke_set_names_existing_cases_only(self):
        smoke = load(SMOKE)
        self.assertIsInstance(smoke, list)
        self.assertTrue(smoke, "the smoke set is empty")
        self.assertLessEqual(len(smoke), MAX_SMOKE)
        self.assertEqual(len(smoke), len(set(smoke)), "duplicate smoke id")
        known = behaviour_ids()
        for s in skills():
            path = TRIGGERS / f"{s}.json"
            if path.is_file():
                known |= {f"{s}#{i}" for i in range(len(load(path)))}
        self.assertEqual(sorted(set(smoke) - known), [], "smoke ids that are no case")


class Facts(unittest.TestCase):
    """R19: a facts pin for every behaviour case, checked with no model call."""

    def test_the_facts_check_passes_on_every_behaviour_set(self):
        self.assertTrue((REPO / FACTS).is_file(), f"{FACTS} is missing")
        proc = run(FACTS)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        n = sum(len(json.loads(f.read_text(encoding="utf-8"))) for f in (REPO / "evals/behavior-sets").glob("*.json"))
        self.assertRegex(proc.stdout, rf"(?m)^0 fact failure\(s\) across {n} case\(s\)$")

    def test_each_bad_fixture_fails_for_its_own_reason(self):
        self.assertTrue((REPO / FACTS).is_file(), f"{FACTS} is missing")
        for fixture, message in FACT_FIXTURES.items():
            with self.subTest(fixture=fixture):
                proc = run(FACTS, fixture)
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertIn(message, proc.stdout)


class CheckScript(unittest.TestCase):
    """The plan's gate runs through scripts/check.sh: each new check and its must-fail self-test is wired in."""

    @classmethod
    def setUpClass(cls):
        cls.lines = [l for l in (REPO / "scripts/check.sh").read_text(encoding="utf-8").replace("\\\n", " ").splitlines()
                     if not l.lstrip().startswith("#")]

    def has(self, *parts: str) -> bool:
        return any(all(p in l for p in parts) for l in self.lines)

    def test_the_lexical_check_and_its_self_test_run(self):
        self.assertTrue(self.has("gate", LEXICAL), "no gate line runs scripts/lexical_route.py")
        self.assertTrue(self.has("must_fail", LEXICAL, "--self-test"), "no must_fail line runs the lexical self-test")

    def test_the_facts_check_and_each_bad_fixture_run(self):
        self.assertTrue(self.has("gate", FACTS), "no gate line runs scripts/facts_check.py")
        for fixture, message in FACT_FIXTURES.items():
            with self.subTest(fixture=fixture):
                self.assertTrue(self.has("must_fail", FACTS, fixture, message),
                                f"no must_fail line runs {fixture} with the pattern {message!r}")

    def test_check_sh_passes(self):
        proc = subprocess.run(["sh", "scripts/check.sh"], cwd=REPO, capture_output=True, text=True, timeout=900)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        for name in ("lexical", "facts", "release"):
            with self.subTest(gate=name):
                self.assertRegex(proc.stdout, rf"(?mi)^ok\s+.*{name}", f"check.sh printed no ok line for the {name} gate")


if __name__ == "__main__":
    unittest.main()
