# Gate contract: builder budget relief and field learnings from another package's S15 build

Slice S12n of the laravel-layer spec. Two parts: a structural fix for the builder's startup (46072 of the 46080 bytes AC68 allows on develop, a60c5b1; S12k to S12m each cut builder text to fit a line), and gaps rows 432 to 435 (lock order on PostgreSQL, savepoints and plans on PostgreSQL, per-engine runs in a package without scripts, orphaned runs after stopping a background `ddev exec`). New requirements R65 to R68 with AC125 to AC133 (PRD, decisions log 2026-11-30). Every choice below is the orchestrator's, pending Michael.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes rows 432 to 435 in `skills-gaps.md` with the commit that fixed them (status cell edited in place, the file never rewritten).

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_builder_on_demand_procedures.py'
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_lock_order_savepoints_and_engine_sidecars.py'
python3 -m unittest discover -s tests/gate -p 'test_builder_startup_headroom.py'
ddev exec vendor/bin/pest tests/Profile/RunnerOrphanedRunsTest.php tests/Profile/RunnerHostLoopAndLarastanCacheTest.php tests/Profile/RunnerPathListTest.php tests/Profile/RunnerQuotingTest.php
sh scripts/check.sh
ddev exec vendor/bin/pest
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

plus the nine amended files of section 3. Run the last command last, on a committed tree with no edit during the run (`test_benchmark` compares the checkout before and after), and with no scratch worktree inside the checkout.

## 1. Triage: one decision per row

| Row | Decision | Where the rule lives | Builder bytes |
|---|---|---|---|
| 432 | Pack change: a pitfall bullet extending Pitfall 7 (burn then insert); concurrency.md's "lock in the same order" sentence stays | suggested `single-use-and-counters.md` (R66, AC128) | 0 |
| 433 | Pack change: two pitfall bullets, a new pitfall | suggested `transactions.md` Pitfall 5 (R66, AC129, AC130) | 0 |
| 434 | Pack change, half: an environments Pitfall 8 bullet (the recipe) and an orchestrator brief line. The setup half (sidecars and `test:<engine>` scripts written from a profile engine list) is not taken: a setup feature, pending Michael. The source package's own scripts are that package's work | environments.md (R67, AC131); gated-build `references/orchestrator.md`, a `## Briefs` section (R67, AC132) | 0 |
| 435 | Pack change in the setup: one runner guideline line, DDEV only (a host project has no `ddev exec`) | `RunnerGuidelinePlanner` (R68, AC133) | 0 |

The guideline reaches the builder too (Boost guidelines load in every session), so row 435 needs no builder line.

## 2. Builder budget (`tests/gate/test_builder_on_demand_procedures.py`, R65)

