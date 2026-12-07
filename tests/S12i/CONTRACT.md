# Gate contract: cache store statements, worktree suites and revert proofs (pack side)

Slice S12i of the laravel-layer spec, pack side: the findings a package's gate and build logged as rows 392 to 396 of the git-ignored `internal-docs/skills-gaps.md`. New requirements R40 (gate writer: Testbench worktree files, one suite on the shared test database), R41 (builder: revert checked with `cmp`, stale locked test text) and R42 (pitfall: database cache store statements) with AC63 to AC67 (PRD, decisions log 2026-11-29). The rulings below are the orchestrator's, pending the owner; where the gate writer had to choose, the contract says so.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes each row in `skills-gaps.md` with the commit that fixed it (status cell edited in place, the file never rewritten).

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_testbench_worktrees_and_shared_test_databases.py'
python3 -m unittest discover -s tests/gate -p 'test_builder_revert_checks_and_stale_locked_tests.py'
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_database_store_statements.py'
sh scripts/check.sh
ddev exec vendor/bin/pest
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run (`test_benchmark` compares the checkout before and after). The Python files carry AC63 to AC67 in their class docstrings.

## 1. Triage and design choice

Five rows, five pack changes, five lines; none is closed as a learning only.

| Row | Requirement | Design (smallest change that would have prevented the miss) |
|---|---|---|
| 392 | R42, AC67 | Pitfall bullet in single-use-and-counters.md, Pitfall 5 (after the IPv6 bullet): on the database cache store the statements a counter writes depend on whether its key exists (`DatabaseStore::add()` reads first and runs no INSERT when the key exists, `increment()` is a locking read then an UPDATE, `touch()` an UPDATE), so one shared key for unknown subjects writes UPDATEs where a known subject's fresh key writes an INSERT, an enumeration signal; key both branches per subject and run the equal-write test on a `database` cache store too |
| 393 | R40, AC63 | Gate writer line next to the DDEV worktree line (step 6): a Testbench package's scratch worktree needs the checkout's git-ignored `composer.lock` copied in before `ddev composer install -d <path>` (same versions) and `vendor/orchestra/testbench-core/laravel/.env` (its `APP_KEY`) after it, else `MissingAppKeyException`. The row's proposed fix copies both after the install; the lock goes before, or the install resolves fresh versions |
| 394 | R40, AC64 | Gate writer line beside it: the worktree's suite and the checkout's suite use the same pinned test database, so they never run at the same time. Only the gate writer makes worktrees (grep of the shipped agents and skills) |
| 395 | R41, AC65 | Builder Revert-to-prove: the existing bash-script bullet is rewritten in place: each reverted file is checked against its saved copy (`! cmp -s <copy> <path>`, also true for a deleted new file), never `git status`, which stays empty when the base's file equals HEAD (gate commits touching only `tests/`, the fix not committed yet) |
| 396 | R41, AC66 | Builder bullet under Existing tests: a fix that removes a mechanism leaves locked tests whose names or headers describe it; list each under Open for a gate writer amendment; one that now passes vacuously is a defect, fixed before merge. The gate writer's Amendment mode already covers making the amendment |

Stack evidence, pinned framework (`vendor/laravel/framework`, v13.44.1), `Illuminate/Cache/DatabaseStore.php`: `add()` (line 214) returns false when `get()` finds the key (line 216) and only otherwise runs `insertOrIgnore` (line 225, or `insert` on SQL Server, line 229); `incrementOrDecrement()` runs in a transaction a `lockForUpdate()->first()` (line 279), returns false on a missing row, else an `update` (line 304); `touch()` (line 374) is an `update` of the expiration (line 379). So a first hit on a fresh key writes one INSERT and later hits on it a SELECT FOR UPDATE plus UPDATE, while every hit on an existing shared key is the second shape.

## 2. Gate writer (`tests/gate/test_gate_writer_testbench_worktrees_and_shared_test_databases.py`)

