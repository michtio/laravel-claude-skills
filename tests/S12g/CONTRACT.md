# Gate contract: read replicas, lock indexes and contract doubles (pack side)

Slice S12g of the laravel-layer spec, pack side: the findings a package's review round (its gate, build and deep review) logged as rows 371 to 380 of the git-ignored `internal-docs/skills-gaps.md`. New requirements R34 (gate writer), R35 (reviewers and the builder's Checker gate) and R36 (pitfalls) with AC47 to AC53 (PRD, decisions log 2026-11-29). The rulings below are the orchestrator's, pending the owner; where the gate writer had to choose, the contract says so.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes each row in `skills-gaps.md` with the commit that fixed it (status cell edited in place, the file never rewritten), or with this contract's section for a row that needs no pack change.

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_lock_structure_replicas_and_contract_doubles.py'
python3 -m unittest discover -s tests/gate -p 'test_reviewers_read_after_write_and_builder_checker_skip.py'
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_read_replicas_snapshots_and_lock_ranges.py'
sh scripts/check.sh
ddev exec vendor/bin/pest
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run (`test_benchmark` compares the checkout before and after). The Python files carry AC47 to AC53 in their class docstrings.

## 1. Triage and design choice

Ten rows: nine get a pack change, folded into ten rules; row 376's refusal is already covered and only its DDEV mechanics are new.

