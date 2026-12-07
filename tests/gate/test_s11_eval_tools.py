"""Builder tests for S11 details the gate does not pin (R19, R20, R21).

    python3 -m unittest discover -s tests/gate -p 'test_s11_eval_tools.py'

- A `setup` case copy keeps the symlinks inside the fixture; one that leaves it (the fixtures'
  `.claude/skills` link) is replaced by a copy of its target, so the run never writes into the checkout.
- An agent's `skills:` preloads are read in each YAML form (one name, a [list], a block list).
- The lexical rank allowance stays below the skill count, so the check can always fail.
- The benchmark names the failing tests from PHPUnit's text output and from laravel/pao's JSON.
- An unknown --only id is a usage error, not an empty run (release evals and scenarios); so is a
  --since that names no commit.
- Usage-limit detection reads only failed calls: an answer about a RateLimiter or a usage limit is
  scored; "out of extra usage" stops the run; an overloaded API is a retried harness error.
- A rename counts at both paths; a change to evals/fixtures/routing runs every trigger query; a
  frontmatter key outside the listing selects no scenario.
- The benchmark resolves a relative builder program from the caller's folder, cleans ignored files
  (keeping vendor/ and .ddev/, restoring .env), rebuilds the copy when vendor/ changed, and has --stop.
Standard library only; no model, no DDEV.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import os
import shutil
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
    def test_a_link_out_of_the_fixture_is_copied_in_and_an_inner_link_stays_a_link(self):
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

        self.assertFalse((copy / ".claude/skills").is_symlink(), "a link out of the fixture is replaced by a copy")
        self.assertEqual((copy / ".claude/skills/one/SKILL.md").read_text(encoding="utf-8"), "one\n",
                         "the skills resolve from the copy")
        (copy / ".claude/skills/one/SKILL.md").write_text("changed by the run\n", encoding="utf-8")
        self.assertEqual((root / "skills/one/SKILL.md").read_text(encoding="utf-8"), "one\n",
                         "a write in the copy never reaches the checkout")
        self.assertTrue((copy / "readme-link.md").is_symlink())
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


def tree_copy(test: unittest.TestCase) -> Path:
    """A git copy of this working tree (tracked and untracked, not ignored) with one base commit."""
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=REPO,
                         capture_output=True, text=True, check=True).stdout
    root = Path(tempfile.mkdtemp(prefix="lcs-s11-tree-"))
    test.addCleanup(shutil.rmtree, root, True)
    for rel in (p for p in out.split("\0") if p):
        src, dst = REPO / rel, root / rel
        if not (src.is_file() or src.is_symlink()):
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst, follow_symlinks=False)
    (root / "evals/smoke.json").write_text("[]\n", encoding="utf-8")
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "base"]):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                        *args], cwd=root, check=True, capture_output=True)
    return root


def script(root: Path, name: str, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, f"scripts/{name}", *args], cwd=root, capture_output=True, text=True,
                          timeout=300, env={**os.environ, **(env or {})})


def stub(test: unittest.TestCase, body: str) -> tuple:
    """A stub claude that logs each call and prints `body`'s stream; returns (path, call log)."""
    folder = Path(tempfile.mkdtemp(prefix="lcs-s11-stub-"))
    test.addCleanup(shutil.rmtree, folder, True)
    log = folder / "calls.log"
    path = folder / "claude"
    path.write_text(f"#!/bin/sh\nprintf 'call\\n' >> '{log}'\n{body}\n", encoding="utf-8")
    path.chmod(0o755)
    return path, log


def result_line(text: str, is_error: bool) -> str:
    event = json.dumps({"type": "result", "subtype": "success", "is_error": is_error, "result": text})
    return "printf '%s\\n' " + "'" + event.replace("'", "'\\''") + "'"


