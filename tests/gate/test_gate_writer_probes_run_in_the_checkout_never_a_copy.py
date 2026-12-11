"""The gate writer's hard rules forbid probing in a git worktree or in a copy of the repository, anywhere: a probe runs in
the checkout itself or not at all.

R134 (AC246), row 593 of internal-docs/skills-gaps.md. Contract: tests/S12aa/CONTRACT.md.

Reading:
- The hard rules are the `## Rules` section of agents/laravel-gate-writer.md. One line of it holds `git worktree add`,
  `copy`, `internal-docs/`, `/tmp`, `never` (or `forbid`), `probe`, `checkout` and `not at all`, so the ban names the
  worktree, the copy and the two places a copy was made, and says what is left: the checkout itself, or no probe.
  Sample line (the wording around the operative words is the builder's): "Never probe in a git worktree (`git worktree
  add`) or in a copy of the repository, whether under `internal-docs/` or `/tmp` or anywhere else: a probe runs in the
  checkout itself or not at all."
- No other line of the file tells the gate writer to use a worktree or a copy. A line that names a worktree, the
  `.gate-probe` directory or a scratch or throwaway copy or clone must name it after a negation (`never`, `forbid...`,
  `no`, `not`, `nor`, `without`) in the same sentence: a line that only warns ("a `git worktree add` inside the DDEV
  mount has a `.git` file ...") or only instructs ("Make that copy at `internal-docs/.gate-probe/`") has no negation
  before the name and fails. The commands that only a worktree needs (`composer install -d <path>`,
  `--dir=<path>`, `git worktree remove`) are gone from the file.

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_probes_run_in_the_checkout_never_a_copy.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in, section  # noqa: E402

COPY_FORMS = re.compile(
    r"worktree|\.gate-probe|\b(?:throwaway|scratch)\s+(?:copy|clone|worktree|directory)\b|\bgit clone\b|\bthrowaway clone\b",
    re.I)
NEGATION = re.compile(r"\b(?:never|forbid\w*|no|not|nor|without)\b", re.I)
WORKTREE_ONLY_COMMANDS = ("composer install -d", "--dir=<path>", "git worktree remove")


def gate_writer(test: unittest.TestCase) -> str:
    return agent(test, "laravel-gate-writer")


def unnegated(line: str) -> list:
    """The copy forms of a line that have no negation before them in their own sentence."""
    found = []
    for match in COPY_FORMS.finditer(line):
        sentence = re.split(r"[.;] ", line[: match.start()])[-1]
        if not NEGATION.search(sentence):
            found.append(match.group(0))
    return found


class TheHardRulesForbidAProbeInAWorktreeOrACopy(unittest.TestCase):
    """R134, AC246 (row 593)."""

    def test_a_hard_rule_forbids_git_worktree_add_and_any_copy_naming_internal_docs_and_tmp_and_leaves_the_checkout_or_no_probe(self):
        rules = section(gate_writer(self), "Rules")
        self.assertTrue(rules.strip(), "agents/laravel-gate-writer.md has no `## Rules` section")
        line_in(self, rules, r"git worktree add", r"\bcopy\b|\bcopies\b", r"internal-docs/", r"/tmp",
                r"\bnever\b|\bforbid\w*|\bmust not\b", r"\bprobe\w*", r"\bcheckout\b", r"not at all",
                label="a hard rule: never probe in a `git worktree add` or in a copy of the repository (`internal-docs/` "
                      "and `/tmp` named); a probe runs in the checkout itself or not at all")


class NoLineOffersAWorktreeOrACopyAnyMore(unittest.TestCase):
    """R134, AC246 (row 593)."""

    def test_every_line_that_names_a_worktree_or_a_scratch_copy_names_it_after_a_negation(self):
        offenders = []
        for number, line in enumerate(gate_writer(self).splitlines(), 1):
            hits = unnegated(line)
            if hits:
                offenders.append(f"line {number}: {sorted(set(hits))} in `{line.strip()[:110]}...`")
        self.assertEqual([], offenders, "the gate writer still tells a probe to run in a worktree or a copy, or "
                                        "names one without forbidding it:\n" + "\n".join(offenders))

    def test_the_commands_only_a_worktree_needs_are_gone(self):
        text = gate_writer(self)
        found = [needle for needle in WORKTREE_ONLY_COMMANDS if needle in text]
        self.assertEqual([], found, f"the gate writer still carries worktree-only commands: {found}")


if __name__ == "__main__":
    unittest.main()
