"""A gate commit that amends a locked test is Important unless a ruling says otherwise; the lock loop runs in zsh and bash 3.2.

R110 (AC215), rows 554 and 562 of internal-docs/skills-gaps.md. Contract: tests/S12w/CONTRACT.md.

Severity: both reviewers (agents/laravel-reviewer.md, agents/laravel-reviewer-deep.md) and the gated-build rules (any
Markdown file of resources/boost/skills/laravel-gated-build/) name a gate commit that amends a locked test to resolve a
conflict between two gate tests as an Important finding, unless the orchestrator or the owner ruled it in the decisions
log. Each counts when ONE line (a paragraph, a bullet or a table row) carries it.

Lock loop: each reviewer's lock check documents the loop over many gate commits as a fenced code block in the portable
`while read` form, and this gate RUNS the block under zsh and under /bin/bash (3.2 on macOS) in a throwaway git
repository. The interface the gate pins (tests/S12w/CONTRACT.md section 2):
- the block is a complete script (no placeholder), run from the repository root with the interpreter and the file as its
  only argument; it takes no other argument and reads standard input;
- standard input holds one pair per line, `<gate commit> <path>`: the commit, one space, then the rest of the line is the
  path (it may hold a space);
- every path is compared with `git diff --quiet <gate commit> -- ":(literal)<path>"` (the working tree against its gate
  commit; a change committed after the gate commit differs too);
- exit 0 when every path is unchanged; a nonzero exit, with the changed path named in the output, when any path changed;
  exit 2 when it read no pairs (an empty loop silently reports all clean, a nonzero exit is the only signal).
Any other fenced `while read` block in the gated-build rules is run the same way.
This gate needs `zsh` and `/bin/bash` on the PATH of the machine that runs it (the CI runner installs zsh).

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_amendment_severity_and_portable_lock_loop.py'
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, agent, line_in, read  # noqa: E402

GATED_BUILD = REPO / "resources/boost/skills/laravel-gated-build"
AMENDMENT = (r"gate commit", r"\bamend\w*", r"locked (gate )?tests?", r"conflict|contradict", r"\bImportant\b",
             r"decisions log", r"orchestrator|owner", r"\bruled\b|\bruling\b")
AMENDMENT_LABEL = ("a gate commit that amends a locked test to resolve a conflict between two gate tests is an "
                   "Important finding unless the orchestrator or the owner ruled it in the decisions log")
FENCE = re.compile(r"^[ \t]*```[ \t]*(?:sh|bash|zsh|shell)?[ \t]*\n(.*?)^[ \t]*```[ \t]*$", re.S | re.M)
SHELLS = (("zsh", ["zsh", "-f"]), ("/bin/bash", ["/bin/bash"]))
FIRST_FILE = "tests/AlphaTest.php"
SECOND_FILE = "tests/Beta Test.php"  # a space: the loop must keep the whole rest of the line as the path


def loop_blocks(text: str) -> list:
    """The fenced code blocks of a Markdown text that hold a `while read` loop."""
    bodies = [textwrap.dedent(body) for body in FENCE.findall(text)]
    return [body for body in bodies if re.search(r"\bwhile\s+(IFS=\S*\s+)?read\b", body)]


class AGateCommitThatAmendsALockedTestIsImportant(unittest.TestCase):
    """R110, AC215 (row 554)."""

    def test_the_reviewer_names_the_severity_of_a_gate_amendment(self):
        line_in(self, agent(self, "laravel-reviewer"), *AMENDMENT, label=AMENDMENT_LABEL)

    def test_the_deep_reviewer_names_the_severity_of_a_gate_amendment(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), *AMENDMENT, label=AMENDMENT_LABEL)

    def test_the_gated_build_rules_name_the_severity_of_a_gate_amendment(self):
        files = sorted(GATED_BUILD.rglob("*.md"))
        self.assertTrue(files, "resources/boost/skills/laravel-gated-build holds no Markdown file")
        text = "\n".join(read(path) for path in files)
        line_in(self, text, *AMENDMENT, label=AMENDMENT_LABEL)

    def test_the_gated_build_rules_name_the_portable_loop_form_for_a_union_of_gate_commits(self):
        files = sorted(GATED_BUILD.rglob("*.md"))
        text = "\n".join(read(path) for path in files)
        line_in(self, text, r"\bloop\b", r"while read", r"\bzsh\b", r"/bin/bash|bash 3\.2",
                label="the union lock loop is the `while read` form, which runs under zsh and under /bin/bash 3.2")


class TheDocumentedLockLoopRunsUnderZshAndBash(unittest.TestCase):
    """R110, AC215 (row 562): the loop is run, not read."""

    def setUp(self):
        self.work = Path(tempfile.mkdtemp(prefix="lock-loop-"))
        self.addCleanup(shutil.rmtree, self.work, ignore_errors=True)
        self.repo = self.work / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        (self.repo / "tests").mkdir()
        self.first = self.commit(FIRST_FILE, "alpha\n", "test(gate): alpha")
        self.second = self.commit(SECOND_FILE, "beta\n", "test(gate): beta")
        self.pairs = f"{self.first} {FIRST_FILE}\n{self.second} {SECOND_FILE}\n"

    def env(self) -> dict:
        # Built from scratch: only PATH comes from the caller, so no global git setting reaches the loop.
        return {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(self.work), "GIT_CONFIG_GLOBAL": "/dev/null",
                "GIT_CONFIG_SYSTEM": "/dev/null", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com", "LC_ALL": "C"}

    def git(self, *args: str) -> str:
        run = subprocess.run(["git", *args], cwd=self.repo, env=self.env(), capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, f"git {' '.join(args)} failed: {run.stderr}")
        return run.stdout.strip()

    def commit(self, path: str, content: str, message: str) -> str:
        (self.repo / path).write_text(content, encoding="utf-8")
        self.git("add", "--", path)
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def blocks(self) -> list:
        """(label, block) of every documented loop: at least one in each reviewer, plus any in the gated-build rules."""
        found = []
        for stem in ("laravel-reviewer", "laravel-reviewer-deep"):
            blocks = loop_blocks(agent(self, stem))
            self.assertTrue(blocks, f"agents/{stem}.md documents no fenced `while read` lock loop")
            found += [(f"agents/{stem}.md", block) for block in blocks]
        for path in sorted(GATED_BUILD.rglob("*.md")):
            found += [(str(path.relative_to(REPO)), block) for block in loop_blocks(read(path))]
        return found

    def run_loop(self, shell: list, block: str, stdin: str) -> subprocess.CompletedProcess:
        script = self.work / "lock-loop.sh"
        script.write_text(block, encoding="utf-8")
        return subprocess.run([*shell, str(script)], cwd=self.repo, env=self.env(), input=stdin, capture_output=True,
                              text=True, timeout=60)

    def each(self, check) -> None:
        """Run `check(label, shell_name, block, shell)` for every documented loop under every shell."""
        for label, block in self.blocks():
            for name, shell in SHELLS:
                self.assertIsNotNone(shutil.which(shell[0]), f"{shell[0]} is not on the PATH: this gate runs the loop in it")
                with self.subTest(loop=label, shell=name):
                    check(label, name, block, shell)

    def test_untouched_gate_files_exit_zero_in_each_shell(self):
        def check(label, name, block, shell):
            run = self.run_loop(shell, block, self.pairs)
            self.assertEqual(run.returncode, 0, f"{label} under {name}: exit {run.returncode}\n{run.stdout}{run.stderr}")
        self.each(check)

    def test_a_changed_gate_file_exits_nonzero_and_is_named_in_each_shell(self):
        (self.repo / SECOND_FILE).write_text("beta, weakened\n", encoding="utf-8")

        def check(label, name, block, shell):
            run = self.run_loop(shell, block, self.pairs)
            self.assertNotEqual(run.returncode, 0, f"{label} under {name} passed a changed gate file\n{run.stdout}{run.stderr}")
            self.assertIn(SECOND_FILE, run.stdout + run.stderr, f"{label} under {name} does not name the changed path")
        self.each(check)

    def test_a_change_committed_after_the_gate_commit_exits_nonzero_in_each_shell(self):
        self.commit(FIRST_FILE, "alpha, weakened\n", "feat: touch a gate file")

        def check(label, name, block, shell):
            run = self.run_loop(shell, block, self.pairs)
            self.assertNotEqual(run.returncode, 0, f"{label} under {name} passed a gate file changed in a later commit\n"
                                                   f"{run.stdout}{run.stderr}")
            self.assertIn(FIRST_FILE, run.stdout + run.stderr, f"{label} under {name} does not name the changed path")
        self.each(check)

    def test_reading_no_pairs_exits_two_in_each_shell(self):
        def check(label, name, block, shell):
            run = self.run_loop(shell, block, "")
            self.assertEqual(run.returncode, 2, f"{label} under {name}: an empty input must exit 2, got "
                                                f"{run.returncode}\n{run.stdout}{run.stderr}")
        self.each(check)


if __name__ == "__main__":
    unittest.main()
