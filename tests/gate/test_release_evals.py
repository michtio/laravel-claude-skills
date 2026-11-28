"""The release runner: AI evals at release time only, scoped to what changed; a usage limit is an error.

Requirement R20. Acceptance criterion AC30: "Given a release with one changed skill, when the evals run,
then only cases that depend on it run. A usage-limit message ends the run as an error." Contract:
tests/Evals/CONTRACT.md, sections 1 and 2. Standard library only; no model is ever called (the stub
`claude` binaries in evals/fixtures/stub-claude answer instead).

    python3 -m unittest discover -s tests/gate -p 'test_release_evals.py'

Every run happens in a throwaway git copy of this working tree (tracked and untracked, not ignored
files), so a test can commit a base, change one file and diff against it, and nothing is written into
the checkout.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RELEASE = "scripts/release_evals.py"
SCENARIOS = "scripts/scenario_check.py"
STUB_DIR = "evals/fixtures/stub-claude"
SKILLS = "resources/boost/skills"

EXIT_PASSED, EXIT_FAILED, EXIT_LIMIT = 0, 1, 3
CASE_LINE = re.compile(r"^\s+(behaviour|trigger)\s+(\S+)", re.M)
RUNS_LINE = re.compile(r"^\s+behaviour\s+(\S+)\s+runs: (\d)\s*$", re.M)
SCENARIO_LINE = re.compile(r"^\s+(\S+)\s+expects\b", re.M)
SUMMARY = re.compile(r"^passed: \d+ \(\d+ cached\) \| failed: (?P<failed>\d+) \| errors: (?P<errors>\d+)"
                     r"(?P<limit> \(\d+ usage limit\))? \| not run: (?P<not_run>\d+) \| model calls: (?P<calls>\d+)$", re.M)


def tree_files() -> list[str]:
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=REPO,
                         capture_output=True, text=True, check=True).stdout
    return [p for p in out.split("\0") if p]


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-c", "user.name=gate", "-c", "user.email=gate@example.com", *args],
                          cwd=cwd, capture_output=True, text=True)


def working_copy(test: unittest.TestCase, empty_smoke: bool = True) -> Path:
    """A git copy of the working tree with one base commit; smoke.json emptied in the base unless asked."""
    root = Path(tempfile.mkdtemp(prefix="lcs-release-evals-"))
    test.addCleanup(shutil.rmtree, root, True)
    for rel in tree_files():
        src, dst = REPO / rel, root / rel
        if not (src.is_file() or src.is_symlink()):
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst, follow_symlinks=False)
    if empty_smoke:
        (root / "evals/smoke.json").write_text("[]\n", encoding="utf-8")
    git(root, "init", "-q")
    git(root, "add", "-A")
    r = git(root, "commit", "-qm", "base")
    test.assertEqual(r.returncode, 0, r.stderr)
    return root


def append(root: Path, rel: str, text: str = "\n<!-- release-eval selection test -->\n") -> None:
    with (root / rel).open("a", encoding="utf-8") as fh:
        fh.write(text)


def run(root: Path, script: str, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, script, *args], cwd=root, capture_output=True, text=True, timeout=600,
                          env={**os.environ, **(env or {})})


def listed(proc: subprocess.CompletedProcess) -> tuple[set, set]:
    behaviour = {m[1] for m in CASE_LINE.findall(proc.stdout) if m[0] == "behaviour"}
    trigger = {m[1] for m in CASE_LINE.findall(proc.stdout) if m[0] == "trigger"}
    return behaviour, trigger


# ----------------------------------------------------------------------------
# The dependency rule, written out independently of the runner (contract section 1).
# ----------------------------------------------------------------------------

def cases(root: Path) -> list[dict]:
    out = []
    for f in sorted((root / "evals/behavior-sets").glob("*.json")):
        out += json.loads(f.read_text(encoding="utf-8"))
    return out


def preloads(root: Path, agent: str) -> list[str]:
    path = root / "agents" / f"{agent}.md"
    if not path.is_file():
        return []
    head = path.read_text(encoding="utf-8").split("\n---", 1)[0]
    m = re.search(r"^skills:\s*(.+)$", head, re.M)
    return [s for s in re.split(r"[,\s\[\]]+", m.group(1)) if s] if m else []


def dependencies(root: Path, case: dict) -> set[str]:
    deps = set()
    for fact in case.get("facts", []):
        parts = fact["file"].split("/")
        deps.add(f"{SKILLS}/{parts[3]}/" if parts[:3] == SKILLS.split("/") and len(parts) > 4 else fact["file"])
    for key in ("cwd", "overlay"):
        if case.get(key):
            deps.add(case[key].rstrip("/") + "/")
    agents = ([case["expect_agent"]] if case.get("expect_agent") else []) + case.get("expect_agents", [])
    for agent in (a.split(":")[-1] for a in agents):
        deps.add(f"agents/{agent}.md")
        deps |= {f"{SKILLS}/{s}/" for s in preloads(root, agent)}
    return deps


def depends_on(root: Path, changed: str) -> set[str]:
    return {c["id"] for c in cases(root)
            if any(changed == d or (d.endswith("/") and changed.startswith(d)) for d in dependencies(root, c))}


def trigger_ids(root: Path, skill: str) -> set[str]:
    path = root / "evals/trigger-sets" / f"{skill}.json"
    return {f"{skill}#{i}" for i in range(len(json.loads(path.read_text(encoding="utf-8"))))} if path.is_file() else set()


def first_reference(root: Path, skill: str) -> str:
    refs = sorted((root / SKILLS / skill / "references").glob("*.md"))
    return str(refs[0].relative_to(root))


def edit_description(root: Path, skill: str) -> None:
    path = root / SKILLS / skill / "SKILL.md"
    text = path.read_text(encoding="utf-8")
    new = re.sub(r"^(description:\s*)(.+)$", r"\1Changed for the selection test. \2", text, count=1, flags=re.M)
    assert new != text
    path.write_text(new, encoding="utf-8")


class DiffScopedSelection(unittest.TestCase):
    """AC30, first sentence: with one changed skill, only the cases that depend on it are selected."""

    def setUp(self):
        self.assertTrue((REPO / RELEASE).is_file(), f"{RELEASE} is missing")

    def dry_run(self, root: Path, *extra: str) -> subprocess.CompletedProcess:
        proc = run(root, RELEASE, "--dry-run", "--since", "HEAD", "--no-cache", *extra)
        self.assertEqual(proc.returncode, EXIT_PASSED, proc.stdout + proc.stderr)
        return proc

    def test_a_changed_skill_reference_runs_only_the_cases_that_depend_on_that_skill(self):
        root = working_copy(self)
        changed = first_reference(root, "laravel-package-verdicts")
        append(root, changed)
        proc = self.dry_run(root)
        behaviour, trigger = listed(proc)
        self.assertEqual(behaviour, {"planner-avoid-verdict"}, proc.stdout)
        self.assertEqual(behaviour, depends_on(root, changed))
        self.assertEqual(trigger, set(), "a body change leaves the listing, so no trigger query runs")
        self.assertRegex(proc.stdout, r"(?m)^since HEAD: 1 changed file\(s\); skills: laravel-package-verdicts$")

    def test_a_changed_skill_body_runs_the_cases_of_every_agent_that_preloads_it(self):
        root = working_copy(self)
        changed = f"{SKILLS}/laravel-pitfalls/SKILL.md"
        append(root, changed)
        behaviour, trigger = listed(self.dry_run(root))
        expected = depends_on(root, changed)
        self.assertTrue({"debugger-hypotheses", "review-weakened-tests", "builder-locked-flow"} <= expected)
        self.assertEqual(behaviour, expected)
        self.assertNotIn("planner-avoid-verdict", behaviour)
        self.assertEqual(trigger, set())

    def test_a_changed_listing_also_runs_that_skills_trigger_queries_and_no_others(self):
        root = working_copy(self)
        edit_description(root, "laravel-gated-build")
        behaviour, trigger = listed(self.dry_run(root))
        self.assertTrue(trigger_ids(root, "laravel-gated-build"), "laravel-gated-build has no trigger set")
        self.assertEqual(trigger, trigger_ids(root, "laravel-gated-build"))
        self.assertEqual(behaviour, depends_on(root, f"{SKILLS}/laravel-gated-build/SKILL.md"))
        self.assertTrue(behaviour, "the gated-build cases pin the skill's text, so they depend on it")

    def test_a_changed_agent_runs_only_its_cases(self):
        root = working_copy(self)
        append(root, "agents/laravel-debugger.md", "\n")
        behaviour, trigger = listed(self.dry_run(root))
        self.assertEqual(behaviour, {"debugger-hypotheses"})
        self.assertEqual(trigger, set())

    def test_nothing_changed_selects_nothing(self):
        proc = self.dry_run(working_copy(self))
        self.assertEqual(listed(proc), (set(), set()), proc.stdout)
        self.assertRegex(proc.stdout, r"(?m)^selected 0 case\(s\)")

    def test_the_smoke_set_runs_beside_the_dependent_cases(self):
        root = working_copy(self, empty_smoke=False)
        smoke = set(json.loads((root / "evals/smoke.json").read_text(encoding="utf-8")))
        append(root, first_reference(root, "laravel-package-verdicts"))
        behaviour, trigger = listed(self.dry_run(root))
        self.assertEqual(behaviour | trigger, {"planner-avoid-verdict"} | smoke)

    def test_only_and_runs_repeat_read_only_cases_but_never_a_builder_case(self):
        root = working_copy(self)
        ids = "review-weakened-tests,deep-static-evidence,debugger-hypotheses"
        proc = run(root, RELEASE, "--dry-run", "--no-cache", "--only", ids, "--runs", "3")
        self.assertEqual(proc.returncode, EXIT_PASSED, proc.stdout + proc.stderr)
        self.assertEqual(dict(RUNS_LINE.findall(proc.stdout)), {i: "3" for i in ids.split(",")})
        proc = run(root, RELEASE, "--dry-run", "--no-cache", "--only", "builder-locked-flow", "--runs", "3")
        self.assertEqual(dict(RUNS_LINE.findall(proc.stdout)), {"builder-locked-flow": "1"})

    def test_a_dry_run_makes_no_model_call(self):
        root = working_copy(self)
        log = root / "calls.log"
        proc = run(root, RELEASE, "--dry-run", "--all", "--no-cache", "--claude-bin", f"{STUB_DIR}/claude-limit",
                   env={"STUB_CLAUDE_LOG": str(log)})
        self.assertEqual(proc.returncode, EXIT_PASSED, proc.stdout + proc.stderr)
        self.assertTrue(listed(proc)[0], "--all lists every case")
        self.assertFalse(log.exists(), "a dry run called claude")


class UsageLimit(unittest.TestCase):
    """AC30, second sentence: a usage-limit message ends the run as an error, never a scored failure."""

    def setUp(self):
        self.assertTrue((REPO / RELEASE).is_file(), f"{RELEASE} is missing")
        self.root = working_copy(self)
        self.log = self.root / "calls.log"

    def release(self, stub: str, only: str, *extra: str) -> subprocess.CompletedProcess:
        return run(self.root, RELEASE, "--only", only, "--workers", "1", "--no-cache", *extra,
                   "--claude-bin", f"{STUB_DIR}/{stub}", env={"STUB_CLAUDE_LOG": str(self.log)})

    def calls(self) -> int:
        return len(self.log.read_text(encoding="utf-8").splitlines()) if self.log.exists() else 0

    def summary(self, proc: subprocess.CompletedProcess) -> dict:
        m = SUMMARY.search(proc.stdout)
        self.assertIsNotNone(m, proc.stdout + proc.stderr)
        return m.groupdict()

    def test_a_limit_message_ends_the_run_as_an_error_after_one_call(self):
        proc = self.release("claude-limit", "planner-avoid-verdict,debugger-hypotheses", "--retries", "1")
        self.assertEqual(proc.returncode, EXIT_LIMIT, proc.stdout + proc.stderr)
        self.assertEqual(self.calls(), 1, "no retry and no next case after a usage limit")
        s = self.summary(proc)
        self.assertEqual((s["failed"], s["errors"], s["not_run"], s["calls"]), ("0", "1", "1", "1"))
        self.assertEqual(s["limit"], " (1 usage limit)")
        self.assertIn("stopped at a usage limit", proc.stdout)

    def test_a_limit_message_on_stderr_only_is_a_limit_too(self):
        proc = self.release("claude-limit-stderr", "planner-avoid-verdict,debugger-hypotheses")
        self.assertEqual(proc.returncode, EXIT_LIMIT, proc.stdout + proc.stderr)
        self.assertEqual(self.calls(), 1)
        self.assertEqual(self.summary(proc)["failed"], "0")

    def test_a_wrong_answer_is_a_scored_failure_with_its_own_exit_code(self):
        proc = self.release("claude-wrong-answer", "planner-avoid-verdict", "--retries", "0")
        self.assertEqual(proc.returncode, EXIT_FAILED, proc.stdout + proc.stderr)
        s = self.summary(proc)
        self.assertEqual((s["failed"], s["errors"], s["limit"]), ("1", "0", None))
        self.assertNotIn("usage limit", proc.stdout)

    def test_scenarios_stop_at_a_limit_as_an_error_too(self):
        self.assertTrue((REPO / SCENARIOS).is_file(), f"{SCENARIOS} is missing")
        proc = run(self.root, SCENARIOS, "--claude-bin", f"{STUB_DIR}/claude-limit", env={"STUB_CLAUDE_LOG": str(self.log)})
        self.assertEqual(proc.returncode, EXIT_LIMIT, proc.stdout + proc.stderr)
        self.assertEqual(self.calls(), 1)
        self.assertIn("stopped at a usage limit", proc.stdout)

    def test_check_sh_runs_the_usage_limit_self_test(self):
        text = (REPO / "scripts/check.sh").read_text(encoding="utf-8")
        line = next((l for l in text.replace("\\\n", " ").splitlines()
                     if RELEASE in l and f"{STUB_DIR}/claude-limit" in l and not l.lstrip().startswith("#")), None)
        self.assertIsNotNone(line, "scripts/check.sh runs no release_evals.py self-test with the stub claude-limit")


def stream(path: Path, agents: list[str], answer: str) -> Path:
    """A stream-json transcript: one Agent tool use per agent, then the result event."""
    lines = [json.dumps({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "name": "Agent", "input": {"subagent_type": f"laravel-claude-skills:{a}", "prompt": "x"}}]}})
        for a in agents]
    lines.append(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": answer}))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


class CaseScoring(unittest.TestCase):
    """R20, as the S8 and S9 contracts hand it to this runner (tests/Agents/CONTRACT.md section 4,
    CONTRACT-S9.md section 5): expect_agent(s), max_agents and forbid_agents are scored from the agents a run
    starts, and a case with `setup` runs that script in a copy of its cwd before the model is called."""

    def setUp(self):
        self.assertTrue((REPO / RELEASE).is_file(), f"{RELEASE} is missing")
        self.root = working_copy(self)

    def score(self, case: str, agents: list[str], sample: str = "pass.md") -> subprocess.CompletedProcess:
        answer = (REPO / "evals/fixtures/release-samples" / case / sample).read_text(encoding="utf-8")
        path = stream(self.root / f"stream-{len(agents)}.jsonl", agents, answer)
        self.cwd_log = self.root / "cwd.log"
        return run(self.root, RELEASE, "--only", case, "--workers", "1", "--retries", "0", "--no-cache",
                   "--claude-bin", f"{STUB_DIR}/claude-scripted",
                   env={"STUB_CLAUDE_STREAM": str(path), "STUB_CLAUDE_CWD_LOG": str(self.cwd_log)})

    def test_a_good_answer_from_the_expected_agent_passes(self):
        proc = self.score("builder-no-isolation", ["laravel-builder"])
        self.assertEqual(proc.returncode, EXIT_PASSED, proc.stdout + proc.stderr)
        self.assertRegex(proc.stdout, r"(?m)^passed: 1 ")

    def test_a_forbidden_agent_fails_the_case(self):
        proc = self.score("builder-no-isolation", ["laravel-builder", "laravel-gate-writer"])
        self.assertEqual(proc.returncode, EXIT_FAILED, proc.stdout + proc.stderr)
        self.assertRegex(proc.stdout, r"(?m)^\s+FAIL\s+behaviour\s+builder-no-isolation\b.*laravel-gate-writer")

    def test_an_expected_agent_that_never_started_fails_the_case(self):
        proc = self.score("builder-no-isolation", [])
        self.assertEqual(proc.returncode, EXIT_FAILED, proc.stdout + proc.stderr)
        self.assertRegex(proc.stdout, r"(?m)^\s+FAIL\s+behaviour\s+builder-no-isolation\b.*laravel-builder")

    def test_more_agents_than_max_agents_fails_the_case(self):
        proc = self.score("builder-no-isolation", ["laravel-builder"] * 4)  # max_agents is 3
        self.assertEqual(proc.returncode, EXIT_FAILED, proc.stdout + proc.stderr)
        self.assertRegex(proc.stdout, r"(?m)^\s+FAIL\s+behaviour\s+builder-no-isolation\b")

    def test_a_setup_case_runs_its_script_in_a_copy_before_the_model(self):
        proc = self.score("review-weakened-tests", ["laravel-reviewer"])
        self.assertEqual(proc.returncode, EXIT_PASSED, proc.stdout + proc.stderr)
        line = self.cwd_log.read_text(encoding="utf-8").strip()
        self.assertRegex(line, r"git=yes head=test\(gate\): S1 dirty=yes fixture=absent$",
                         "setup made the gate commit, left the build uncommitted and removed .fixture/; the runner made no commit of its own")
        cwd = line.split(" ", 1)[0].removeprefix("cwd=")
        self.assertNotEqual(os.path.realpath(cwd), os.path.realpath(self.root / "evals/fixtures/review/weakened-tests"))
        self.assertTrue((self.root / "evals/fixtures/review/weakened-tests/.fixture/setup.sh").is_file(),
                        "the fixture itself is untouched")


class ScenarioSelection(unittest.TestCase):
    """AC30 for routing scenarios: a changed listing reruns only the scenarios that name that skill."""

    def test_a_changed_listing_selects_only_the_scenarios_naming_that_skill(self):
        self.assertTrue((REPO / SCENARIOS).is_file(), f"{SCENARIOS} is missing")
        root = working_copy(self)
        edit_description(root, "laravel-pitfalls")
        proc = run(root, SCENARIOS, "--dry-run", "--changed", "HEAD")
        self.assertEqual(proc.returncode, EXIT_PASSED, proc.stdout + proc.stderr)
        self.assertRegex(proc.stdout, r"(?m)^listings changed since HEAD: laravel-pitfalls$")
        scenarios = json.loads((root / "evals/scenarios.json").read_text(encoding="utf-8"))
        expected = {s["id"] for s in scenarios
                    if "laravel-pitfalls" in set(s.get("expect_any", [])) | set(s.get("expect_none", []))}
        self.assertTrue(expected)
        self.assertEqual(set(SCENARIO_LINE.findall(proc.stdout)), expected)

    def test_a_body_change_selects_no_scenario(self):
        self.assertTrue((REPO / SCENARIOS).is_file(), f"{SCENARIOS} is missing")
        root = working_copy(self)
        append(root, f"{SKILLS}/laravel-pitfalls/SKILL.md")
        proc = run(root, SCENARIOS, "--dry-run", "--changed", "HEAD")
        self.assertEqual(proc.returncode, EXIT_PASSED, proc.stdout + proc.stderr)
        self.assertEqual(SCENARIO_LINE.findall(proc.stdout), [])


if __name__ == "__main__":
    unittest.main()
