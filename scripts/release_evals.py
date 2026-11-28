#!/usr/bin/env python3
"""Release-time AI evals, scoped to what changed (R20). Run locally, at release time only.

    python3 scripts/release_evals.py --dry-run          # what would run, zero model calls
    python3 scripts/release_evals.py                    # run it (since the last v* tag)
    python3 scripts/release_evals.py --since v0.4.0 --no-cache
    python3 scripts/release_evals.py --all --dry-run    # every case, no diff scoping
    python3 scripts/release_evals.py --only review-weakened-tests,debugger-hypotheses --runs 3

The deterministic gates (scripts/check.sh) run on every push. This is the other tier:
it runs `claude -p` on the maintainer's seat, so it spends as few calls as it can.

Selection. Changed files are `git diff --name-only <since>` plus untracked files. Only
cases that depend on a changed file run, plus the smoke set (evals/smoke.json):
  behaviour case  -> each `facts` file (a file under resources/boost/skills/<skill>/ counts
                     as that whole skill directory), its `cwd` and `overlay` directories,
                     and each agent in `expect_agent`/`expect_agents`: agents/<agent>.md and
                     every skill that agent preloads in its `skills:` frontmatter. A case whose
                     own JSON changed (ignoring `facts`) runs too.
  trigger query   -> `<skill>#<index>` runs when that skill's listing (description,
                     when_to_use) changed, or the query is new. A body or reference change
                     runs no trigger query.
Routing scenarios are separate: scripts/scenario_check.py --changed.

Cache: a passing result is stored in evals/.cache/ (git-ignored) under a hash of the
case and every file it depends on; an unchanged case is not rerun. --no-cache ignores it.

Runs: one run per case; a failure is retried (--retries, default 1). --runs N (1 to 3)
repeats only selected cases that set `runs` above 1, up to their own `runs`; a repeated
case passes only when every run passes, with no retries. A case expecting laravel-builder
always runs once.

Scoring: every `must_match` group needs one alternative, no `must_not_match` pattern may
match (re.I | re.S), as the Craft runner; plus the agents a run starts (every Agent or Task
tool use in the stream, nested ones included, the `laravel-claude-skills:` prefix dropped):
an expected agent that never started, more than `max_agents` started, or any
`forbid_agents` agent started fails the case.

`copy_cwd` runs the case in a throwaway copy of `cwd` (plus `overlay`), committed once.
With `setup`, the copy keeps the symlinks inside the fixture (a link that leaves it, such as
`.claude/skills`, is replaced by a copy of its target, so the run never writes into the
checkout), `sh <setup>` runs in it, and the runner makes no git repository or commit
of its own: the script builds the history. The fixture itself is never touched.

Usage limit: a limit message from a failed call (the answer of a result event with is_error,
or the output of a nonzero exit) is an error,
not a failure. The run stops at the first one, retries nothing and starts no further case.
Summary: `passed: <n> (<c> cached) | failed: <n> | errors: <n>[ (<k> usage limit)] | not run:
<n> | model calls: <n>`, then `stopped at a usage limit: ...`.
An overloaded API is a harness error and is retried. A successful answer is always scored,
whatever words it uses. Without a v* tag (the first release) every case runs.
Exit codes: 0 all passed, 1 a scored failure or another error, 2 usage (an unknown --only
id, a --since that names no commit), 3 stopped at a usage limit.

Ported from craftcms-claude-skills (evals/release_evals.py, 1.31.0). Proved by
tests/gate/test_release_evals.py. Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
from lexical_route import frontmatter_value  # noqa: E402  (one listing parser for both tools)

SKILLS = "resources/boost/skills"
CACHE = REPO / "evals" / ".cache" / "release-evals.json"
SMOKE = REPO / "evals" / "smoke.json"
# Trigger queries run in a minimal project whose .claude/skills links the pack's skills,
# as boost:install leaves them in a consumer project.
TRIGGER_CWD = "evals/fixtures/routing"
BUILDERS = {"laravel-builder"}
MAX_RUNS = 3
EXIT_LIMIT = 3
# A usage-limit message from Claude Code ("You've hit your 5-hour limit", "Claude usage limit reached",
# "You're out of extra usage"). Read only from a failed call (a result event with is_error, or a nonzero
# exit), so an answer that talks about a RateLimiter is scored, never taken for a limit.
LIMIT_RE = re.compile(
    r"(hit your (?:\d+-hour |weekly |session |opus |sonnet )?limit|usage limit|out of (?:\w+ )?usage|"
    r"limit (?:reached|resets)|quota exceeded)", re.I)
# An overloaded API is a transient condition, not a usage limit: a harness error, retried like any other.
OVERLOADED_RE = re.compile(r"\boverloaded(?:_error)?\b", re.I)


# ----------------------------------------------------------------------------
# selection
# ----------------------------------------------------------------------------

class GitError(RuntimeError):
    """A git command that must succeed failed."""


def git(*args: str) -> str:
    """The stdout of a git command whose failure means "nothing there" (`git show` of a missing file)."""
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True).stdout


def git_checked(*args: str) -> str:
    """The stdout of a git command that must succeed; GitError with git's message otherwise."""
    proc = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise GitError(f"git {' '.join(args)} failed (exit {proc.returncode}): {proc.stderr.strip()[-300:]}")
    return proc.stdout