A rule counts only when one line of agents/laravel-gate-writer.md carries all its operative words (tests/SkillContent/CONTRACT.md section 1).

1. AC63, row 393: a line with `Testbench`, `worktree`, `composer.lock` and `vendor/orchestra/testbench-core/laravel/.env`, which also says `APP_KEY` or `MissingAppKeyException`, `ignored` (a word, `git-ignored` counts) and `before`.
2. AC64, row 394: a line with `worktree`, `checkout`, `test database` and `same time`, `at once`, `concurrent`, `in parallel` or `overlap`, which also says `never` and `pinned`.

## 3. Builder (`tests/gate/test_builder_revert_checks_and_stale_locked_tests.py`)

1. AC65, row 395, the `## Revert-to-prove` section: a line with `bash`, `array`, `! cmp -s` (whitespace after `!` allowed) and `copy`/`copies`, which also says `git status`, `empty`, `HEAD` and `tests/`; and no line of the section matches `` `?git status`? must show ``.
2. AC66, row 396, anywhere in agents/laravel-builder.md: a line with `locked`, `remov...`, `name(s)` or `description(s)`, `header(s)`, `Open` and `amendment`, which also says `gate writer` (or `gate-writer`), `vacuous...`, `defect` and `before merge` (or `before the merge`).

## 4. Pitfall (`tests/gate/test_pitfalls_database_store_statements.py`)

A pitfall counts when one line of a `laravel-pitfalls` reference carries it (the first such line over the references in file order), the reference keeps its Gap line, and its `## <stem>` section of the git-ignored `internal-docs/pitfall-sources.md` cites the row, checked where `internal-docs/` exists.

1. AC67, row 392: a line with `DatabaseStore`, `add()`, `INSERT`, `UPDATE` (both case-insensitive) and `shared key`, `one key`, `shared bucket` or `one bucket` (an optional `cache ` between), which also says `increment()`, `touch()`, `exist...`, `enumerat...`, `per subject` (or `per-subject`) and `database store` or `database cache store` (backticks around `database` optional).

## 5. Constraints

