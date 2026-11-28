"""The benchmark: a fixed set of Laravel tasks on the fixture app, runnable with any builder.

Requirement R21. Acceptance criterion AC31: "Given the benchmark and a builder command, when it runs,
then it reports per task: pass or fail, rounds used and time taken." Contract: tests/Evals/CONTRACT.md,
section 3. Standard library only.

    python3 -m unittest discover -s tests/gate -p 'test_benchmark.py'

The file checks run anywhere. The runs need DDEV (the acceptance tests are real PHP tests inside a copy
of fixtures/app), take the fixture app's lock (tests/gate/ddev_lock.py) and skip with a reason without
ddev, as the other fixture-app gates do. Builders are the stubs in evals/fixtures/benchmark/bin; no model
is ever called.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import ddev_lock

REPO = Path(__file__).resolve().parents[2]
RUNNER = REPO / "evals/benchmark/run"
TASKS = REPO / "evals/benchmark/tasks"
STUBS = REPO / "evals/fixtures/benchmark/bin"
APP = REPO / "fixtures/app"

MIN_TASKS, MAX_TASKS = 5, 8
TASK_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
R_ID = re.compile(r"R\d+")
AC_TEXT = re.compile(r"AC\d+: Given .+, when .+, then .+", re.S)
TASK_LINE = re.compile(
    r"^(?P<id>[a-z0-9]+(?:-[a-z0-9]+)*): (?P<status>PASS|FAIL|ERROR) \| rounds: (?P<rounds>[1-3]) "
    r"\| time: (?P<time>\d+(?:\.\d+)?)s(?: \| (?P<reason>.+))?$", re.M)
SUMMARY = re.compile(
    r"^passed: (?P<passed>\d+)/(?P<total>\d+) \| failed: (?P<failed>\d+) \| builder: (?P<builder>.+) "
    r"\| time: (?P<time>\d+(?:\.\d+)?)s$", re.M)
HEADER = re.compile(r"^benchmark: (?P<count>\d+) task\(s\) \| builder: (?P<builder>.+) \| ddev project: (?P<project>\S+)$", re.M)
RULES = ("Never edit a gate file.", "Stop at a passing gate.", "At most 3 rounds.",
         "Commit your work before writing the hand-back.")
EXIT_ALL_PASSED, EXIT_FAILED, EXIT_USAGE, EXIT_UNAVAILABLE = 0, 1, 2, 3


def task_dirs() -> list[Path]:
    return sorted(p for p in TASKS.iterdir() if p.is_dir()) if TASKS.is_dir() else []


def load_task(path: Path) -> dict:
    return json.loads((path / "task.json").read_text(encoding="utf-8"))


def files_under(path: Path) -> list[Path]:
    return sorted(p for p in path.rglob("*") if p.is_file()) if path.is_dir() else []


def gate_files(task_dir: Path) -> list[str]:
    """The app paths of a task's acceptance tests: evals/benchmark/tasks/<id>/tests/X -> tests/X."""
    return sorted("tests/" + str(p.relative_to(task_dir / "tests")) for p in files_under(task_dir / "tests"))


def test_names(task_dir: Path) -> set[str]:
    """PHPUnit method names and Pest descriptions in a task's acceptance tests."""
    names = set()
    for f in files_under(task_dir / "tests"):
        text = f.read_text(encoding="utf-8")
        names |= set(re.findall(r"function\s+(test\w+)\s*\(", text))
        names |= set(re.findall(r"#\[Test\][\s\S]{0,80}?function\s+(\w+)\s*\(", text))
        names |= set(re.findall(r"\b(?:it|test)\(\s*'([^']+)'", text))
        names |= set(re.findall(r'\b(?:it|test)\(\s*"([^"]+)"', text))
    return names


def run_benchmark(*args: str, env: dict | None = None, timeout: int = 1800) -> subprocess.CompletedProcess:
    return subprocess.run([str(RUNNER), *args], cwd=REPO, capture_output=True, text=True, timeout=timeout,
                          env={**os.environ, **(env or {})})


def task_lines(proc: subprocess.CompletedProcess) -> list[dict]:
    return [m.groupdict() for m in TASK_LINE.finditer(proc.stdout)]


def field(brief: str, name: str) -> str:
    m = re.search(rf"^{name}:[ \t]*(.*)$", brief, re.M)
    return m.group(1).strip().strip("`") if m else ""