1. AC125: startup (agent file plus the preloaded laravel-pitfalls SKILL.md, counted by the AC68 gate's own `startup()`) at most 43008 bytes, 6 KB under the budget.
2. AC126: the first builder line containing `builder-procedures.md` names `laravel-gated-build`, `.claude/skills/`, `before`, `loop`, `revert`, `mutation`, `consolidation`, `setup`, and `missing` followed within 60 characters by `stop`.
3. AC127, two cases: the reference exists, its opening (before the first `## `) names `laravel-builder`, and it has level-2 sections starting `Lock-check loop`, `Revert-to-prove`, `Consolidation mode` and `Setup`; and the agent file has no line matching `bash 3.2`, `perl -pi`, `! cmp -s`, `view:clear`, `assertion count` or `claude-skills:setup --yes` (moved, never copied).

### The byte plan (the probe's)

| Moves (verbatim) | From the builder | Bytes |
|---|---|---|
| Setup workflows, Setup-owned files, Taking a file over | Environment bullets | 642 |
| The union-loop exception and the macOS bash 3.2 line | Locked flow step 6 | 654 |
| The 12 bullets after "During the proof" | Revert-to-prove | 2183 |
| Assertion count to compared bodies (5 bullets) | Consolidation mode | 564 |

Added to the builder: the pointer bullet `- **On demand.** Before a lock-check loop, a revert-to-prove or mutation script, a consolidation brief, or a setup change or setup-owned file, read `references/builder-procedures.md` of `laravel-gated-build` (in `.claude/skills/`; a page, not a run of the skill); missing: stop and report it.`, a one-line union exception that points at the reference, and one short pointer line each in Revert-to-prove and Consolidation mode. Probe startup: 36151 + 6431 = 42582 (426 bytes under AC125, 3490 freed). The intro and brief bullet of Consolidation mode, "Revert-to-prove does not apply", the five Revert-to-prove steps and the "During the proof" paragraph stay in the agent file: every slice needs them.

Why `laravel-gated-build`: Boost ships it with the other skills and nothing preloads it, so the page costs no startup; `as-builder.md` already is a builder-read page there. A `laravel-pitfalls` reference would be swept by the many first-match pitfall gates and needs a Gap line and source rows. SKILL.md's body has 13 bytes free, so it does not name the page; the builder's pointer does. A page under `agents/` would ship only with the plugin and could be loaded as an agent.

## 3. Amendments: the gates that pinned the moved rules

`tests/gate/builder_procedures.py` (new) gives `builder_rules()` (the agent file, then the reference) and `builder_rules_section(heading)` (the agent file's section, then the reference's section with that heading prefix). Each amended case keeps its patterns, labels and assertions; only its text source widens from the agent file to the agent file plus its on-demand reference, which is the intent the case always had (the builder's rules carry the rule). Proven by removing the lines in a worktree: exactly these 26 cases went red, and all are green again with the amendment.

| File | Cases | Change |
|---|---|---|
| test_agent_field_learnings.py | BuilderRules (second guard), BuilderMutateScript | `text()` and the Revert-to-prove body read the union |
| test_builder_revert_checks_and_stale_locked_tests.py | RevertCheckedAgainstTheCopies | Revert-to-prove body |
| test_builder_contradicting_gates_and_bash_lock_loops.py | Bash32LockLoop | union |
| test_builder_consolidation_and_proofs.py | four ConsolidationMode cases, two MutationProofs cases | `consolidation()` and two Revert-to-prove bodies |
| test_builder_mutation_script_matches_and_test_lists.py | AC98, AC99 | `revert_to_prove()` |
| test_builder_reviewer_middleware_and_ac_coverage.py | GlobalMiddlewareInRevertToProve | Revert-to-prove body |
| test_lock_loops_and_builder_handoffs.py | builder union loop, CompiledViews | union; Revert-to-prove body |
| test_s9c_builder.py | two setup-owned cases, nine RevertToProve cases | union; `rtp()` |
| test_s9d1_agents.py | BuilderWorkflowsAfterASetupChange | union |

Every amended file is green on develop and on the probe: the amendment never needs the move, and never lets a rule vanish from both files. The evals' facts (`evals/behavior-sets/agents.json`) pin only builder text that stays (`Revert-to-prove:`, `would still pass with the fix reverted`).

## 4. Pitfalls and the orchestrator line (`tests/gate/test_pitfalls_lock_order_savepoints_and_engine_sidecars.py`, R66, R67)

1. AC128 (row 432): the first pitfall line (references in file order) with `ORDER BY id` (or `the primary key`) and `FOR UPDATE`; also `IN (`, `PostgreSQL`, `heap`/`scan order`, `40P01`, `every`/`each`/`all` (multi-row) burn(s)/update(s) then `same`/`one` ... `order`, and `gate`/`racer`/`test` ... `PostgreSQL`. Gap line; source row 432.
2. AC129 (row 433): the first pitfall line with `savepoint` and `transactionLevel()`; also `PostgreSQL`, `max_locks_per_transaction` or `out of shared memory`, `directly`, `caller`. Source row 433.
3. AC130 (row 433): the first pitfall line with `UNION ALL` and `OR`; also `IN`, `statistics`, `index`, `equalit...`, `PostgreSQL`, `time`. Source row 433.
4. AC131 (row 434): the first pitfall line with `throwaway`, `container`/`sidecar` and `per-engine`; also `network`, `git-ignored`, `relative`, `<server`, `force...`, `DB_HOST`, `table(s)`. Source row 434.
5. AC132 (row 434): the first line over gated-build SKILL.md, then `references/*.md` in name order without `as-builder.md` and `builder-procedures.md`, with `brief` and `per-engine`; in a reference SKILL.md names; also `composer.json`, `script(s)`, `never`, `command`.

Red on develop: `no laravel-pitfalls reference has a paragraph or bullet that states: ...` (AC128 to AC131); `no line of laravel-gated-build (SKILL.md or an orchestrator reference it names) states: ...` (AC132).

## 5. Runner guideline (`tests/Profile/RunnerOrphanedRunsTest.php`, R68)

AC133 (row 435): for the `app` and `package` fixtures on DDEV, after `claude-skills:setup --yes`, exactly one line of `.ai/guidelines/claude-skills-runner.md` matches `orphan`; it contains `ddev exec "ps -eo pid,args"`, `background`, `stop...`, `pest`, `kill` and `next run`. Red on develop: `Failed asserting that actual size 0 matches expected size 1.` for both cases.

## 6. Constraints

- Every existing locked pin stays green; the only amendments are section 3's.
- gated-build first-match gates: AC123 and AC124 (S12m) read the first line over SKILL.md and every reference but `as-builder.md` with `checkout` plus `resum...`, and `sibling` plus `consumer`; `builder-procedures.md` sorts first and must carry neither pair (it fails their "SKILL.md names the reference" assertion otherwise). The moved text has neither.
- The AC132 line goes in `orchestrator.md` (SKILL.md names it); it must not pair `checkout` with `resum...` or `sibling` with `consumer`.
- Pitfall first-match pins: row 119's pin and the S12m AC113/AC114 lines are unaffected by the probe; `single-use-and-counters.md` Pitfall 7 lines first-match on `1213`, `gap lock`, `MAX(id)`: the AC128 line uses none. `environments.md` Pitfall 8 pins (`test_pitfalls_phpunit_server_pins_and_engine_runs.py`, `test_pitfalls_engine_config_drift_and_racer_env.py`) stay green with the probe's bullet placed after the drift bullet.
- Runner guideline: `RunnerPathListTest.php` (R57) and `RunnerQuotingTest.php` count lines with a path-list phrase and `variable`, and with `metacharacter`/`pipe` and a double-quoted phrase; the AC133 line carries neither pair. No new Pest description names PHPStan (`test_s3.py` filters on it).
- Sources: each new pitfall's section in the git-ignored `internal-docs/pitfall-sources.md` cites its row (432, 433, 434). Shipped text: no private project or package name, generic examples, no em dashes; the symbol check resolves every Illuminate symbol named.
- The builder adds no other text: AC125 has 426 bytes of room on the probe, which belong to later slices.

## 7. Open (orchestrator defaults, pending Michael)

1. The reference is `laravel-gated-build/references/builder-procedures.md`, named by the builder only.
2. The 43008 target (6 KB under the budget, 3 KB more than AC68): the probe frees 3490 bytes, leaving 426.
3. The moved sections are the four of section 2; the five Revert-to-prove steps and the Consolidation intro stay.
4. Amendments widen the text source (agent file plus reference) instead of pointing at the reference alone, so they stay green on develop and no rule can vanish from both.
5. Row 434's setup half (DDEV sidecars and per-engine scripts from a profile engine list) is not in this slice; it is a setup feature and needs a ruling.
6. Row 435 is DDEV only; a host project gets no orphan line.

## 8. Proofs

- Red on develop (a60c5b1) with the gate files in place: 9 Python cases (AC125 to AC132; AC127 two cases) and 2 Pest cases (AC133), each on its own leading assertion, never an import or a missing file: AC125 `46072 not less than or equal to 43008`; AC126 `agents/laravel-builder.md never names builder-procedures.md`; AC127 `... builder-procedures.md is missing` and `Lists differ: ['the macOS bash 3.2 lock loop', ...] != []`; AC128 to AC132 as in section 4; AC133 as in section 5. The nine amended files: green on develop.
- Passable, proven in a scratch worktree of the branch inside the project mount (`git worktree add --detach internal-docs/s12n-wt`, git-ignored, removed afterwards) with the git-ignored `pitfall-sources.md`, `deny-list.txt` and `spikes/` copied in and `vendor/` cloned: the probe builder and reference of section 2, the sample pitfall lines, the orchestrator `## Briefs` line, the runner guideline line and a source row per item. Results: both new Python gate files, AC68 to AC70, the nine amended files, the gated-build gates (AC108, AC121 to AC124, test_gated_build_skill) green; the four runner Pest files 11 passed; `sh scripts/check.sh` all gates passed; the full gate suite in the worktree (`env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate`, no edit during the run) 1189 run, 4 failures, 3 skipped, all four from the worktree itself as in S12j to S12m (test_runnable_install_blocks, test_s6b, test_s7_round2, test_s9b_ddev). The worktree was removed before the checkout's project-wide runs.
- Format: none for Python (no Python formatter in this repo); PHPStan's `paths` cover `src` only.

## 9. Gate commits

One commit per file, subjects `test(gate): S12n <path>`: b5d9fe2 (tests/gate/builder_procedures.py), 79c6b1b (tests/gate/test_builder_on_demand_procedures.py), 696e182 (tests/gate/test_pitfalls_lock_order_savepoints_and_engine_sidecars.py), ce8733b (tests/Profile/RunnerOrphanedRunsTest.php), 71cd9e8 (tests/gate/test_agent_field_learnings.py), ac632b7 (tests/gate/test_builder_consolidation_and_proofs.py), 661105c (tests/gate/test_builder_contradicting_gates_and_bash_lock_loops.py), d1e2d80 (tests/gate/test_builder_mutation_script_matches_and_test_lists.py), 412a2b6 (tests/gate/test_builder_revert_checks_and_stale_locked_tests.py), 1096a75 (tests/gate/test_builder_reviewer_middleware_and_ac_coverage.py), ec7bea5 (tests/gate/test_lock_loops_and_builder_handoffs.py), 8f9e7a6 (tests/gate/test_s9c_builder.py), 169371d (tests/gate/test_s9d1_agents.py)
, then this contract. b5d9fe2 to 169371d after the helper are four new gate files and nine amendments (section 3). The lock check may run as one loop over these commits and paths (tests/S12c/CONTRACT.md section 3.1).