def valid_ref(ref: str) -> bool:
    """Whether `ref` names a commit (`git rev-parse --verify <ref>^{commit}`)."""
    return subprocess.run(["git", "-C", str(REPO), "rev-parse", "--verify", "-q", f"{ref}^{{commit}}"],
                          capture_output=True, text=True).returncode == 0


def last_tag() -> str:
    return git("describe", "--tags", "--abbrev=0", "--match", "v*").strip()


def changed_files(since: str) -> set:
    """Committed and uncommitted changes against `since`, plus untracked files."""
    # --no-renames: a moved file counts at its old path and its new one, so cases on either side run.
    files = {p for p in git_checked("diff", "--name-only", "--no-renames", "-z", since).split("\0") if p}
    files |= {p for p in git_checked("ls-files", "--others", "--exclude-standard", "-z").split("\0") if p}
    return files


def skill_of(path: str):
    """The skill a path belongs to, or None: resources/boost/skills/<skill>/<file>."""
    parts = path.split("/")
    return parts[3] if len(parts) > 4 and parts[:3] == SKILLS.split("/") else None


def agent_name(name: str) -> str:
    """An agent type without its plugin prefix (`laravel-claude-skills:laravel-builder` -> `laravel-builder`)."""
    return str(name).split(":")[-1]


def expected_agents(case: dict) -> list:
    names = ([case["expect_agent"]] if case.get("expect_agent") else []) + list(case.get("expect_agents", []))
    return [agent_name(n) for n in names]


def preloads(agent: str) -> list:
    """The skills an agent preloads (`skills:` in its frontmatter: one line, a [list] or a block list)."""
    path = REPO / "agents" / f"{agent}.md"
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return []
    head = text[3:].split("\n---", 1)[0]
    m = re.search(r"^skills:[ \t]*(.*)$", head, re.M)
    if not m:
        return []
    inline = m.group(1).strip()
    if inline:
        return [s for s in re.split(r"[,\s\[\]'\"]+", inline) if s]
    block = head[m.end():].splitlines()
    out = []
    for line in block[1:] if block and not block[0].strip() else block:
        item = re.match(r"^\s*-\s*['\"]?([^'\"\s]+)", line)
        if not item:
            break
        out.append(item.group(1))
    return out


def behaviour_deps(case: dict) -> set:
    deps = set()
    for fact in case.get("facts", []):
        skill = skill_of(fact.get("file", ""))
        deps.add(f"{SKILLS}/{skill}/" if skill else fact.get("file", ""))
    for key in ("cwd", "overlay"):
        if case.get(key):
            deps.add(case[key].rstrip("/") + "/")
    for agent in expected_agents(case):
        deps.add(f"agents/{agent}.md")
        deps |= {f"{SKILLS}/{skill}/" for skill in preloads(agent)}
    deps.discard("")
    return deps


def touched(deps: set, changed: set) -> bool:
    return any(c == d or (d.endswith("/") and c.startswith(d)) for d in deps for c in changed)


