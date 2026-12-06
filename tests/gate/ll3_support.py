"""Shared helpers for the learning queue, report and issue-form gate tests.

Contract: tests/gate/CONTRACT.md, section LL3. Standard library only, no network: the `gh` the
code under test calls is a stub on PATH (GhStub) that only logs its arguments.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "scripts"
LEARNINGS = SCRIPTS / "learnings.py"
FORMS_CHECK = SCRIPTS / "forms_check.py"
CHECK_SH = SCRIPTS / "check.sh"
GITHUB = REPO / ".github"
FORMS = GITHUB / "ISSUE_TEMPLATE"
SKILLS = REPO / "resources/boost/skills"
AGENTS = REPO / "agents"

PACK_REPO = "michtio/laravel-claude-skills"
QUEUE_REL = Path(".ai/pack-learnings.jsonl")
PROFILE_REL = Path(".ai/skills-profile.json")
REPORT_HEADINGS = ["Pack version", "Laravel version", "Boost version", "Skill or agent", "What happened",
                   "What was expected", "Evidence", "Scrub note"]
ASK = "learnings collected. Report them to the pack?"


def run(args: list, cwd=None, env=None, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run([str(a) for a in args], cwd=cwd, env=env, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=timeout)


def output(proc: subprocess.CompletedProcess) -> str:
    return proc.stdout + proc.stderr


class Project:
    """A temporary project directory; `report` writes the profile that turns reporting on."""

    def __init__(self, setting: str | None = "report"):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        if setting is not None:
            self.write_profile({"version": 1, "laravel": {"pack_learnings": setting}})

    def __enter__(self) -> "Project":
        return self

    def __exit__(self, *exc) -> None:
        self._tmp.cleanup()

    def cleanup(self) -> None:
        self._tmp.cleanup()

    def write_profile(self, data) -> None:
        path = self.dir / PROFILE_REL
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data if isinstance(data, str) else json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def profile(self) -> dict:
        return json.loads((self.dir / PROFILE_REL).read_text(encoding="utf-8"))

    def queue_text(self) -> str:
        path = self.dir / QUEUE_REL
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def entries(self) -> list:
        return [json.loads(line) for line in self.queue_text().splitlines() if line.strip()]

    def learnings(self, *args, env=None) -> subprocess.CompletedProcess:
        return run([sys.executable, LEARNINGS, "--project", self.dir, *args], cwd=REPO, env=env)

    def add(self, text: str, agent: str | None = None) -> subprocess.CompletedProcess:
        extra = ["--agent", agent] if agent else []
        proc = self.learnings("add", text, *extra)
        if proc.returncode != 0:
            raise AssertionError(f"learnings.py add exited {proc.returncode}: {output(proc)}")
        return proc


class GhStub:
    """A `gh` on PATH that records every call as one JSON line and never touches the network.

    Behaviour: `gh auth status` exits 0 (1 when `unauthenticated`); `gh issue create` prints an issue url
    (and exits 1 on the call numbers in `fail_creates`); `gh issue comment N` prints a comment url; any other
    call exits 0 with `[]`.
    """

    SCRIPT = """#!{python}
import json, os, sys

argv = sys.argv[1:]
log = os.environ["GH_STUB_LOG"]
calls = []
if os.path.exists(log):
    calls = [json.loads(l) for l in open(log) if l.strip()]


def flag(*names):
    for i, a in enumerate(argv):
        if a in names and i + 1 < len(argv):
            return argv[i + 1]
        for n in names:
            if n.startswith("--") and a.startswith(n + "="):
                return a[len(n) + 1:]
    return None


body = flag("--body", "-b")
body_file = flag("--body-file", "-F")
if body is None and body_file is not None:
    body = sys.stdin.read() if body_file == "-" else open(body_file, encoding="utf-8").read()
number = None
if argv[:2] == ["issue", "comment"]:
    rest = [a for a in argv[2:] if not a.startswith("-")]
    skip = {{flag("--repo", "-R"), body, body_file, flag("--body", "-b")}}
    rest = [a for a in rest if a not in skip]
    number = rest[0] if rest else None
