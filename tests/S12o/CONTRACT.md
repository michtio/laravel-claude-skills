# Gate contract: field learnings from two packages' S4, S5 and S15b rounds

Slice S12o of the laravel-layer spec. Gaps rows 436 to 448: five pitfall items, five gate writer rules, a rule for proposed fixes in the checker and both reviewers, an orchestrator brief line, a planner slice-block line and a runner guideline line. New requirements R69 to R73 with AC134 to AC147 (PRD, decisions log 2026-11-30). Every choice below is the orchestrator's, pending Michael.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes rows 436 to 448 in `skills-gaps.md` with the commit that fixed them (status cell edited in place, the file never rewritten).

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_request_caches_engine_proofs_write_pdo_and_route_bindings.py'
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_schema_additions_object_reads_replicas_and_fixtures.py'
python3 -m unittest discover -s tests/gate -p 'test_proposed_fixes_return_type_briefs_and_not_here.py'
ddev exec vendor/bin/pest tests/Profile/RunnerOneRunPerDatabaseTest.php tests/Profile/RunnerOrphanedRunsTest.php tests/Profile/RunnerHostLoopAndLarastanCacheTest.php tests/Profile/RunnerPathListTest.php tests/Profile/RunnerQuotingTest.php
sh scripts/check.sh
ddev exec vendor/bin/pest
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run (`test_benchmark` compares the checkout before and after), and with no scratch worktree inside the checkout.

## 1. Triage: one decision per row