def load_cases() -> list:
    """Every behaviour case and trigger query as one job description each."""
    cases = []
    for f in sorted((REPO / "evals" / "behavior-sets").glob("*.json")):
        for c in json.loads(f.read_text(encoding="utf-8")):
            cases.append({"kind": "behaviour", "id": c["id"], "set": f.name, "case": c, "deps": behaviour_deps(c)})
    for f in sorted((REPO / "evals" / "trigger-sets").glob("*.json")):
        skill = f.stem
        if not (REPO / SKILLS / skill / "SKILL.md").is_file():
            continue
        for i, q in enumerate(json.loads(f.read_text(encoding="utf-8"))):
            cases.append({"kind": "trigger", "id": f"{skill}#{i}", "set": f.name, "skill": skill, "case": q,
                          "deps": {f"{SKILLS}/{skill}/SKILL.md", f"evals/trigger-sets/{f.name}", TRIGGER_CWD + "/"}})
    return cases


_OLD: dict = {}


def old_cases(since, kind_dir: str, set_name: str):
    """A set file's cases at `since`, or None when it did not exist there."""
    key = (since, kind_dir, set_name)
    if key not in _OLD:
        raw = git("show", f"{since}:evals/{kind_dir}/{set_name}") if since else ""
        try:
            _OLD[key] = json.loads(raw) if raw else None
        except ValueError:
            _OLD[key] = None
    return _OLD[key]


ASSUME = "assume"  # --assume-changed: only the named files count; no case counts as edited


def case_changed(c: dict, since) -> bool:
    """New or edited since `since`. `facts` never reach the model, so they do not count."""
    if since == ASSUME:
        return False
    if not since:
        return True
    if c["kind"] == "behaviour":
        old = old_cases(since, "behavior-sets", c["set"])
        before = next((o for o in old or [] if o.get("id") == c["id"]), None)

        def strip(d):
            return {k: v for k, v in (d or {}).items() if k != "facts"}
        return before is None or strip(before) != strip(c["case"])
    old = old_cases(since, "trigger-sets", c["set"])
    return c["case"] not in (old or [])


def listing(text: str) -> tuple:
    head = text.split("\n---", 1)[0]
    return frontmatter_value(head, "description"), frontmatter_value(head, "when_to_use")


def listing_changed(skill: str, since) -> bool:
    """Routing sees the listing (description, when_to_use), never the body."""
    if not since or since == ASSUME:
        return True
    path = REPO / SKILLS / skill / "SKILL.md"
    now = listing(path.read_text(encoding="utf-8")) if path.is_file() else None
    before = git("show", f"{since}:{SKILLS}/{skill}/SKILL.md")
    return now != (listing(before) if before else None)


def select(cases: list, changed: set, smoke: set, everything: bool, since=None) -> list:
    out = []
    for c in cases:
        if everything or c["id"] in smoke:
            out.append(c)
        elif c["kind"] == "behaviour" and (touched(c["deps"], changed) or case_changed(c, since)):
            out.append(c)
        elif c["kind"] == "trigger" and (
                touched({TRIGGER_CWD + "/"}, changed)
                or (touched({f"{SKILLS}/{c['skill']}/SKILL.md"}, changed)
                 and (since is None or listing_changed(c["skill"], since)))
                or case_changed(c, since)):
            out.append(c)
    return out


# ----------------------------------------------------------------------------
# cache
# ----------------------------------------------------------------------------

