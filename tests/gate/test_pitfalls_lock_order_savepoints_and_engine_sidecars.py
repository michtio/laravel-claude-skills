"""Three PostgreSQL pitfalls and a per-engine run recipe from another package's S15 build.

A multi-row `UPDATE ... WHERE id IN (...)` locks rows in the order its scan meets them; on PostgreSQL that is heap
order, and an updated row moves, so two supersedes of one member deadlocked (`40P01`) in a 6-racer test while MySQL
and MariaDB stayed green. The fix locks first, `SELECT ... WHERE id IN (...) ORDER BY id FOR UPDATE`, then updates
the locked ids, with every multi-row burn in that one order; a gate that races burns runs on PostgreSQL too.

`DB::transaction()` inside a caller's open transaction makes a savepoint; on PostgreSQL each savepoint that writes
holds a subtransaction lock until the top-level commit, so 10,000 calls in one caller transaction failed with
`out of shared memory` (max_locks_per_transaction). The fix runs the closure directly when `transactionLevel()` is
above 0. The same run showed a planner trap: on a table created and filled in one transaction (no statistics),
`kind IN (...) AND (member_id = ? OR subject = ?)` was planned on an index prefix and scanned every row per call; a
UNION ALL of per-kind equalities uses the full indexes without statistics.

A package with no per-engine composer scripts and no DDEV sidecars: the builder ran throwaway engine containers on
the DDEV project network, with per-engine PHPUnit configurations in a git-ignored directory (relative paths
rewritten, the connection pinned as forced `<env>` plus `<server>`), and checked the engine by reading the sidecar's
tables after a run. The orchestrator's brief had named composer scripts the package does not have.

Requirements R66 (AC128, AC129, AC130) and R67 (AC131, AC132); R1 and R2 for each pitfall item. Gaps rows 432, 433
and 434.
Contract: tests/S12n/CONTRACT.md, section 4.

Each pitfall counts when the first line over the laravel-pitfalls references in file order naming its leading
patterns carries it; the reference keeps its Gap line and its section of the git-ignored
internal-docs/pitfall-sources.md cites the row (checked where internal-docs/ exists). The orchestrator rule counts
when the first matching line over laravel-gated-build's SKILL.md and its references (not as-builder.md or
builder-procedures.md, which are the builder's) carries it, in a reference SKILL.md names.

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_lock_order_savepoints_and_engine_sidecars.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import SKILLS, pitfall, read  # noqa: E402

GATED = SKILLS / "laravel-gated-build"
SKILL = GATED / "SKILL.md"
BUILDER_PAGES = ("as-builder.md", "builder-procedures.md")


def orchestrator_line(test: unittest.TestCase, *patterns: str, label: str) -> str:
    """The first line over SKILL.md and its orchestrator references matching every pattern."""
    skill = read(SKILL)
    paths = [SKILL] + [p for p in sorted((GATED / "references").glob("*.md")) if p.name not in BUILDER_PAGES]
    for path in paths:
        for line in read(path).splitlines():
            if all(re.search(p, line, re.I) for p in patterns):
                if path != SKILL:
                    rel = f"references/{path.name}"
                    test.assertIn(rel, skill, f"the rule lives in {rel}, but SKILL.md never names {rel}")
                return line
    test.fail(f"no line of laravel-gated-build (SKILL.md or an orchestrator reference it names) states: {label}")


class MultiRowBurnsLockInOneOrder(unittest.TestCase):
    """R66, AC128 (row 432): a multi-row burn locks by primary key in one order, and its race gate runs on PostgreSQL."""

    def test_a_multi_row_burn_locks_its_rows_by_primary_key_first(self):
        line = pitfall(self, 432, r"ORDER BY (id|the primary key)", r"FOR UPDATE",
                       label="a multi-row UPDATE ... WHERE id IN locks in scan order (heap order on PostgreSQL, 40P01); "
                             "lock first with SELECT ... ORDER BY id FOR UPDATE, then update the locked ids")
        self.assertRegex(line, r"(?i)\bIN \(", "the multi-row `WHERE id IN (...)` update")
        self.assertRegex(line, r"PostgreSQL", "the engine where it deadlocks")
        self.assertRegex(line, r"(?i)\bheap\b|\bscan order\b", "why: the scan's order, heap order on PostgreSQL")
        self.assertRegex(line, r"40P01", "the deadlock it raises")
        self.assertRegex(line, r"(?i)\b(every|each|all) (multi-row )?(burn|update)s?\b[^.]{0,80}\b(same|one)\b[^.]{0,20}\border\b",
                         "every multi-row burn uses the same order")
        self.assertRegex(line, r"(?i)\b(gate|racer|test)\b[^.]{0,120}PostgreSQL",
                         "a gate that races burns runs on PostgreSQL too, not only InnoDB")


class NoNestedSavepointsInAHotPath(unittest.TestCase):
    """R66, AC129 (row 433): no nested transaction() in a per-call hot path a caller may wrap."""

    def test_a_hot_path_runs_its_closure_directly_inside_a_caller_transaction(self):
        line = pitfall(self, 433, r"savepoint", r"transactionLevel\(\)",
                       label="DB::transaction() inside a caller's transaction makes a savepoint; on PostgreSQL each "
                             "holds a lock to the top-level commit; run the closure directly when transactionLevel() > 0")
        self.assertRegex(line, r"PostgreSQL", "the engine that keeps a lock per savepoint")
        self.assertRegex(line, r"max_locks_per_transaction|out of shared memory", "how it fails")
        self.assertRegex(line, r"(?i)\bdirectly\b", "run the closure directly")
        self.assertRegex(line, r"(?i)\bcaller", "inside a caller's open transaction")


class HotPredicatesAsIndexEqualities(unittest.TestCase):
    """R66, AC130 (row 433): hot predicates are written as index equalities, a union of branches, not IN plus OR."""

    def test_a_hot_predicate_is_a_union_of_equalities_not_in_plus_or(self):
        line = pitfall(self, 433, r"UNION ALL", r"\bOR\b",
                       label="on a table without statistics PostgreSQL plans IN plus OR on an index prefix and scans "
                             "every row; a UNION ALL of equalities uses the full indexes")
        self.assertRegex(line, r"\bIN\b", "the IN half of the predicate")
        self.assertRegex(line, r"(?i)\bstatistics\b", "the condition: a table with no statistics yet")
        self.assertRegex(line, r"(?i)\bindex", "the indexes the plan should use")
        self.assertRegex(line, r"(?i)\bequalit", "per-branch equalities")
        self.assertRegex(line, r"PostgreSQL", "the engine")
        self.assertRegex(line, r"(?i)\btime\b", "time the PostgreSQL suite")


class PerEngineRunsWithoutScripts(unittest.TestCase):
    """R67, AC131 (row 434): a package with no per-engine scripts runs throwaway engines on the DDEV network."""

    def test_a_package_without_engine_scripts_runs_throwaway_engine_containers(self):
        line = pitfall(self, 434, r"throwaway", r"(container|sidecar)", r"per-engine",
                       label="no per-engine scripts: throwaway engine containers on the DDEV project network, "
                             "per-engine configurations in a git-ignored directory, the connection pinned, the engine checked")
        self.assertRegex(line, r"(?i)\bnetwork\b", "on the DDEV project network")
        self.assertRegex(line, r"(?i)git-?ignored", "the configurations stay out of git")
        self.assertRegex(line, r"(?i)\brelative\b", "relative paths rewritten")
        self.assertRegex(line, r"<server", "the connection pinned with <server> as well")
        self.assertRegex(line, r"(?i)\bforce", "and forced <env>")
        self.assertRegex(line, r"DB_HOST", "including DB_HOST")
        self.assertRegex(line, r"(?i)\btables?\b", "the engine checked by reading the sidecar's tables after the run")


class BriefsNameARealEngineCommand(unittest.TestCase):
    """R67, AC132 (row 434): a brief names the per-engine command the repository really has."""

    def test_a_brief_names_only_engine_commands_the_repository_has(self):
        line = orchestrator_line(self, r"\bbrief", r"per-engine",
                                 label="a brief names the per-engine command the repository has, read from composer.json")
        self.assertRegex(line, r"composer\.json", "read from composer.json")
        self.assertRegex(line, r"(?i)\bscripts?\b", "its scripts")
        self.assertRegex(line, r"(?i)\bnever\b", "never a script the repository lacks")
        self.assertRegex(line, r"(?i)\bcommand\b", "the brief names the real command")


if __name__ == "__main__":
    unittest.main()