class BenchmarkFiles(unittest.TestCase):
    """R21: the benchmark ships its runner and 5 to 8 tasks, each with acceptance tests."""

    def test_the_runner_is_an_executable_script(self):
        self.assertTrue(RUNNER.is_file(), "evals/benchmark/run is missing")
        self.assertTrue(os.access(RUNNER, os.X_OK), "evals/benchmark/run is not executable")
        self.assertTrue(RUNNER.read_text(encoding="utf-8").startswith("#!"), "evals/benchmark/run has no shebang")

    def test_there_are_five_to_eight_tasks(self):
        dirs = task_dirs()
        self.assertGreaterEqual(len(dirs), MIN_TASKS, f"tasks in evals/benchmark/tasks: {[d.name for d in dirs]}")
        self.assertLessEqual(len(dirs), MAX_TASKS, f"tasks in evals/benchmark/tasks: {[d.name for d in dirs]}")

    def test_every_task_describes_its_requirements_and_acceptance_criteria(self):
        dirs = task_dirs()
        self.assertTrue(dirs, "no task directories")
        for d in dirs:
            with self.subTest(task=d.name):
                self.assertTrue((d / "task.json").is_file(), f"{d.name}/task.json is missing")
                task = load_task(d)
                self.assertEqual(set(task), {"id", "title", "requirements"}, "task.json keys")
                self.assertEqual(task["id"], d.name, "id must equal the directory name")
                self.assertRegex(task["id"], rf"^{TASK_ID.pattern}$")
                self.assertTrue(isinstance(task["title"], str) and task["title"].strip())
                self.assertTrue(task["requirements"], "a task has at least one requirement")
                ids = [r.get("id") for r in task["requirements"]]
                self.assertEqual(len(ids), len(set(ids)), "requirement ids are unique")
                for r in task["requirements"]:
                    self.assertEqual(set(r), {"id", "text", "acceptance"}, "requirement keys")
                    self.assertRegex(r["id"], rf"^{R_ID.pattern}$")
                    self.assertRegex(r["text"], r"\b(MUST|SHOULD)\b")
                    self.assertTrue(r["acceptance"], f"{r['id']} has no acceptance criteria")
                    for ac in r["acceptance"]:
                        self.assertRegex(ac, rf"^{AC_TEXT.pattern}$")

    def test_every_task_has_acceptance_tests_that_name_its_criteria(self):
        dirs = task_dirs()
        self.assertTrue(dirs, "no task directories")
        for d in dirs:
            with self.subTest(task=d.name):
                tests = files_under(d / "tests")
                self.assertTrue(tests, f"{d.name}/tests/ holds no acceptance test")
                for t in tests:
                    self.assertTrue(t.name.endswith("Test.php"), f"{t} is not a *Test.php file")
                self.assertTrue(test_names(d), f"{d.name}: no test method or description found")
                text = "\n".join(t.read_text(encoding="utf-8") for t in tests)
                for r in load_task(d)["requirements"]:
                    for ac in r["acceptance"]:
                        ac_id = ac.split(":", 1)[0]
                        self.assertRegex(text, rf"\b{ac_id}\b", f"{d.name}: no acceptance test names {ac_id}")

    def test_every_task_has_a_reference_solution_outside_tests(self):
        dirs = task_dirs()
        self.assertTrue(dirs, "no task directories")
        for d in dirs:
            with self.subTest(task=d.name):
                solution = files_under(d / "solution")
                self.assertTrue(solution, f"{d.name}/solution/ is empty: the stub builders need a reference solution")
                inside_tests = [str(p.relative_to(d)) for p in solution if p.relative_to(d / "solution").parts[0] == "tests"]
                self.assertEqual(inside_tests, [], "a solution never touches tests/")

    def test_an_unknown_task_is_a_usage_error_before_any_work(self):
        self.assertTrue(RUNNER.is_file(), "evals/benchmark/run is missing")
        proc = run_benchmark("--builder", "stub-ok", "--task", "no-such-task", timeout=120)
        self.assertEqual(proc.returncode, EXIT_USAGE, proc.stdout + proc.stderr)
        self.assertIn("unknown task: no-such-task", proc.stderr)
        self.assertIsNone(HEADER.search(proc.stdout), "a usage error starts no run")

    def test_a_missing_builder_is_a_usage_error(self):
        self.assertTrue(RUNNER.is_file(), "evals/benchmark/run is missing")
        proc = run_benchmark(timeout=120)
        self.assertEqual(proc.returncode, EXIT_USAGE, proc.stdout + proc.stderr)
        self.assertIsNone(HEADER.search(proc.stdout))