class UsageLimitDetection(unittest.TestCase):
    def release(self, claude: Path, *extra: str) -> subprocess.CompletedProcess:
        return script(REPO, "release_evals.py", "--only", "planner-avoid-verdict", "--workers", "1", "--no-cache",
                      "--claude-bin", str(claude), *extra)

    def test_a_short_answer_about_a_rate_limiter_is_scored_not_stopped(self):
        claude, _ = stub(self, result_line("Use the RateLimiter facade; it is rate-limited per user.", False) + "\nexit 0")
        proc = self.release(claude, "--retries", "0")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertRegex(proc.stdout, r"(?m)^passed: 0 \(0 cached\) \| failed: 1 \| errors: 0 \|")

    def test_a_successful_answer_that_mentions_a_usage_limit_is_scored(self):
        claude, _ = stub(self, result_line("Mind the usage limit of the API.", False) + "\nexit 0")
        proc = self.release(claude, "--retries", "0")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertNotIn("stopped at a usage limit", proc.stdout)

    def test_out_of_extra_usage_stops_the_run(self):
        claude, log = stub(self, result_line("You\u2019re out of extra usage \u00b7 resets 5pm", True) + "\nexit 1")
        proc = self.release(claude, "--retries", "1")
        self.assertEqual(proc.returncode, 3, proc.stdout + proc.stderr)
        self.assertEqual(len(log.read_text(encoding="utf-8").splitlines()), 1)

    def test_the_assistant_text_of_a_failed_call_is_never_read_for_a_limit(self):
        assistant = json.dumps({"type": "assistant", "message": {"content": [
            {"type": "text", "text": "The limit resets every minute, so retry later."}]}})
        body = "printf '%s\\n' '" + assistant + "'\nprintf '%s\\n' '{\"type\":\"result\",\"is_error\":true}'\nexit 1"
        claude, _ = stub(self, body)
        proc = self.release(claude, "--retries", "0")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertNotIn("usage limit", proc.stdout)

    def test_an_overloaded_api_is_a_retried_harness_error_not_a_limit(self):
        claude, log = stub(self, "echo 'API Error: 529 overloaded_error' >&2\nexit 1")
        proc = self.release(claude, "--retries", "1")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertEqual(len(log.read_text(encoding="utf-8").splitlines()), 2, "retried once")
        self.assertIn("harness: overloaded", proc.stdout)
        self.assertNotIn("usage limit", proc.stdout)


class ReleaseRefsAndSelection(unittest.TestCase):
    def test_a_since_that_names_no_commit_is_a_usage_error(self):
        proc = script(REPO, "release_evals.py", "--dry-run", "--no-cache", "--since", "no-such-ref-s11")
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("--since no-such-ref-s11 names no commit", proc.stderr)

    def test_a_renamed_file_counts_at_both_paths(self):
        root = Path(tempfile.mkdtemp(prefix="lcs-s11-rename-"))
        self.addCleanup(shutil.rmtree, root, True)
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
        subprocess.run([*git, "init", "-q"], cwd=root, check=True)
        (root / "old.md").write_text("same content on both sides of the move\n" * 20, encoding="utf-8")
        subprocess.run([*git, "add", "-A"], cwd=root, check=True)
        subprocess.run([*git, "commit", "-qm", "base"], cwd=root, check=True)
        subprocess.run([*git, "mv", "old.md", "new.md"], cwd=root, check=True)
        original = release_evals.REPO
        release_evals.REPO = root
        try:
            self.assertEqual(release_evals.changed_files("HEAD"), {"old.md", "new.md"})
        finally:
            release_evals.REPO = original

    def test_a_change_to_the_routing_fixture_runs_every_trigger_query(self):
        root = tree_copy(self)
        with (root / "evals/fixtures/routing/composer.json").open("a", encoding="utf-8") as fh:
            fh.write("\n")
        proc = script(root, "release_evals.py", "--dry-run", "--no-cache", "--since", "HEAD")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        triggers = {m for m in __import__("re").findall(r"(?m)^\s+trigger\s+(\S+)", proc.stdout)}
        expected = {f"{p.stem}#{i}" for p in (root / "evals/trigger-sets").glob("*.json")
                    for i in range(len(json.loads(p.read_text(encoding="utf-8"))))}
        self.assertEqual(triggers, expected)