creates = sum(1 for c in calls if c["argv"][:2] == ["issue", "create"]) + (1 if argv[:2] == ["issue", "create"] else 0)
failing = [int(n) for n in os.environ.get("GH_STUB_FAIL_CREATES", "").split(",") if n]
code = 0
if argv[:2] == ["auth", "status"] and os.environ.get("GH_STUB_UNAUTH") == "1":
    code = 1
if argv[:2] == ["issue", "create"] and creates in failing:
    code = 1
with open(log, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({{"argv": argv, "body": body, "title": flag("--title", "-t"),
                         "repo": flag("--repo", "-R"), "number": number, "code": code}}) + "\\n")
if code:
    sys.stderr.write("gh stub: refused\\n")
    sys.exit(code)
if argv[:2] == ["issue", "create"]:
    print("https://github.com/{repo}/issues/%d" % (100 + creates))
elif argv[:2] == ["issue", "comment"]:
    print("https://github.com/{repo}/issues/%s#issuecomment-1" % number)
elif argv[:2] not in (["auth", "status"],):
    print("[]")
"""

    def __init__(self, unauthenticated: bool = False, fail_creates: tuple = ()):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.log = self.dir / "calls.jsonl"
        gh = self.dir / "gh"
        gh.write_text(self.SCRIPT.format(python=sys.executable, repo=PACK_REPO), encoding="utf-8")
        gh.chmod(0o755)
        self.unauthenticated = unauthenticated
        self.fail_creates = fail_creates

    def cleanup(self) -> None:
        self._tmp.cleanup()

    def env(self) -> dict:
        env = dict(os.environ)
        env["PATH"] = str(self.dir) + os.pathsep + env.get("PATH", "")
        env["GH_STUB_LOG"] = str(self.log)
        env["GH_PROMPT_DISABLED"] = "1"
        env.pop("GH_TOKEN", None)
        env.pop("GITHUB_TOKEN", None)
        if self.unauthenticated:
            env["GH_STUB_UNAUTH"] = "1"
        if self.fail_creates:
            env["GH_STUB_FAIL_CREATES"] = ",".join(str(n) for n in self.fail_creates)
        return env

    def calls(self) -> list:
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines() if line.strip()]

    def posts(self, kind: str) -> list:
        """The recorded `gh issue <kind>` calls (kind: create or comment)."""
        return [c for c in self.calls() if c["argv"][:2] == ["issue", kind]]


FORM_TEMPLATE = """name: Learning Report
description: Report something a skill or agent got wrong in a real session
title: "[Learning] "
labels: ["learning"]
body:
  - type: dropdown
    id: skill-or-agent
    attributes:
      label: Skill or agent
      description: The skill or agent involved.
      options:
{options}
    validations:
      required: true
"""


def write_form(path: Path, names: list) -> None:
    """A minimal issue form whose skill and agent dropdown lists exactly `names`."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(FORM_TEMPLATE.format(options="\n".join(f"        - {n}" for n in names)), encoding="utf-8")


def pack_names() -> list:
    skills = sorted(p.name for p in SKILLS.iterdir() if p.is_dir())
    agents = sorted(p.stem for p in AGENTS.glob("*.md"))
    return skills + agents + ["other"]


def copy_pack_names(root: Path) -> None:
    """Under root: an empty dir per skill and an empty file per agent of the real pack, and a form listing them."""
    for skill in sorted(p.name for p in SKILLS.iterdir() if p.is_dir()):
        (root / "resources/boost/skills" / skill).mkdir(parents=True)
    (root / "agents").mkdir(parents=True, exist_ok=True)
    for agent in sorted(AGENTS.glob("*.md")):
        (root / "agents" / agent.name).write_text("", encoding="utf-8")
    write_form(root / ".github/ISSUE_TEMPLATE/learning.yml", pack_names())