| Row | Requirement | Design (smallest change that would have prevented the miss) |
|---|---|---|
| 371 | R35, AC49 | One line in each reviewer (the deep reviewer's Review rules, the reviewer's Checks): the reviewer first confirms the connection has a `read` key; a read-after-write outside a transaction on that connection is a finding unless it uses `useWritePdo()`, `onWriteConnection()`, a locking read, or a connection set to read on its write connection (`useWriteConnectionWhenReading()`); `sticky` after a write in the same request is the other escape (amended in review round 1, section 10) |
| 372 | R36, AC51 | Pitfall line: a SELECT goes to the read PDO unless the connection is in a transaction, the query uses `useWritePdo()` (or the connection reads on its write connection), or the connection is sticky and already wrote in this request; sticky holds per connection instance and request |
| 373 | R34 AC47, R36 AC52 | Testing note: the lagging-replica recipe (a second connection's REPEATABLE READ snapshot, read once, set with `setReadPdo()`, rolled back in a `finally`); a gate writer line that sends a read-after-write criterion to it |
| 374 | R34, AC47 | Gate writer line: the in-process interleave harness (`DB::listen`) runs on one connection, so a race a row lock fixes is pinned by structure (`FOR UPDATE` inside the transaction before the write, no outermost commit between) from a query and transaction-event log, named under Open; the racer pattern still applies when a shared service exists (amended in review round 1). The row's two-connection harness (Fibers, a per-fiber default connection) is rejected as the row itself proposes: it needs a lock wait timeout |
| 375 | R34, AC47 | Gate writer line: a gate that adds a method to an interface greps `implements <Interface>` across the tests; a double missing the method fatals its file on load. Unlocked doubles are amended in the same gate round, a locked double only under Amendment mode, else stop and ask (amended in review round 1). Adding an interface method is a signature change, so the S12f amendment rule applies (a brief ruling it breaking authorizes the minimal amendments; without one, stop and ask) |
| 376 | R34, AC48 | The refusal is S12f's ordered passability chain (AC44, step 6): no new refusal rule. New: a scratch worktree in a DDEV project sits inside the project mount and gets its own `vendor/`; a symlinked `vendor/` autoloads the checkout's `src/` (Composer's `autoload_psr4.php` takes `$baseDir = dirname($vendorDir)` from the real vendor directory) |
| 377 | R34, AC48 | Gate writer line: a convention test pins the convention's structure or intent, never a literal needle that another spelling passes. Fixed in that project (a shared support method); only the pack rule was open |
| 378 | R36, AC51 | Pitfall line: inside a transaction `useWritePdo()` is redundant (the read PDO is the write PDO while a transaction is open), and `lockForUpdate()` sets it itself |
| 379 | R36, AC53 | Pitfall line: an InnoDB locking read whose predicate has no leading index locks the scanned range with gap locks under REPEATABLE READ, blocking inserts, while PostgreSQL locks only matching rows; check the plan (EXPLAIN), index the lock predicate's leading columns (a spec question when the schema is the spec's), state the per-engine behavior in the docblock |
| 380 | R35, AC50 | Builder line in the Checker gate section: an orchestrated brief that forbids agents skips steps 1 to 3, and the hand-back names the diff range for the caller's review |

Stack evidence, pinned framework (`vendor/laravel/framework`, v13.44.1): `Illuminate/Database/Connection.php` `getReadPdo()` (lines 1413 to 1431: write PDO while `transactions > 0`, or when `readOnWriteConnection` is set, or when `recordsModified` and `sticky`), `setReadPdo()` (line 1490); `Illuminate/Database/Query/Builder.php` `lock()` calls `useWritePdo()` (line 3411) and `lockForUpdate()` calls `lock(true)`.

## 2. Gate writer rules (`tests/gate/test_gate_writer_lock_structure_replicas_and_contract_doubles.py`)

A rule counts only when one line of `agents/laravel-gate-writer.md` carries all its operative words (tests/SkillContent/CONTRACT.md section 1).

1. AC47, row 374: a line with `DB::listen`, `one connection` (or `single`, `same`), `structur...`, `FOR UPDATE` and `no outermost commit between`, which also says `transaction-event` (or `transaction event`), `Open`, `racer` and `shared service`.
2. AC47, row 373: a line with `read-after-write` (any separator), `replica`, `setReadPdo()` and `testing`.
3. AC47, row 375: a line with `implements <Interface>` (literally), `method`, `double(s)`, `on load` and `amend...`, which also says `same round` or `same gate round`, `unlocked`, `Amendment mode` and `stop and ask`.
4. AC48, row 376: a line with `DDEV`, `worktree`, `mount...` and `own vendor/` (backticks optional), which also says `symlink...` and `autoload...`.
5. AC48, row 377: a line with `convention`, `literal`, `needle` and `structur...` or `intent`, which also says `never`.

## 3. Reviewer and builder rules (`tests/gate/test_reviewers_read_after_write_and_builder_checker_skip.py`)

1. AC49, row 371: a line of `agents/laravel-reviewer-deep.md` and a line of `agents/laravel-reviewer.md`, each with `read after write` (any separator), `` `read` `` (the config key, in backticks), `useWritePdo()`, `onWriteConnection()`, `locking read`, `useWriteConnectionWhenReading` or `read on its write connection`, `sticky` and `transaction`, which also says `confirm...` and never `only other escape`.
2. AC50, row 380: a line inside the `## Checker gate` section of `agents/laravel-builder.md` with `orchestrat...`, `forbid...`, `agents`, `steps 1 to 3` and `diff range`.

## 4. Pitfalls and testing note (`tests/gate/test_pitfalls_read_replicas_snapshots_and_lock_ranges.py`)

A pitfall counts when one line of a `laravel-pitfalls` reference carries it (the first such line over the references in file order), the reference keeps its Gap line, and its `## <stem>` section of the git-ignored `internal-docs/pitfall-sources.md` cites the row (`skills-gaps row N`, or `skills-gaps rows ..., N`), checked where `internal-docs/` exists. A testing note goes in `references/testing.md` under the same rules (`## testing`).

1. AC51, row 372, any pitfall reference: a line with `replica`, `read-after-write` (any separator, or `read your (own) write(s)`), `transaction`, `useWritePdo()` and `sticky`, which also says `request`; that reference's source section cites row 372.
2. AC51, row 378, any pitfall reference: a line with `useWritePdo()`, `inside a transaction` (or `the`), `redundant` (or `needs no`, `not needed`) and `lockForUpdate()`; that reference's source section cites row 378.
3. AC52, row 373, testing.md: a line with `REPEATABLE READ`, `snapshot`, `setReadPdo(`, `finally` and `PostgreSQL`, which also says `MySQL`; the `## testing` source section cites row 373.
4. AC53, row 379, any pitfall reference: a line with `FOR UPDATE`, `gap lock(s)`, `InnoDB`, `PostgreSQL`, `leading` and `index...`; that reference's source section cites row 379.

The probe (section 7) put items 1 and 2 in transactions.md (a new pitfall section after Pitfall 1's `DB::afterCommit()` paragraph), item 4 in concurrency.md after the "Put the re-read in one place" paragraph, and item 3 in testing.md. Placement is the builder's within section 5.

## 5. Constraints

First-match pins on the same words (a pin takes the first line that matches its patterns and then asks it for more). The probe placed every line as below and the whole non-DDEV gate suite stayed green apart from the cases section 7 names.

- Builder, `test_lock_loops_and_builder_handoffs.py`: the first `## Checker gate` line with `Checker: not run (caller forbids agents)` must also say `caller` or `orchestrator` (`orchestrated` does not match). A row 380 line that quotes that hand-back line, placed before step 4, becomes the first match: keep `caller` in it (the probe's line says "for the caller's review").
- Gate writer, `test_agent_field_learnings.py` (row 141): the first line with `single-use`, `interleav`, `read` or `SELECT`, and `update`. The row 374 line names `interleaving`, `read` and `FOR UPDATE`: keep `single-use` out of it, or place it after the existing "A single-use gate also interleaves" line.
- Gate writer, `test_s9c_gate_writer.py`: the first line with `Breaks later` and `grep` or `search` is then asked for `removed` or `renamed`. The row 375 line names `Breaks later:` and `greps`: place it after the existing "`Breaks later:` lists non-gate tests" line (the probe's placement), or keep `Breaks later` out of it. The first line with `amend`, `authori[sz]` and `locked gate file(s)` is asked for `only` or `minimal` and `git diff --stat`: keep `authoriz...` out of the row 375 line.
- Gate writer, `test_gate_writer_locked_callers_fakes_and_proof_trees.py` (S12f, row 353): the first line with `signature`, `semantic`, `locked`, `grep`, `fixture`, `amend` and `Breaks later` is asked for `same (gate) round`. Keep `semantic` or `fixture` out of the row 375 line (the probe's line has neither).
- Gate writer, `test_gate_writer_briefs_and_proofs.py`: the first line with `passability`, `worktree` (or a `tests/` stub) and `src`. The row 376 line names `worktree` and `src/`: keep `passability` out of it, or place it after step 6's existing worktree line (the probe put it right after the auto-mode chain line).
- Gate writer, S12f `test_gate_writer_locked_callers_fakes_and_proof_trees.py` (row 370): the first line with `auto mode`, `refus`, `worktree` and `sample`. Keep `auto mode` out of the row 376 line.
- Pitfalls, `test_pitfalls_cache_and_concurrency.py`: row 141 takes the first line over the references with `interleav`, `read` or `SELECT`, `update` and `different`; row 111 the first with `interleav`, `double`, `add` and `atomic`. Keep `interleav` out of the row 379 line in concurrency.md (it precedes single-use-and-counters.md in file order).
- Reference order for `pitfall()`: concurrency.md precedes single-use-and-counters.md (Pitfall 7 already names gap locks) and transactions.md. A row 379 line placed after an earlier line carrying all of item 4's words would not be the one checked; the probe found none.
- Every Illuminate name a skill or agent adds must exist in the pinned framework (`scripts/laravel_source.py`): the probe's `DB::listen`, `DB::connection()`, `setReadPdo()`, `useWritePdo()` and `lockForUpdate()` passed `sh scripts/check.sh`.
- The agent files stay under the 48 KB startup budget (`agent_budget.py`): the builder is at 41.0 KB before this slice; the probe's line adds about 0.2 KB.
- Shipped text names no private project (`test_skill_content_hygiene.py`): generic examples only (a claim readback, a guard read, a `kind, subject` predicate).
- No em dashes in shipped text.

## 6. Open

- Row 375 against the S12f amendment rule: adding an interface method is ruled a signature change, so the line amends locked doubles under Amendment mode (a brief ruling it breaking) and lists the rest under `Breaks later:`. Default: no separate authorization wording in the new line; the Amendment mode line governs.
- Row 376: closed as covered for the refusal (S12f's ordered chain, AC44); the DDEV worktree line is the only change. Default: the worktree path git ignores is the project's choice (the line says "a path git ignores"); no shipped `.gitignore` entry.
- Row 371: gated in both reviewers. The builder and the debugger get no line; the pitfall (R36) is what they load. Default: no builder line.
- Row 380: the line goes in the builder's Checker gate. The gated-build skill already tells the main session to run the checker when the builder reports `Checker: not run (caller forbids agents)` (locked in `test_lock_loops_and_builder_handoffs.py`). Default: no skill change.
- Row 379: the pitfall says to propose the index as a spec question when the schema is the spec's. Default: no static rule (an index on a lock predicate depends on the schema, which a lexical check cannot see).
- Row 377's convention rule targets gate writers in consumer projects; this pack's own convention tests are text pins by design (one line carries the words). Default: no change to the pack's own gates.

## 7. Proofs

- Red on develop (a59fff1) plus the gate commits, each on its own assertion: the 12 Python cases (5, 3 and 4 per file) fail with `no single paragraph or bullet states: ...`, `laravel-pitfalls/references/testing.md has no paragraph or bullet that states: ...` and `no laravel-pitfalls reference has a paragraph or bullet that states: ...`, never on an import or a missing file.
- Passable, proven in a scratch worktree (`git worktree add --detach` in the session scratchpad, the checkout untouched): with the three gate files and the git-ignored pitfall-sources.md copied in, one candidate line per rule (five gate writer lines, a line in each reviewer, a Checker gate line, a transactions.md section with two bullets, a concurrency.md paragraph, a testing note) and three source rows (transactions citing 371, 372 and 378; concurrency citing 379; testing citing 373), all 12 cases went green and `sh scripts/check.sh` passed (symbols, agent budget, facts, lexical, deny list). Under the mutation, the gate suite minus the five files that start a DDEV project (test_s3, test_s8_round3, test_branches_docs_and_gated_build_reset, test_s7, test_s1) ran 1048 tests with 9 failures and 2 skipped, every failure from the worktree itself (DDEV refuses a second project for the main checkout's name; no vendor/ in the worktree) in test_runnable_install_blocks, test_s6b, test_s7_round2, test_s9b_ddev and test_s9d1_tools, none on agent or skill text. The worktree was removed (`git worktree list` shows the checkout only).
- Static analysis: the gate has no PHP file; the three Python files import only the standard library and `skill_content`.
- Format: none (no Python formatter in this repo; no Pint or other formatter for Python in vendor/bin or the composer scripts).
- Secret scan, one path per call: `ddev exec gitleaks dir --no-banner <file>` on each gate file and this contract.

## 8. Suite on the gate tip

`sh scripts/check.sh` passes. `ddev exec vendor/bin/pest`: 840 passed, 0 failed. `env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate`, run on the committed gate tip (31cfb70, this contract untracked and unchanged) with no edit during the run: 1106 run, 12 failures, 3 skipped: exactly the 12 new cases of sections 2 to 4 (5, 3 and 4), nothing else.

## 9. Gate commits

One commit per file, subjects `test(gate): S12g <path>`: dc160c9 (tests/gate/test_gate_writer_lock_structure_replicas_and_contract_doubles.py), 269b0c7 (tests/gate/test_reviewers_read_after_write_and_builder_checker_skip.py), 31cfb70 (tests/gate/test_pitfalls_read_replicas_snapshots_and_lock_ranges.py), then this contract. The lock check may run as one loop over the union of these commits and paths (tests/S12c/CONTRACT.md section 3.1).

## 10. Review round 1 amendment (orchestrator, pending the owner)

Review round 1 on the build (head 961000e) found AC49's "sticky is the only other escape" incomplete: `lockForUpdate()` and `sharedLock()` call `lock()`, which calls `useWritePdo()` (`Illuminate/Database/Query/Builder.php`, lines 3406 to 3445); `Model::onWriteConnection()` returns `static::query()->useWritePdo()` (`Illuminate/Database/Eloquent/Model.php`, line 866); `useWriteConnectionWhenReading()` sets `readOnWriteConnection`, which `getReadPdo()` reads (`Illuminate/Database/Connection.php`, lines 1354 and 1419). R35 and AC49 are amended (sections 1 and 3), and so are two AC47 pins: the lock-structure line says "no outermost commit between" and keeps the racer pattern when a shared service exists, and the interface-double line amends unlocked doubles in the same round, locked doubles only under Amendment mode, else stop and ask (sections 1 and 2).

Amendment mode, only the asserting lines, one commit per file: c5bc651 (tests/gate/test_gate_writer_lock_structure_replicas_and_contract_doubles.py, 8 insertions, 2 deletions) and 1c76788 (tests/gate/test_reviewers_read_after_write_and_builder_checker_skip.py, 13 insertions, 6 deletions); `git diff --stat 49adfc8 1c76788 -- tests/gate`: 2 files changed, 21 insertions, 8 deletions. The lock for these two files moves to c5bc651 and 1c76788; the pitfalls file stays locked at 31cfb70.

Red on 961000e plus the amendments, each on its new words: the two AC49 cases (`no single paragraph or bullet states: a read-after-write outside a transaction on a connection with a `read` config ...`), the row 374 case (`no single paragraph or bullet states: ... no outermost commit between`) and the row 375 case (`'(?i)\bunlocked\b' not found`). The other eight S12g cases stay green.

Passable, proven in a scratch worktree at 961000e: with both reviewer lines, the gate writer's lock-structure line and its interface-double line rewritten to the ruling, all 8 cases of the two files went green and `sh scripts/check.sh` passed (the names `onWriteConnection()`, `sharedLock()` and `useWriteConnectionWhenReading()` resolve). The non-DDEV gate suite under that mutation: 1048 run, the same 9 worktree-only failures as section 7 (test_runnable_install_blocks, test_s6b, test_s7_round2, test_s9b_ddev, test_s9d1_tools), none on agent or skill text. The worktree was removed.

Constraints for the rewritten lines:

- Reviewers: one line each carries `read after write` (any separator), `` `read` `` in backticks, `useWritePdo()`, `onWriteConnection()`, `locking read`, `useWriteConnectionWhenReading` or `read on its write connection`, `sticky`, `transaction` and `confirm`, and drops "only other escape".
- Gate writer, lock structure: the existing row 374 words plus `no outermost commit between`, `racer` and `shared service`. The racer line ("A criterion that says parallel or concurrent and has a shared service") comes first and stays the first match for pins on `racer` and `shared service`; keep `single-use` out of the rewritten line (row 141 pin).
- Gate writer, interface doubles: the existing row 375 words plus `unlocked`, `Amendment mode` and `stop and ask`. Keep `authoriz...`, `semantic` and `fixture` out of it, and keep it after the "`Breaks later:` lists non-gate tests" line (section 5).