class ScenarioCheckOptions(unittest.TestCase):
    def test_an_unknown_scenario_id_is_a_usage_error(self):
        proc = script(REPO, "scenario_check.py", "--dry-run", "--only", "scenario-coupon-race,no-such-scenario")
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("unknown scenario id(s): no-such-scenario", proc.stderr)

    def test_a_frontmatter_key_outside_the_listing_selects_no_scenario(self):
        root = tree_copy(self)
        path = root / "resources/boost/skills/laravel-pitfalls/SKILL.md"
        path.write_text(path.read_text(encoding="utf-8").replace("\n---\n", "\nargument-hint: anything\n---\n", 1),
                        encoding="utf-8")
        proc = script(root, "scenario_check.py", "--dry-run", "--changed", "HEAD")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("listings changed since HEAD: none", proc.stdout)


class BenchmarkCopyHygiene(unittest.TestCase):
    def setUp(self):
        self.bench = benchmark_module()

    def test_a_relative_builder_program_is_taken_from_the_callers_folder(self):
        self.assertEqual(self.bench.builder_command("./bin/build --quiet", "/work/pkg"), "/work/pkg/bin/build --quiet")
        self.assertEqual(self.bench.builder_command("../tools/b", "/work/pkg"), "/work/tools/b")
        self.assertEqual(self.bench.builder_command("my-builder --x", "/work/pkg"), "my-builder --x")
        self.assertTrue(self.bench.builder_command("stub-ok", "/work/pkg").endswith("evals/fixtures/benchmark/bin/stub-ok"))

    def test_a_reset_removes_ignored_files_but_keeps_vendor_and_ddev_and_restores_env(self):
        bench = self.bench
        root = Path(tempfile.mkdtemp(prefix="lcs-s11-reset-"))
        self.addCleanup(shutil.rmtree, root, True)
        app, copy = root / "app", root / "copy"
        for folder in (app, copy):
            (folder / "vendor/composer").mkdir(parents=True)
            (folder / ".ddev").mkdir()
            (folder / ".env").write_text("APP_ENV=local\n", encoding="utf-8")
            (folder / ".gitignore").write_text(".env\n/vendor/\nbuild.cache\n", encoding="utf-8")
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
        subprocess.run([*git, "init", "-q"], cwd=copy, check=True)
        subprocess.run([*git, "add", "-A"], cwd=copy, check=True)
        subprocess.run([*git, "commit", "-qm", "base"], cwd=copy, check=True)
        base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=copy, capture_output=True, text=True).stdout.strip()
        (copy / "build.cache").write_text("left by a builder\n", encoding="utf-8")
        (copy / ".env").write_text("APP_ENV=changed-by-a-builder\n", encoding="utf-8")
        (copy / "vendor/kept.php").write_text("<?php\n", encoding="utf-8")
        (copy / ".ddev/kept.yaml").write_text("x: 1\n", encoding="utf-8")
        (copy / "resources/views/vendor/mail").mkdir(parents=True)
        (copy / "resources/views/vendor/mail/x.blade.php").write_text("published\n", encoding="utf-8")
        bench.APP, bench.COPY = app, copy

        bench.reset(base)

        self.assertFalse((copy / "build.cache").exists(), "an ignored file a builder left is removed")
        self.assertEqual((copy / ".env").read_text(encoding="utf-8"), "APP_ENV=local\n", ".env comes back from the app")
        self.assertTrue((copy / "vendor/kept.php").exists())
        self.assertTrue((copy / ".ddev/kept.yaml").exists())
        self.assertFalse((copy / "resources/views/vendor").exists(), "only the top-level vendor/ is kept")

    def test_the_copy_is_rebuilt_before_a_task_when_its_packages_changed(self):
        bench = self.bench
        root = Path(tempfile.mkdtemp(prefix="lcs-s11-pkgs-"))
        self.addCleanup(shutil.rmtree, root, True)
        bench.APP, bench.COPY = root / "app", root / "copy"
        for folder in (bench.APP, bench.COPY):
            (folder / "vendor/composer").mkdir(parents=True)
            (folder / bench.INSTALLED).write_text('{"packages": []}', encoding="utf-8")
        calls = []
        bench.prepare = lambda fresh=False: calls.append(fresh) or "new-base"
        self.assertEqual(bench.ensure_base("old-base"), "old-base")
        (bench.COPY / bench.INSTALLED).write_text('{"packages": ["acme/extra"]}', encoding="utf-8")
        self.assertEqual(bench.ensure_base("old-base"), "new-base")
        self.assertEqual(calls, [True])

    def test_a_runner_failure_is_an_error_that_stops_the_run_not_a_builder_failure(self):
        bench = self.bench
        tasks = [{"id": "first-task"}, {"id": "second-task"}, {"id": "third-task"}]
        calls = []

        def ensure(base):
            calls.append(base)
            if len(calls) == 2:
                raise RuntimeError("db:wipe in the copy failed (exit 1): no such container")
            return base
        bench.ensure_base = ensure
        bench.run_task = lambda task, base, command, timeout, run_dir: ("PASS", 1, "")
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            passed, failed, code, _ = bench.run_tasks(tasks, "base", "stub", 1.0, Path(tempfile.gettempdir()))
        self.assertEqual((passed, failed, code), (1, 0, 4))
        self.assertEqual(code, bench.EXIT_RUNNER)
        lines = out.getvalue().splitlines()
        self.assertEqual(len(lines), 2, "no task line after the runner error")
        self.assertRegex(lines[1], r"^second-task: ERROR \| rounds: 1 \| time: [\d.]+s \| runner error: db:wipe")

    def test_stop_is_an_option(self):
        proc = subprocess.run([str(REPO / "evals/benchmark/run"), "--help"], capture_output=True, text=True)
        self.assertRegex(proc.stdout, r"(?m)^\s+--stop\s+stop the DDEV project when the run ends")