def file_digest(path: Path, h) -> None:
    if path.is_dir():
        for p in sorted(path.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                h.update(str(p.relative_to(REPO)).encode())
                h.update(p.read_bytes())
    elif path.is_file():
        h.update(path.read_bytes())


def runs_for(c: dict, runs: int) -> int:
    """Runs for a selected case: --runs reaches only cases that opt in with `runs`; a builder case runs once."""
    if c["kind"] != "behaviour" or set(expected_agents(c["case"])) & BUILDERS:
        return 1
    return max(1, min(runs, int(c["case"].get("runs", 1)), MAX_RUNS))


def case_key(c: dict, model: str, runs: int = 1) -> str:
    h = hashlib.sha256()
    h.update(f"runs={runs}".encode())
    h.update(json.dumps(c["case"], sort_keys=True).encode())
    h.update(model.encode())
    for d in sorted(c["deps"]):
        file_digest(REPO / d, h)
    return h.hexdigest()


def load_cache() -> dict:
    try:
        return json.loads(CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# ----------------------------------------------------------------------------
# scoring
# ----------------------------------------------------------------------------

def score(case: dict, text: str) -> list:
    """The failed assertions of an answer (empty: pass), with the Craft behaviour check's semantics."""
    failures = []
    for group in case.get("must_match", []):
        if not any(re.search(p, text, re.I | re.S) for p in group):
            failures.append(f"missing one of {group}")
    for pattern in case.get("must_not_match", []):
        if re.search(pattern, text, re.I | re.S):
            failures.append(f"matched forbidden {pattern}")
    code = "\n".join(re.findall(r"```[^\n]*\n(.*?)```", text, re.S))
    for pattern in case.get("must_not_match_code", []):
        if re.search(pattern, code, re.I | re.S):
            failures.append(f"matched forbidden {pattern} in code")
    for first, second in case.get("must_appear_before", []):
        b = re.search(second, code, re.I | re.S)
        if not b:
            continue
        a = re.search(first, code, re.I | re.S)
        if not a or a.start() > b.start():
            failures.append(f"{first} not before {second} in code")
    return failures


def agent_failures(case: dict, agents: list) -> list:
    """expect_agent(s), max_agents and forbid_agents against the agents a run started."""
    failures = []
    if "max_agents" in case and len(agents) > case["max_agents"]:
        failures.append(f"started {len(agents)} agents, at most {case['max_agents']} allowed: {agents}")
    for want in expected_agents(case):
        if want not in agents:
            failures.append(f"agent {want} never started (started: {', '.join(agents) or 'none'})")
    for forbidden in sorted({agent_name(a) for a in case.get("forbid_agents", [])} & set(agents)):
        failures.append(f"forbidden agent {forbidden} started")
    return failures


# ----------------------------------------------------------------------------
# running
# ----------------------------------------------------------------------------

def result_tokens(ev: dict) -> int:
    """Input (cache included) plus output tokens from a stream-json result event."""
    keys = ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")
    per_model = ev.get("modelUsage") or {}
    if per_model:
        return sum(int(u.get(k, 0) or 0) for u in per_model.values() for k in keys)
    u = ev.get("usage") or {}
    return sum(int(u.get(k, 0) or 0) for k in
               ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))


def copy_keeping_links(src: Path, dst: Path) -> None:
    """Copy a fixture with its inner symlinks kept; a link that leaves the fixture is replaced by a copy of its target.

    The fixtures link `.claude/skills` to the live checkout. A run may write through that link, so its
    target is copied in: the run sees the skills as they are, and its writes stay in the copy.
    """
    shutil.copytree(src, dst, symlinks=True)
    src_real = os.path.realpath(src)
    links = []
    for dirpath, dirnames, filenames in os.walk(dst):
        links += [Path(dirpath) / name for name in dirnames + filenames if (Path(dirpath) / name).is_symlink()]
    for link in links:
        original = Path(src_real) / link.relative_to(dst)
        resolved = os.path.realpath(original)
        if resolved == src_real or resolved.startswith(src_real + os.sep):
            continue
        link.unlink()
        if os.path.isdir(resolved):
            shutil.copytree(resolved, link, symlinks=False)
        elif os.path.exists(resolved):
            shutil.copy2(resolved, link)


def prepare_cwd(case: dict):
    """The directory a behaviour case runs in, and the temp folder to delete after it (or None)."""
    cwd = REPO / case["cwd"] if case.get("cwd") else Path(tempfile.gettempdir())
    if not case.get("copy_cwd"):
        return str(cwd), None
    tmp = tempfile.mkdtemp(prefix="lcs-release-eval-")
    project = Path(tmp) / "project"
    try:
        if case.get("setup"):
            copy_keeping_links(cwd, project)
        else:
            shutil.copytree(cwd, project)  # symlinks followed (S8 contract)
        if case.get("overlay"):
            shutil.copytree(REPO / case["overlay"], project, dirs_exist_ok=True)
        if case.get("setup"):
            # The script makes every commit and leaves the change under review uncommitted (S9 contract).
            r = subprocess.run(["sh", case["setup"]], cwd=project, capture_output=True, text=True)
            if r.returncode != 0:
                raise RuntimeError(f"setup {case['setup']} exited {r.returncode}: {(r.stdout + r.stderr).strip()[-300:]}")
        else:
            for args in (["init", "-q"], ["add", "-A"],
                         ["-c", "user.name=eval", "-c", "user.email=eval@example.com", "-c", "commit.gpgsign=false",
                          "commit", "-qm", "fixture"]):
                subprocess.run(["git", *args], cwd=project, check=True, capture_output=True)
    except (OSError, subprocess.CalledProcessError, RuntimeError):
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return str(project), tmp


class Runner:
    def __init__(self, claude_bin: str, model, timeout: int, plugin_dir: bool):
        self.claude_bin, self.model, self.timeout, self.plugin_dir = claude_bin, model, timeout, plugin_dir
        self.calls = 0
        self.stopped = threading.Event()
        self.lock = threading.Lock()
        self.tokens: dict = {}

    def claude(self, prompt: str, cwd: str, tools: str, max_turns: int, timeout=None) -> tuple:
        """One `claude -p` call: (answer text, skills invoked, error class or '', agent types started)."""
        with self.lock:
            self.calls += 1
        cmd = [self.claude_bin, "-p", prompt, "--output-format", "stream-json", "--verbose",
               "--max-turns", str(max_turns), "--allowed-tools", tools]
        if tools == "Skill":
            # Routing only: with no other tool the first move is a skill or an answer.
            cmd += ["--tools", "Skill"]
        if self.model:
            cmd += ["--model", self.model]
        if self.plugin_dir:
            cmd += ["--plugin-dir", str(REPO)]
        env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
        try:
            proc = subprocess.run(cmd, capture_output=True, timeout=timeout or self.timeout, env=env,
                                  stdin=subprocess.DEVNULL, cwd=cwd)
        except subprocess.TimeoutExpired:
            return "", set(), "harness: timeout", []
        except OSError as e:
            return "", set(), f"harness: {e.strerror or e}", []
        text, result, skills, agents, failed, error_result = [], "", set(), [], False, ""
        for line in proc.stdout.decode("utf-8", errors="replace").splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if not isinstance(ev, dict):
                continue
            if ev.get("type") == "result":
                result = ev.get("result") or ""
                if ev.get("is_error"):
                    failed, error_result = True, str(ev.get("result") or "")
                self.tokens[threading.get_ident()] = result_tokens(ev)
            elif ev.get("type") == "assistant":
                for item in (ev.get("message") or {}).get("content", []) or []:
                    if not isinstance(item, dict):
                        continue
                    if item.get("type") == "text":
                        text.append(item.get("text", ""))
                    elif item.get("type") == "tool_use" and item.get("name") == "Skill":
                        skills.add(str((item.get("input") or {}).get("skill", "")).split(":")[-1])
                    elif item.get("type") == "tool_use" and item.get("name") in ("Agent", "Task"):
                        # nested agents stream too (with a parent_tool_use_id), so this counts the team
                        agents.append(agent_name((item.get("input") or {}).get("subagent_type", "?")))
        answer = result or "\n".join(text)
        stderr = proc.stderr.decode("utf-8", errors="replace")
        # A limit message arrives as the result text of an is_error event or on stderr of a failed call.
        # The assistant's own text is never searched (it may discuss limits), and a successful answer is
        # always scored, whatever words it uses.
        if failed or proc.returncode != 0:
            said = stderr + "\n" + (error_result if len(error_result) < 400 else "")
            if LIMIT_RE.search(said):
                return answer, skills, "usage limit", agents
            if OVERLOADED_RE.search(said):
                return answer, skills, "harness: overloaded", agents
        return answer, skills, "", agents

    def run_case(self, c: dict) -> dict:
        if c["kind"] == "behaviour":
            case = c["case"]
            try:
                cwd, tmp = prepare_cwd(case)
            except (OSError, subprocess.CalledProcessError, RuntimeError) as err:
                return {"status": "error", "error": f"harness: {err}"}
            try:
                text, skills, err, agents = self.claude(case["prompt"], cwd, case.get("tools", "Skill,Read,Grep,Glob"),
                                                        case.get("max_turns", 12), case.get("timeout"))
            finally:
                if tmp:
                    shutil.rmtree(tmp, ignore_errors=True)
            if err:
                return {"status": "error", "error": err}
            if not text.strip():
                return {"status": "error", "error": "harness: no answer text"}
            failures = score(case, text) + agent_failures(case, agents)
            return {"status": "fail" if failures else "pass", "failures": failures, "skills": sorted(skills),
                    "agents": agents, "answer": text, "tokens": self.tokens.pop(threading.get_ident(), 0)}
        q = c["case"]
        text, skills, err, _ = self.claude(q["query"], str(REPO / TRIGGER_CWD), "Skill", 2)
        if err:
            return {"status": "error", "error": err}
        ok = (c["skill"] in skills) == q["should_trigger"]
        return {"status": "pass" if ok else "fail", "skills": sorted(skills),
                "failures": [] if ok else [f"expected trigger={q['should_trigger']}, got {sorted(skills) or 'none'}"]}

    def repeat(self, c: dict, runs: int) -> dict:
        """N independent runs, no retries: pass only when every run passes."""
        results = []
        for _ in range(runs):
            if self.stopped.is_set():
                break
            r = self.run_case(c)
            results.append(r)
            if r["status"] == "error" and r["error"] == "usage limit":
                self.stopped.set()
                break
        if not results:
            return {"status": "not run"}
        passed = sum(r["status"] == "pass" for r in results)
        errors = [r for r in results if r["status"] == "error"]
        failed = any(r["status"] == "fail" for r in results)
        status = "pass" if passed == runs else "fail" if failed else "error" if errors else "not run"
        out = {"status": status, "runs": runs, "passed": passed, "tokens": [r.get("tokens", 0) for r in results],
               "failures": [f"run {i + 1}: {f}" for i, r in enumerate(results) for f in r.get("failures", [])],
               "agents": results[-1].get("agents", []), "results": results}
        if errors:
            out["error"] = errors[0]["error"]
            out["failures"] += [f"run {results.index(r) + 1}: {r['error']}" for r in errors]
        return out

    def attempt(self, c: dict, retries: int, runs: int = 1) -> dict:
        if runs > 1:
            return self.repeat(c, runs)
        r = {"status": "not run"}
        for n in range(1 + retries):
            if self.stopped.is_set():
                return r if n else {"status": "not run"}
            r = self.run_case(c)
            r["attempts"] = n + 1
            if r["status"] == "error" and r["error"] == "usage limit":
                self.stopped.set()
                return r
            if r["status"] == "pass":
                return r
        return r


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", help="git ref to diff against (default: the last v* tag)")
    ap.add_argument("--all", action="store_true", help="every case, no diff scoping (expensive)")
    ap.add_argument("--dry-run", action="store_true", help="list what would run and the call count; zero model calls")
    ap.add_argument("--no-cache", action="store_true", help="ignore cached passes")
    ap.add_argument("--retries", type=int, default=1, help="retries for a failed case (default: 1)")
    ap.add_argument("--runs", type=int, default=1,
                    help=f"repeat cases that opt in with \"runs\" up to N times (max {MAX_RUNS}; default 1)")
    ap.add_argument("--workers", type=int, default=3, help="concurrent claude -p calls (default: 3)")
    ap.add_argument("--timeout", type=int, default=600, help="seconds per claude -p call (default: 600)")
    ap.add_argument("--model", default=None, help="model alias for claude -p (default: the CLI default)")
    ap.add_argument("--claude-bin", default=None, help="the claude binary (default: claude on PATH)")
    ap.add_argument("--no-plugin-dir", action="store_true",
                    help="do not load this working tree with --plugin-dir (the installed plugin is tested instead)")
    ap.add_argument("--only", help="comma-separated case ids (behaviour id or <skill>#<index>)")
    ap.add_argument("--assume-changed", help="comma-separated paths to treat as the changed files (what-ifs)")
    ap.add_argument("--out", help="write the full results as JSON here")
    args = ap.parse_args()

    if not 1 <= args.runs <= MAX_RUNS:
        ap.error(f"--runs must be between 1 and {MAX_RUNS}")
    if args.retries < 0 or args.workers < 1:
        ap.error("--retries must be 0 or more and --workers 1 or more")
    since = args.since or last_tag()
    if since and not valid_ref(since):
        print(f"release_evals.py: --since {since} names no commit (git rev-parse --verify {since}^{{commit}} failed)",
              file=sys.stderr)
        return 2
    # No v* tag yet (the first release): nothing to diff against, so every case counts as new and runs.
    try:
        if args.assume_changed:
            changed = {p for p in args.assume_changed.split(",") if p}
        else:
            changed = changed_files(since) if since else set()
    except GitError as err:
        print(f"release_evals.py: {err}", file=sys.stderr)
        return 2
    smoke = set(json.loads(SMOKE.read_text(encoding="utf-8"))) if SMOKE.exists() else set()
    cases = load_cases()
    if args.only:
        wanted = [i for i in args.only.split(",") if i]
        unknown = sorted(set(wanted) - {c["id"] for c in cases})
        if unknown:
            ap.error(f"unknown case id(s): {', '.join(unknown)}")
        chosen = [c for c in cases if c["id"] in set(wanted)]
    else:
        chosen = select(cases, changed, smoke, args.all, ASSUME if args.assume_changed else since)

    model_key = args.model or "cli-default"
    cache = {} if args.no_cache else load_cache()
    runs = {c["id"]: runs_for(c, args.runs) for c in chosen}
    keys = {c["id"]: case_key(c, model_key, runs[c["id"]]) for c in chosen}
    cached = [c for c in chosen if cache.get(keys[c["id"]], {}).get("status") == "pass"]
    to_run = [c for c in chosen if c not in cached]

    skills_changed = sorted({s for s in (skill_of(f) for f in changed) if s})
    print(f"since {since or '(no tag)'}: {len(changed)} changed file(s); skills: {', '.join(skills_changed) or 'none'}")
    nb = sum(c["kind"] == "behaviour" for c in to_run)
    print(f"selected {len(chosen)} case(s) ({len([c for c in chosen if c['id'] in smoke])} smoke), "
          f"{len(cached)} cached pass(es), {len(to_run)} to run: {nb} behaviour, {len(to_run) - nb} trigger")
    once = [c for c in to_run if runs[c["id"]] == 1]
    repeated = sum(runs[c["id"]] for c in to_run if runs[c["id"]] > 1)
    print(f"model calls: {len(once) + repeated} minimum, {len(once) * (1 + args.retries) + repeated} at most "
          f"(retries {args.retries}; repeated runs are not retried)")
    if args.dry_run:
        for c in to_run:
            print(f"  {c['kind']:9} {c['id']}" + (f"  runs: {runs[c['id']]}" if c["kind"] == "behaviour" else ""))
        return 0
    if not to_run:
        print("nothing to run")
        return 0

    claude_bin = (str(Path(args.claude_bin).resolve()) if args.claude_bin
                  else shutil.which("claude") or "claude")
    runner = Runner(claude_bin, args.model, args.timeout, not args.no_plugin_dir)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = dict(zip([c["id"] for c in to_run],
                           pool.map(lambda c: runner.attempt(c, args.retries, runs[c["id"]]), to_run)))

    for c in to_run:
        if results[c["id"]]["status"] == "pass":
            cache[keys[c["id"]]] = {"status": "pass", "id": c["id"]}
    if not args.no_cache:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        (CACHE.parent / ".gitignore").write_text("*\n", encoding="utf-8")  # local only, never committed
        CACHE.write_text(json.dumps(cache, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    counts = {"pass": 0, "fail": 0, "error": 0, "not run": 0}
    limit_errors = 0
    for c in to_run:
        r = results[c["id"]]
        counts[r["status"]] += 1
        limit_errors += r.get("error") == "usage limit"
        if r.get("runs", 1) > 1:
            tokens = ", ".join(f"{n:,}" for n in r["tokens"])
            print(f"  {r['status'].upper():8} {c['kind']:9} {c['id']}  passed {r['passed']}/{r['runs']} | tokens per run: {tokens}")
            for f in r.get("failures", []):
                print(f"           {f}")
        elif r["status"] != "pass":
            detail = r.get("error") or "; ".join(r.get("failures", [])) or "stopped before this case"
            print(f"  {r['status'].upper():8} {c['kind']:9} {c['id']}  {detail}")
        elif r.get("agents"):
            print(f"  PASS     {c['kind']:9} {c['id']}  agents started: {len(r['agents'])} ({', '.join(r['agents'])})"
                  + (f" | tokens: {r['tokens']:,}" if r.get("tokens") else ""))
    if args.out:
        Path(args.out).write_text(json.dumps({c["id"]: results[c["id"]] for c in to_run}, indent=2), encoding="utf-8")

    errs = f"errors: {counts['error']}" + (f" ({limit_errors} usage limit)" if limit_errors else "")
    print(f"passed: {counts['pass'] + len(cached)} ({len(cached)} cached) | failed: {counts['fail']} | {errs} | "
          f"not run: {counts['not run']} | model calls: {runner.calls}")
    if runner.stopped.is_set():
        print("stopped at a usage limit: rerun after the reset; cached passes are kept")
        return EXIT_LIMIT
    return 1 if counts["fail"] or counts["error"] else 0


if __name__ == "__main__":
    sys.exit(main())