First-match pins on the same words (a pin takes the first line that matches its patterns and then asks it for more, or checks the source section of that line's file). The probe placed every line as below and the gate suite stayed green apart from the cases section 7 names.

- Builder startup budget: `agent_budget.py` counts the builder file plus the preloaded laravel-pitfalls SKILL.md against 48 KB (49152 bytes). On develop (313f445) that is 42287 + 6505 = 48792 bytes: 360 bytes of headroom for both builder changes together. The probe's two lines (below) net +352 bytes and passed with 8 bytes to spare; a first, wordier draft went 1 byte over and failed `sh scripts/check.sh`. Longer wording needs a compensating trim of other builder text that no locked pin reads.
- Builder, row 395: `test_s9c_builder.py` (row 94), amended in this round (section 9), takes the first Revert-to-prove line with `bash`, `array`, `! cmp -s` and `saved copy` (or `saved copies`); the AC65 case takes the first line of the section with `bash`, `array`, `! cmp -s` and `copy`. Rewrite the existing bash-script bullet in place so one line carries all of them, plus `git status`, `empty`, `HEAD` and `tests/` for AC65, and write `saved copy` on it (a bare "its copy" passes AC65 and fails row 94). Keep `! cmp -s` off every earlier Revert-to-prove line, so both pins read the same bullet (the mutate-script bullet's plain `cmp` is fine). The probe's bullet passes both.
- Builder, row 396: keep it out of the Revert-to-prove section's earlier pins (it goes under Existing tests); keep `refuse to start` in the file (test_s8); keep out `nothing is staged`/`stage nothing` with `git commit -- ` (row 55).
- Gate writer, rows 393 and 394: the S12g DDEV worktree line (row 376) is the first with `DDEV`, `worktree`, `mount` and `own vendor/`, and the S12h sibling line (row 384) the first with `worktree`, `path repositor`, `relative`, `sibling`, `link`, `remov`: keep the new lines after the DDEV line, or keep `own vendor/` and those sibling words out of them. Keep `passability` with `src` (test_gate_writer_briefs_and_proofs.py) and `auto mode` (row 370) out of them. The probe put both right after the DDEV worktree line, before the sibling line.
- Pitfall, row 392: pitfall reference order: authorization, command-trust, concurrency, docs-claims, edge-validation, environments, idempotency, package-authoring, pii-logs, population, queued-payloads, sessions, single-use-and-counters, testing, transactions. The row 392 line matches row 131's pin (`add`, `increment`, case-sensitive `UPDATE`): keep it after Pitfall 5's exact-counter bullet in single-use-and-counters.md and out of earlier files. Keep `DatabaseStore::increment` with `expir` (row 151) and `DatabaseStore::forget`/`forget()` with `returns true` (row 112) out of it; it writes `increment()`, never `DatabaseStore::increment`. Keep `fixed order` out (row 159).
- Every Illuminate name the line adds must exist in the pinned framework (`scripts/laravel_source.py`): the probe's `DatabaseStore::add()`, `increment()`, `touch()` and `lockForUpdate()` passed `sh scripts/check.sh`.
- Shipped text names no private project (`test_skill_content_hygiene.py`, the deny list): generic examples only (a throttle, an unknown subject).
- No em dashes in shipped text.

## 6. Open

- Row 395 and the locked row 94 pin: ruled (section 9): the pin is amended to require the `cmp` check against the saved copy instead of `git status`.
- Row 394: the row offers a second fix, a worktree with its own test database through its own phpunit pin. Ruled (default accepted): not shipped; one suite run at a time is the rule (a pin edit in the worktree changes the environment the tests run in).
- Row 393: the lock is copied before the install, the `.env` after it (the row's text copies both after). Ruled (default accepted): as gated.
- Row 396: no reviewer or gated-build skill line. Ruled (default accepted): the builder's Open item is enough; the orchestrator already turns Open items into gate writer briefs.
- Row 392: no testing.md note. Ruled (default accepted): one pitfall line carries the test advice (a `database` cache store in the equal-write test).

## 7. Proofs

- Red on develop (313f445) plus the gate commits, each on its own assertion: 5 Python cases fail (2, 2 and 1 per file) with `no single paragraph or bullet states: ...` and `no laravel-pitfalls reference has a paragraph or bullet that states: ...`, never on an import or a missing file. No case is green by design.
- Passable, proven in a scratch worktree (`git worktree add --detach` in the session scratchpad, the checkout untouched): with the three gate files and the git-ignored pitfall-sources.md and deny-list.txt copied in, one candidate line per rule and one source row (single-use-and-counters citing row 392), all 5 cases went green and `sh scripts/check.sh` passed (agent budget: builder 49144 of 49152 bytes). The candidates:
  - gate writer, after the DDEV worktree line: "A Testbench package's scratch worktree also needs two git-ignored files of the checkout: copy `composer.lock` (when the package ignores it) in before `ddev composer install -d <path>`, so the worktree installs the same versions, and `vendor/orchestra/testbench-core/laravel/.env` (it holds the `APP_KEY`) in after it, or every test fails with `MissingAppKeyException`." and "The worktree's suite and the checkout's suite use the same pinned test database, and a suite that drops or refreshes its tables per test breaks the other run: never run them at the same time, one suite run at a time over the checkout and every worktree."
  - builder, the Revert-to-prove bash-script bullet rewritten: "Copy, revert and restore run as one bash script with arrays of paths; before the red, check each reverted file against its saved copy (`! cmp -s <copy> <path>`), never `git status`, which stays empty when the base's file equals HEAD (gate commits touching only `tests/`, fix uncommitted)."
  - builder, after the last Existing tests bullet: "A fix that removes a mechanism leaves locked tests whose names or headers describe it: list each under Open for a gate writer amendment; one that now passes vacuously is a defect, fixed before merge."
  - single-use-and-counters.md, Pitfall 5 after the IPv6 bullet: "On the database cache store the statements a counter writes depend on whether its key already exists: `DatabaseStore::add()` reads the key first and runs no INSERT when it exists, `increment()` is a locking read (`lockForUpdate()`) then an UPDATE, and `touch()` is an UPDATE (Illuminate/Cache/DatabaseStore.php). A throttle that counts every unknown subject on one shared key therefore writes UPDATEs where a known subject's fresh key writes an INSERT, a difference that tells which subjects exist (enumeration) to anyone who sees the statements or their timing: when the answer must not say whether the subject exists, key both branches per subject, and run the equal-write test on a `database` cache store too."
- The gate suite minus the five files that start a DDEV project (test_s3, test_s8_round3, test_branches_docs_and_gated_build_reset, test_s7, test_s1) under that mutation: 1067 run, 9 failures, 2 skipped, every one from the worktree itself (no vendor/ in the worktree, DDEV refuses a second project for the main checkout's name) in test_runnable_install_blocks, test_s6b, test_s7_round2, test_s9b_ddev and test_s9d1_tools, the same files as tests/S12h/CONTRACT.md section 7, none on agent or skill text. The worktree was removed (`git worktree list` shows the checkout only).
- Static analysis: the gate has no PHP file; the three Python files import only the standard library and `skill_content`.
- Format: none (no Python formatter in this repo; no Pint or other formatter for Python in vendor/bin or the composer scripts).
- Secret scan, one path per call: `ddev exec gitleaks dir --no-banner <file>` on each gate file and this contract: no leaks found.

Suite on the gate tip: `sh scripts/check.sh` passes. `ddev exec vendor/bin/pest`: 840 passed, 0 failed. `env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate`, run on the committed gate tip (860d2e2, this contract untracked and unchanged) with no edit during the run: 1125 run, 5 failures, 3 skipped: exactly the 5 new cases of sections 2 to 4, nothing else.

## 8. Gate commits

One commit per file, subjects `test(gate): S12i <path>`: 64ad2d2 (tests/gate/test_gate_writer_testbench_worktrees_and_shared_test_databases.py), ca87413 (tests/gate/test_builder_revert_checks_and_stale_locked_tests.py), 860d2e2 (tests/gate/test_pitfalls_database_store_statements.py), then this contract (9646f56); the amendment of section 9 adds 7d9c810 (tests/gate/test_s9c_builder.py) and this contract's amendment commit. The lock check may run as one loop over the union of these commits and paths (tests/S12c/CONTRACT.md section 3.1).

## 9. Amendment: row 94 pin (orchestrator, pending the owner)

The ruling on section 6's first question: the locked pin `tests/gate/test_s9c_builder.py::test_the_revert_runs_as_a_bash_script_and_checks_the_tree_changed` (row 94) described the mechanism row 395 removes (`git status` shows the tree changed), so after the rewrite it would pass on a line that names `git status` only as the check not to use. Amendment mode, the asserting lines only, one commit: its patterns are now `bash`, `array`, `!\s*cmp -s` and `saved cop(y|ies)` (was `git status`), and its label says each reverted file differs from its saved copy. `git diff --stat 9646f56 7d9c810 -- tests/gate/test_s9c_builder.py`: 1 file changed, 2 insertions, 2 deletions. The test name stays (the `cmp` check is how the revert shows the tree changed). The lock for that file moves to 7d9c810; the other S12i gate files stay locked at 64ad2d2, ca87413 and 860d2e2.

Red on the amended gate tip, on its own assertion: `no single paragraph or bullet states: copy, revert and restore run as a bash script with arrays, and each reverted file differs from its saved copy (! cmp -s) before the red is read`; the other 46 cases of test_s9c_builder.py stay green.

Passable: the probe's rewritten bullet (section 7) matches every pattern of the amended pin and of the AC65 case, and no earlier Revert-to-prove line carries `! cmp -s`, so both read that one bullet. The byte budget is unchanged: 360 bytes of headroom on develop, 352 used by the probe's two builder lines, 8 to spare.