@unittest.skipUnless(shutil.which("ddev"), "needs ddev: the benchmark runs in a DDEV copy of the fixture app")
class BenchmarkStop(unittest.TestCase):
    def test_stop_leaves_the_project_stopped(self):
        sys.path.insert(0, str(REPO / "tests/gate"))
        import ddev_lock
        lock = ddev_lock.acquire()
        self.addCleanup(ddev_lock.release, lock)
        if not (REPO / "fixtures/app/.ddev/config.yaml").is_file():
            self.skipTest("no fixture app: bash scripts/make-fixture-app.sh")
        first = sorted(p.name for p in (REPO / "evals/benchmark/tasks").iterdir() if p.is_dir())[0]
        proc = subprocess.run([str(REPO / "evals/benchmark/run"), "--builder", "stub-ok", "--task", first, "--stop"],
                              cwd=REPO, capture_output=True, text=True, timeout=1800)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        project = ddev_lock.project("lcs-benchmark")
        described = subprocess.run(["ddev", "describe", "-j", project], cwd=REPO, capture_output=True, text=True)
        statuses = []
        for line in (described.stdout + described.stderr).splitlines():
            try:
                data = json.loads(line)
            except ValueError:
                continue
            if isinstance(data, dict) and isinstance(data.get("raw"), dict) and data["raw"].get("status"):
                statuses.append(data["raw"]["status"])
        self.assertEqual(statuses, ["stopped"], described.stdout + described.stderr)


if __name__ == "__main__":
    unittest.main()
