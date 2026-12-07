"""Nine gate writer rules from two packages' S14 and S21 gate rounds.

A throttle racer that sent only wrong codes could not catch a count made after the check. A post-commit side effect
that threw stranded the caller, and the gate had no throwing listener per side effect. `ddev composer test:mariadb --
--filter=X` passed the literal `--` to Pest. A `git worktree add` inside the DDEV mount has a `.git` file that points
at a host path the container cannot see, so a packaging test's git branch was never proven there. A throwaway
implementation can become a commit object without touching the branch or the working tree. A plan grep that must find
nothing tripped on a locked test's own failure message. A stopped `ddev exec` left a suite run in the container, and a
reused output file hid which run wrote it. A lock mutation stayed green on MySQL and MariaDB and went red only on
PostgreSQL. An interleave whose inner call moved the clock wrote the same value twice.

Requirement R80 (AC171 to AC179). Gaps rows 464, 465, 467, 470, 473, 474, 475 and 476. Contract:
tests/S12q/CONTRACT.md, section 3.

Each rule counts when ONE line of agents/laravel-gate-writer.md carries it by its operative words; AC179 extends the
single-use interleave line that exists today (a second copy fails, because the first match is the old line).

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_throttle_racers_side_effects_git_refs_and_lock_engines.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in  # noqa: E402


def writer_line(test: unittest.TestCase, *patterns: str, label: str) -> str:
    """The first line of agents/laravel-gate-writer.md matching every pattern."""
    return line_in(test, agent(test, "laravel-gate-writer"), *patterns, label=label)


class ThrottleRacersCarryACorrectCode(unittest.TestCase):
    """R80, AC171 (row 474): a throttle racer mixes one correct code into a burst held past the limit."""

    def test_a_throttle_racer_mixes_one_correct_code_into_a_held_burst(self):
        line = writer_line(self, r"\bthrottle", r"\bcorrect code\b",
                           label="a throttle that guards a check gets a racer that mixes one correct code into a "
                                 "burst held past the limit and asserts it answers throttled, since wrong codes only "
                                 "cannot catch a count made after the check")
        self.assertRegex(line, r"(?i)\bracer\b", "the racer")
        self.assertRegex(line, r"(?i)\bburst\b", "a burst")
        self.assertRegex(line, r"(?i)\bheld\b[^.;]{0,60}\blimit\b", "held past the limit")
        self.assertRegex(line, r"(?i)\bthrottled\b", "the correct code answers throttled")
        self.assertRegex(line, r"(?i)\bwrong codes?\b[^.;]{0,40}\bonly\b|\bonly\b[^.;]{0,40}\bwrong codes?\b",
                         "wrong codes only cannot catch it")
        self.assertRegex(line, r"(?i)\bcount\b[^.;]{0,40}\bafter the check\b", "a count made after the check")


class SideEffectsGetAThrowingListener(unittest.TestCase):
    """R80, AC172 (row 475): each side effect after a commit gets one throwing listener."""

    def test_each_post_commit_side_effect_gets_a_throwing_listener(self):
        line = writer_line(self, r"\bthrowing listener\b",
                           label="each side effect after a commit gets one throwing listener (or failing step), "
                                 "asserting all-or-nothing or completed with a record")
        self.assertRegex(line, r"(?i)\beach side effect\b|\bper side effect\b|\bone throwing listener\b[^.;]{0,60}\bside effect\b",
                         "one per side effect")
        self.assertRegex(line, r"(?i)\bafter (the|a) commit\b", "the side effects that run after the commit")
        self.assertRegex(line, r"(?i)\ball-or-nothing\b", "the all-or-nothing outcome")
        self.assertRegex(line, r"(?i)\bcomplet\w*\b[^.;]{0,40}\brecord\b", "or completed with a record")


class PerEngineArgumentsAreProvenFirst(unittest.TestCase):
    """R80, AC173 (row 476): per-engine script arguments are used only after a filtered run proves them."""

    def test_a_per_engine_script_with_arguments_is_proven_before_it_is_used(self):
        line = writer_line(self, r"test:<engine>|per-engine composer script", r"\barguments?\b",
                           label="a per-engine composer script is used with extra arguments only after a filtered run "
                                 "proves they arrive (the Tests: count narrows), else vendor/bin/pest -c "
                                 "phpunit.<engine>.xml through the runner, naming the form in the contract")
        self.assertIn("--filter", line, "the filtered run")
        self.assertIn("Tests:", line, "the count that narrows")
        self.assertIn("vendor/bin/pest -c phpunit.<engine>.xml", line, "the fallback")
        self.assertRegex(line, r"(?i)\bcontract\b", "the form is named in the contract")


class GitReadingTestsAreProvenByRef(unittest.TestCase):
    """R80, AC174 (row 464): a git-reading test is proven by a ref-based run or in the main checkout."""

    def test_a_git_reading_test_is_never_proven_only_in_a_ddev_worktree(self):
        line = writer_line(self, r"\bDDEV worktree\b", r"\bgit\b",
                           label="a test that reads git is proven through a ref-based run of the local CI runner or "
                                 "in the main checkout, never only in a DDEV worktree, and Passability: says which "
                                 "branch each probe exercised")
        self.assertIn(".git", line, "the .git file of the worktree")
        self.assertRegex(line, r"(?i)\bhost path\b", "points at a host path")
        self.assertRegex(line, r"(?i)\bcontainer\b", "the container cannot see")
        self.assertRegex(line, r"--ref\b|\bref-based\b|\bmain checkout\b", "a ref-based run or the main checkout")
        self.assertRegex(line, r"(?i)\bnever\b[^.;]{0,20}\bonly\b", "the refusal: never only in a DDEV worktree")
        self.assertIn("Passability:", line, "the hand-back says which branch each probe exercised")


class ThrowawayAsACommitObject(unittest.TestCase):
    """R80, AC175 (row 465): the commit-object throwaway is the passability route when one checkout is allowed."""

    def test_a_throwaway_implementation_can_be_a_commit_object(self):
        line = writer_line(self, r"\bcommit-tree\b",
                           label="when only one checkout is allowed, the throwaway implementation is built as a "
                                 "commit object (GIT_INDEX_FILE, read-tree, hash-object -w, update-index "
                                 "--cacheinfo, write-tree, commit-tree -p HEAD) and the CI gate runs on that sha, "
                                 "never pushed and never on a branch")
        for command in ("GIT_INDEX_FILE", "read-tree", "hash-object -w", "write-tree"):
            self.assertIn(command, line, f"the {command} step")
        self.assertRegex(line, r"(?i)\bone checkout\b", "the condition: only one checkout is allowed")
        self.assertRegex(line, r"(?i)\bsha\b", "the sha the gate runs on")
        self.assertRegex(line, r"(?i)\bCI gate\b", "the CI gate runs on it")
        self.assertRegex(line, r"(?i)\bnever\b[^.;]{0,30}\bpushed\b", "the refusal: never pushed")
        self.assertRegex(line, r"(?i)\b(on|to|by) a branch\b|\bbranch\b", "and never on a branch")


class PlanGrepsAreCheckedAgainstTheGateFiles(unittest.TestCase):
    """R80, AC176 (row 467): every plan grep is checked against the gate files before locking."""

    def test_a_plan_grep_is_checked_against_the_gate_files_before_locking(self):
        line = writer_line(self, r"\bplan grep", r"\bgate files\b",
                           label="check every plan grep against the gate files before locking, and never write the "
                                 "forbidden token in a failure message")
        self.assertRegex(line, r"(?i)\bbefore locking\b", "checked before locking")
        self.assertRegex(line, r"(?i)\bfailure message\b|\bmessage\b", "a failure message")
        self.assertRegex(line, r"(?i)\bnever\b[^.;]{0,30}\bwrit\w+\b", "the refusal: never writing")
        self.assertRegex(line, r"(?i)\bforbidden token\b|\bforbidden\b[^.;]{0,20}\btoken\b", "the forbidden token")


class EachRunWritesItsOwnOutputFile(unittest.TestCase):
    """R80, AC177 (row 470): each suite run writes its own output file, after checking for leftover runs."""

    def test_each_run_has_its_own_output_file_after_a_leftover_check(self):
        line = writer_line(self, r"\boutput files?\b", r"\bruns?\b",
                           label="write each suite run to its own output file, never reused, after checking for "
                                 "leftover runs as the runner guideline says")
        self.assertRegex(line, r"(?i)\bits own\b|\beach\b[^.;]{0,40}\bown\b", "its own file")
        self.assertRegex(line, r"(?i)\bnever reus\w*", "never reused")
        self.assertRegex(line, r"(?i)\bleftover\b", "leftover runs")
        self.assertRegex(line, r"(?i)\brunner guideline\b", "as the runner guideline says")


class LockMutationsNameTheirEngine(unittest.TestCase):
    """R80, AC178 (row 473): the contract names the engine each lock mutation is proven on."""

    def test_the_contract_names_the_engine_each_lock_mutation_is_proven_on(self):
        line = writer_line(self, r"\block mutation\b", r"\bengine\b",
                           label="name the engine each lock mutation is proven on in the contract: a delete-then-insert "
                                 "regeneration can stay green on MySQL and MariaDB through next-key locks and go red "
                                 "only on PostgreSQL")
        self.assertRegex(line, r"(?i)\bcontract\b", "named in the contract")
        self.assertIn("PostgreSQL", line, "where it goes red")
        self.assertRegex(line, r"MySQL|MariaDB", "where it can stay green")
        self.assertRegex(line, r"(?i)\bnext-key\b|READ COMMITTED", "why the engines differ")
        self.assertRegex(line, r"(?i)\bgreen\b", "stays green")


class InterleavePutsTheClockBack(unittest.TestCase):
    """R80, AC179 (row 473): in the single-use interleave the inner call puts the clock back so the outer write differs."""

    def test_the_single_use_interleave_line_also_names_the_clock_put_back(self):
        line = writer_line(self, r"\binterleaves?\b", r"\bsecond consume\b",
                           label="the single-use interleave line (a second consume between the read and the update)")
        self.assertRegex(line, r"(?i)\binner\b", "the inner call")
        self.assertRegex(line, r"(?i)\bclock\b", "the clock")
        self.assertRegex(line, r"(?i)\b(puts?|putting|restor\w*|sets?|resets?)\b[^.;]{0,40}\bback\b|\brestor\w*\b",
                         "puts the clock back")
        self.assertRegex(line, r"(?i)\bouter\b", "the outer write")
        self.assertRegex(line, r"(?i)\bdiffer", "differs from the inner one")


if __name__ == "__main__":
    unittest.main()