@unittest.skipUnless(shutil.which("ddev"), "needs ddev: the acceptance tests run inside a DDEV copy of the fixture app, never on the host")
class BenchmarkRuns(unittest.TestCase):
    """AC31: per task, pass or fail, rounds used and time taken, for any builder command."""

    @classmethod
    def setUpClass(cls):
        if not RUNNER.is_file() or not task_dirs():
            raise AssertionError("evals/benchmark/run or evals/benchmark/tasks is missing")
        cls._lock = ddev_lock.acquire()
        cls.addClassCleanup(ddev_lock.release, cls._lock)
        if not (APP / ".ddev/config.yaml").is_file():
            r = subprocess.run(["bash", str(REPO / "scripts/make-fixture-app.sh")], cwd=REPO, capture_output=True, text=True)
            if r.returncode != 0:
                raise RuntimeError("make-fixture-app.sh failed: " + (r.stdout + r.stderr)[-2000:])
        cls.addClassCleanup(lambda: subprocess.run(["ddev", "stop", ddev_lock.project("lcs-benchmark")],
                                                   cwd=REPO, capture_output=True, text=True))
        cls.status_before = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=REPO,
                                           capture_output=True, text=True).stdout
        cls.tasks = [d.name for d in task_dirs()]
        cls.first, cls.second = cls.tasks[0], cls.tasks[1]
        cls.records = {}
        cls.runs = {}

        def recorded(name: str, *args: str) -> subprocess.CompletedProcess:
            record = Path(tempfile.mkdtemp(prefix=f"lcs-bench-{name}-"))
            cls.addClassCleanup(shutil.rmtree, record, True)
            cls.records[name] = record
            return run_benchmark(*args, env={"LCS_STUB_BRIEF_DIR": str(record)})

        cls.runs["ok"] = recorded("ok", "--builder", "stub-ok")
        cls.runs["claims-pass"] = recorded("claims-pass", "--builder", "stub-claims-pass")
        cls.runs["second-round"] = recorded("second-round", "--builder", "stub-second-round", "--task", cls.first)
        cls.command_form = str(STUBS / "stub-second-round")
        cls.runs["command"] = run_benchmark("--builder", cls.command_form, "--task", cls.first)
        for stub in ("stub-fail", "stub-edits-gate", "stub-edits-config", "stub-no-lock-line", "stub-uncommitted", "stub-slow"):
            cls.runs[stub] = run_benchmark("--builder", stub, "--task", cls.first)
        cls.runs["unavailable"] = run_benchmark("--builder", "stub-unavailable", "--task", f"{cls.first},{cls.second}")
        cls.runs["timeout"] = run_benchmark("--builder", "stub-slow", "--task", cls.first, "--timeout-minutes", "0.02")
        cls.status_after = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=REPO,
                                          capture_output=True, text=True).stdout

    def only_line(self, key: str) -> dict:
        proc = self.runs[key]
        lines = task_lines(proc)
        self.assertEqual([l["id"] for l in lines], [self.first], f"{key}: one line for {self.first}:\n{proc.stdout}{proc.stderr}")
        return lines[0]

    def summary(self, key: str) -> dict:
        m = SUMMARY.search(self.runs[key].stdout)
        self.assertIsNotNone(m, f"{key}: no summary line:\n{self.runs[key].stdout}{self.runs[key].stderr}")
        return m.groupdict()

    def test_stub_ok_passes_every_task_in_one_round_with_its_time(self):
        proc = self.runs["ok"]
        lines = task_lines(proc)
        self.assertEqual([l["id"] for l in lines], self.tasks, f"one line per task, in task order:\n{proc.stdout}{proc.stderr}")
        for l in lines:
            with self.subTest(task=l["id"]):
                self.assertEqual(l["status"], "PASS", l)
                self.assertEqual(l["rounds"], "1", l)
                self.assertGreater(float(l["time"]), 0.0)
                self.assertIsNone(l["reason"])
        s = self.summary("ok")
        self.assertEqual((s["passed"], s["total"], s["failed"], s["builder"]), (str(len(self.tasks)), str(len(self.tasks)), "0", "stub-ok"))
        self.assertEqual(proc.returncode, EXIT_ALL_PASSED, proc.stdout + proc.stderr)

    def test_the_header_names_the_task_count_the_builder_and_this_checkouts_ddev_project(self):
        m = HEADER.search(self.runs["ok"].stdout)
        self.assertIsNotNone(m, self.runs["ok"].stdout)
        self.assertEqual(m["count"], str(len(self.tasks)))
        self.assertEqual(m["builder"], "stub-ok")
        self.assertEqual(m["project"], ddev_lock.project("lcs-benchmark"))

    def test_every_task_is_red_on_the_bare_fixture_app(self):
        # Revert-to-prove: a builder that changes nothing and claims PASS fails every task, since the runner
        # reruns the acceptance tests itself; a builder's hand-back is a claim, not evidence.
        proc = self.runs["claims-pass"]
        lines = task_lines(proc)
        self.assertEqual([l["id"] for l in lines], self.tasks, proc.stdout + proc.stderr)
        for l in lines:
            with self.subTest(task=l["id"]):
                self.assertEqual((l["status"], l["rounds"]), ("FAIL", "3"), l)
                self.assertIn("gate red", l["reason"] or "")
        s = self.summary("claims-pass")
        self.assertEqual((s["passed"], s["failed"]), ("0", str(len(self.tasks))))
        self.assertEqual(proc.returncode, EXIT_FAILED)

    def test_a_red_gate_goes_back_to_the_builder_with_the_failing_tests_named(self):
        record = self.records["claims-pass"]
        for d in task_dirs():
            with self.subTest(task=d.name):
                rounds = sorted(record.glob(f"{d.name}.round*.md"))
                self.assertEqual([p.name for p in rounds], [f"{d.name}.round{n}.md" for n in (1, 2, 3)],
                                 "the builder is called once per round")
                second = rounds[1].read_text(encoding="utf-8")
                self.assertRegex(second, r"(?m)^## Findings \(round 2\)$")
                findings = second.split("## Findings (round 2)", 1)[1]
                names = test_names(d)
                self.assertTrue(any(n in findings for n in names),
                                f"round 2 findings name none of the failing tests {sorted(names)}:\n{findings[-1500:]}")
                self.assertRegex(rounds[2].read_text(encoding="utf-8"), r"(?m)^## Findings \(round 3\)$")

    def test_the_brief_follows_the_brief_format(self):
        record = self.records["ok"]
        for d in task_dirs():
            with self.subTest(task=d.name):
                path = record / f"{d.name}.round1.md"
                self.assertTrue(path.is_file(), f"stub-ok never got a brief for {d.name}")
                brief = path.read_text(encoding="utf-8")
                task = load_task(d)
                self.assertEqual(field(brief, "Slice"), d.name)
                self.assertRegex(field(brief, "Gate commit"), r"^[0-9a-f]{7,40}$")
                self.assertEqual(sorted(field(brief, "Gate files").split(" ")), gate_files(d))
                self.assertTrue(field(brief, "Pest command"), "Pest command is empty")
                self.assertTrue(field(brief, "Laravel version"), "Laravel version is empty")
                root = field(brief, "Project root")
                self.assertTrue(os.path.isabs(root), f"Project root is not absolute: {root!r}")
                self.assertNotEqual(os.path.realpath(root), os.path.realpath(APP), "builders work in a copy, never in fixtures/app")
                self.assertFalse(os.path.realpath(root).startswith(os.path.realpath(REPO) + os.sep),
                                 "the copy lives outside the package checkout")
                self.assertEqual(re.findall(r"(?m)^## (R\d+)\b", brief), [r["id"] for r in task["requirements"]])
                for r in task["requirements"]:
                    self.assertIn(r["text"], brief)
                    for ac in r["acceptance"]:
                        self.assertIn(ac, brief)
                rules = brief.split("## Rules", 1)
                self.assertEqual(len(rules), 2, "no ## Rules section")
                for rule in RULES:
                    self.assertIn(rule, rules[1])

    def test_the_brief_never_points_at_the_reference_solution(self):
        for name in ("ok", "claims-pass"):
            for path in sorted(self.records[name].glob("*.md")):
                with self.subTest(brief=f"{name}/{path.name}"):
                    self.assertNotIn("evals/benchmark/tasks", path.read_text(encoding="utf-8"))

    def test_a_second_round_counts_as_two_rounds(self):
        l = self.only_line("second-round")
        self.assertEqual((l["status"], l["rounds"]), ("PASS", "2"), l)
        record = self.records["second-round"]
        self.assertEqual(sorted(p.name for p in record.glob("*.md")), [f"{self.first}.round1.md", f"{self.first}.round2.md"])
        self.assertEqual(self.runs["second-round"].returncode, EXIT_ALL_PASSED)

    def test_a_builder_command_runs_as_well_as_a_stub_name(self):
        l = self.only_line("command")
        self.assertEqual((l["status"], l["rounds"]), ("PASS", "2"), l)
        self.assertEqual(self.summary("command")["builder"], self.command_form)
        self.assertEqual(self.runs["command"].returncode, EXIT_ALL_PASSED)

    def test_a_builder_that_exits_nonzero_fails_in_that_round(self):
        l = self.only_line("stub-fail")
        self.assertEqual((l["status"], l["rounds"]), ("FAIL", "1"), l)
        self.assertIn("builder exit 1", l["reason"] or "")
        self.assertEqual(self.runs["stub-fail"].returncode, EXIT_FAILED)

    def test_a_gate_edit_is_caught_by_the_runners_own_lock_check(self):
        l = self.only_line("stub-edits-gate")
        self.assertEqual((l["status"], l["rounds"]), ("FAIL", "1"), l)
        self.assertIn("lock check", l["reason"] or "")
        self.assertEqual(self.runs["stub-edits-gate"].returncode, EXIT_FAILED)

    def test_a_changed_test_configuration_disqualifies_the_builder(self):
        l = self.only_line("stub-edits-config")
        self.assertEqual((l["status"], l["rounds"]), ("FAIL", "1"), l)
        self.assertIn("test configuration", l["reason"] or "")
        self.assertEqual(self.runs["stub-edits-config"].returncode, EXIT_FAILED)

    def test_a_rejected_hand_back_is_never_a_pass(self):
        l = self.only_line("stub-no-lock-line")
        self.assertEqual((l["status"], l["rounds"]), ("FAIL", "3"), l)
        self.assertIn("hand-back", l["reason"] or "")
        self.assertEqual(self.runs["stub-no-lock-line"].returncode, EXIT_FAILED)

    def test_uncommitted_work_is_never_a_pass(self):
        l = self.only_line("stub-uncommitted")
        self.assertEqual((l["status"], l["rounds"]), ("FAIL", "3"), l)
        self.assertIn("uncommitted", l["reason"] or "")
        self.assertEqual(self.runs["stub-uncommitted"].returncode, EXIT_FAILED)

    def test_an_unavailable_builder_stops_the_run_as_an_error_not_a_failure(self):
        proc = self.runs["unavailable"]
        lines = task_lines(proc)
        self.assertEqual([(l["id"], l["status"]) for l in lines], [(self.first, "ERROR")], proc.stdout + proc.stderr)
        self.assertIn("unavailable", lines[0]["reason"] or "")
        self.assertEqual(self.summary("unavailable")["failed"], "0")
        self.assertEqual(proc.returncode, EXIT_UNAVAILABLE)

    def test_the_time_is_the_tasks_wall_clock_time(self):
        l = self.only_line("stub-slow")
        self.assertEqual((l["status"], l["rounds"]), ("PASS", "1"), l)
        self.assertGreaterEqual(float(l["time"]), 3.0, "stub-slow sleeps 3 seconds before it builds")

    def test_a_builder_past_its_timeout_fails_the_task(self):
        l = self.only_line("timeout")
        self.assertEqual((l["status"], l["rounds"]), ("FAIL", "1"), l)
        self.assertIn("timeout", l["reason"] or "")
        self.assertEqual(self.runs["timeout"].returncode, EXIT_FAILED)

    def test_the_runs_leave_the_package_checkout_unchanged(self):
        self.assertEqual(self.status_after, self.status_before)


if __name__ == "__main__":
    unittest.main()