| Row | Decision | Where the rule lives | Builder bytes |
|---|---|---|---|
| 436 | Pitfall item | suggested `package-authoring.md`, a new pitfall (R69, AC134) | 0 |
| 437 | Agent rule, three copies kept the same | review checker and reviewer `## Findings`, deep reviewer review rules (R71, AC144) | 0 |
| 438 | Gate writer rule | `## Test design` (R70, AC139) | 0 |
| 439 | Gate writer rule | `## Amendments and the commit` (R70, AC140) | 0 |
| 440 | Orchestrator rule | gated-build `references/orchestrator.md` `## Briefs` (R72, AC145) | 0 |
| 441 | Gate writer rule | `## Test design` (R70, AC141) | 0 |
| 442 | Pitfall item extending R67's per-engine recipe: the `<server>` pins are already there (S12n), the proof that the run reached its engine is new | `environments.md` Pitfall 8, after the throwaway-container bullet (R69, AC135) | 0 |
| 443 | Pitfall item extending transactions Pitfall 4 (which already names `useWritePdo()` as one escape) | `transactions.md` Pitfall 4 (R69, AC136) | 0 |
| 444 | Gate writer line extended, not copied | the lagging-replica line AC47 pins (R70, AC142) | 0 |
| 445 | Pitfall item | suggested `package-authoring.md` (R69, AC137) | 0 |
| 446 | Gate writer line extended (row 88's protocol-fixtures line), plus a laravel/passkeys fact | gate writer `## Test design` (R70, AC143); `sessions.md` Pitfall 7 (R69, AC138) | 0 |
| 447 | Runner guideline line, every project the setup writes one for (DDEV app, DDEV package, host package): every agent session loads it, the gate writer that hit it included | `RunnerGuidelinePlanner` (R73, AC147) | 0 |
| 448 | Planner slice-block field | `agents/laravel-planner.md` `## Plan format` template (R72, AC146) | 0 |

No builder text: its startup stays 42625 of AC125's 43008.

## 2. Pitfalls (`tests/gate/test_pitfalls_request_caches_engine_proofs_write_pdo_and_route_bindings.py`, R69)

Each case reads the first line over the laravel-pitfalls references in file order that matches its leading patterns, then asserts the rest; the reference keeps its Gap line and its `internal-docs/pitfall-sources.md` section cites the row.

1. AC134 (row 436): leading `per-request` and `controller`; also `$request->attributes`, `scoped`, `constructor` or `injected`, route ... keeps ... instance, `Octane`, `never`, `second request`.
2. AC135 (row 442): leading `nonexistent` and `host`; also `DDEV`, `$_SERVER`, `DB_HOST`, `DB_USERNAME` or `DB_PASSWORD`, `<server`, `fail(s)`, `counter` or `Com_insert`, and `before ... count(s)` or `proves nothing`.
3. AC136 (row 443): leading `useWritePdo()` and `opt-in`; also `deciding`, `never`, `transaction`, `sticky`, `every other caller` (or `other callers`), `replica`, `snapshot` or `setReadPdo()`, `red`.
4. AC137 (row 445): leading `Route::bind(` and `parameter`; also `Route::model`, `provider(s)`, `grep`, `every route` / `app-wide` / `globally`, `404`, `scoped` or answered the same, `never`.
5. AC138 (row 446): leading `passkeys` and `fixtures` (or `test helpers`); also `dist`, `Testbench`, `discover...`, `PasskeysServiceProvider`, `user_handle_secret`, set-up.

Security decisions pinned as phrases (AC134, AC136, AC137): the condition (a per-request value; the query that decides; an id that must be scoped or answered alike), the default branch (on the request; every other caller keeps the replica; another name) and the refusal (`never`).

Red on develop (b27a63c), all five: `no laravel-pitfalls reference has a paragraph or bullet that states: ...`.

## 3. Gate writer (`tests/gate/test_gate_writer_schema_additions_object_reads_replicas_and_fixtures.py`, R70)

1. AC139 (row 438): first line with `getColumnListing` and `base`; also never ... guess, `exactly one`, `null...`, `before the migration` or `pre-migration`, `header`.
2. AC140 (row 439): first line with `->up()` and `migration`; also `adds a migration`, `locked`, `exact list(s)`, `amendment`, `same gate round`.
3. AC141 (row 441): first line with `get_object_vars` and `property_exists`; also never ... `property_exists`, `PHPStan`, `impossibleType`, `before`, `after`, `red`.
4. AC142 (row 444): the line AC47 takes (`read.after.write`, `replica`, `setReadPdo()`, `testing`); also `every value`, `another write`, `not only`. Extends that line; a second copy fails because the first match is the old line.
5. AC143 (row 446): the line row 88's pin takes (`fixtures`, `synthetic`, keys); also `vendor/`, `ships` or `upstream`, `tests/Support`, `Testbench`, `discover...`, `register(s)`, `provider`.

Red on develop: AC139 to AC141 `no single paragraph or bullet states: ...`; AC142 `Regex didn't match: '(?i)\bevery value\b' not found in '- A read-after-write criterion ...'`; AC143 `Regex didn't match: 'vendor/' not found in '- Protocol fixtures are synthetic ...'`.

## 4. Proposed fixes, briefs, plan blocks (`tests/gate/test_proposed_fixes_return_type_briefs_and_not_here.py`, R71, R72)

1. AC144 (row 437), one subtest per agent (`laravel-review-checker`, `laravel-reviewer`, `laravel-reviewer-deep`): first line with `guarantee` and `red without`; also `Fix`, `guard`, `trac...`, `no-op` or `always pass`, `test`. A security rule about review advice: the condition (a Fix that adds a guard), the check (what the callee guarantees) and the proof (the test red without the fix) are pinned as phrases.
2. AC145 (row 440): first line over gated-build SKILL.md, then `references/*.md` in name order without `as-builder.md` and `builder-procedures.md`, with `brief` and `return type`, in a reference SKILL.md names; also `current`, backward-compatible or `BC`, `option(s)`, `event`.
3. AC146 (row 448): first planner line with `Not here`; also `ruling(s)`, `another slice` or `elsewhere`, a slice id (`S\d+`), `none`.

Red on develop: AC144 `no single paragraph or bullet states: <agent>: ...` in all three subtests; AC145 `no line of laravel-gated-build (SKILL.md or an orchestrator reference it names) states: ...`; AC146 `no single paragraph or bullet states: ...`.

## 5. Runner guideline (`tests/Profile/RunnerOneRunPerDatabaseTest.php`, R73)

AC147 (row 447): for the `app` fixture on DDEV and the `package` fixture on DDEV and on the host, after `claude-skills:setup --yes`, exactly one line of `.ai/guidelines/claude-skills-runner.md` matches `one suite run per test database`; it contains `background`, `foreground`, `tables`, `worktree(s)` and `finished` or `completed`. Red on develop: `Failed asserting that actual size 0 matches expected size 1.` in all three cases.

## 6. Constraints

- Every existing locked pin stays green. No amendment.
- Gate writer first-match pins: AC47 (`read.after.write`, `replica`, `setReadPdo()`, `testing`) and row 88's (`fixtures`, `synthetic`, keys) take the lines AC142 and AC143 extend. The protocol-fixtures line comes before "Fixtures shared across gate rounds", so it must not match `tests/Support` with `gate commit` or `lock` (test_s9c_gate_writer, row 122), nor `helpers?` with `tests/Support` and `class` (test_agent_field_learnings), nor `workbench/` with `tests/Support/` (test_gate_writer_env_traits_and_names).
- Pitfall first-match pins: transactions Pitfall 4's pins (test_pitfalls_read_replicas_snapshots_and_lock_ranges, `useWritePdo()` with `sticky`, and with `inside a transaction` plus `redundant`) take the earlier bullets; the AC136 line goes after them, or carries neither pair. Environments Pitfall 8's AC131 pin (`throwaway`, container or sidecar, `per-engine`) and the S12j pins stay on their lines; the AC135 line goes after the AC131 bullet or avoids that triple.
- Orchestrator: AC123 (`checkout` plus `resum...`), AC124 (`sibling` plus `consumer`) and AC132 (`brief` plus `per-engine`) take the first match over the same file list; the AC145 line carries none of those pairs.
- Runner guideline: the AC147 line carries no `orphan` (AC133 counts it), no path-list phrase with `variable` (R57), no `metacharacter`/`pipe` with a double-quoted phrase, no `${=` and no `clear-result-cache`. No new Pest description names PHPStan (`test_s3.py` filters on it).
- Budgets: the checker stays under 16 KB with its preload (probe 7836 + 6431), every agent under 48 KB (gate writer probe 35964). The builder adds nothing.
- Sources: each new pitfall's section in the git-ignored `internal-docs/pitfall-sources.md` cites its row (436, 442, 443, 445, 446). Shipped text: no private project or package name, generic examples (the public laravel/passkeys is named where its facts are), no em dashes; the symbol check resolves every Illuminate symbol named (`Route::bind`, `Route::model`, `Schema::getColumnListing`).

## 7. Open (orchestrator defaults, pending Michael)

1. Row 437 goes to all three review agents, kept word for word the same, not only the checker the row names first.
2. Row 442 extends the S12n recipe with the proof only; the `<server>` pins the row asks for already ship (AC131).
3. Row 443 extends transactions Pitfall 4, not edge-validation.
4. Row 446 is split: the generic rule extends the gate writer's protocol-fixtures line, the laravel/passkeys facts go to `sessions.md` Pitfall 7.
5. Row 447 lives in the runner guideline (every project the setup writes one for), not in an agent file or builder-procedures.md.
6. Row 448 is a slice-block field (`Not here`), not a separate rule.

## 8. Proofs

- Red on develop (b27a63c) with the gate files in place: 13 Python cases (AC134 to AC146; AC144 as three subtests) and 3 Pest cases (AC147), each on its leading assertion, never an import or a missing file, as in sections 2 to 5.
- Passable, proven in a scratch worktree of the branch inside the project mount (`git worktree add --detach internal-docs/s12o-wt`, git-ignored, removed afterwards) with the git-ignored `pitfall-sources.md`, `deny-list.txt` and `spikes/` copied in and `vendor/` copied: a probe of every line of section 1 plus a source row per pitfall item. Results: the three new Python gate files green, with the neighbouring first-match files (test_pitfalls_lock_order_savepoints_and_engine_sidecars, test_gate_writer_lock_structure_replicas_and_contract_doubles, test_s9c_gate_writer, test_pitfalls_read_replicas_snapshots_and_lock_ranges, test_agent_field_learnings, test_gate_writer_env_traits_and_names); the runner Pest files plus S9d1RunnerTest and RunnerGuidelinePublishingTest 32 passed; the full Pest suite 877 passed; `sh scripts/check.sh` all gates passed; the full gate suite in the worktree (`env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate`, probe committed, no edit during the run) 1203 run, 4 failures, 3 skipped, all four from the worktree itself as in S12j to S12n (test_runnable_install_blocks, test_s6b, test_s7_round2, test_s9b_ddev). The worktree was removed before the checkout's project-wide runs.
- Format: none (no Python formatter, no Pint in this repo); PHPStan's `paths` cover `src` only.

## 9. Gate commits

One commit per file, subjects `test(gate): S12o <path>`: 0dbcec9 (tests/gate/test_pitfalls_request_caches_engine_proofs_write_pdo_and_route_bindings.py), 533c29e (tests/gate/test_gate_writer_schema_additions_object_reads_replicas_and_fixtures.py), d84490d (tests/gate/test_proposed_fixes_return_type_briefs_and_not_here.py), 7335682 (tests/Profile/RunnerOneRunPerDatabaseTest.php), then this contract.
