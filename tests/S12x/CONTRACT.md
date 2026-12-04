# Gate contract: gate-writer static checks and whole-table scope, post-write events, delete events, changelog register, literal lock paths

Slice S12x of the laravel-layer spec. R112 to R117 (AC217 to AC222), from gaps rows 563, 565 to 569.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer.

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_static_checks_and_whole_table_scope.py'
python3 -m unittest discover -s tests/gate -p 'test_post_write_events_deferred_to_commit_and_new_branches_tested.py'
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_delete_events.py'
python3 -m unittest discover -s tests/gate -p 'test_core_changelog_unreleased_in_the_projects_own_register.py'
python3 -m unittest discover -s tests/gate -p 'test_reviewers_lock_form_names_each_gate_path_literally.py'
ddev exec vendor/bin/pest
sh scripts/check.sh
python3 scripts/agent_budget.py
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run. Each text rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words; the wording around them is the builder's. All matching is case-insensitive.

## API sketch (the names this gate locks)

- None. No new class, command, option, config key or profile key. Only text in agent files, one guideline and the pitfalls change.
- Where the text lands: R112 and R113 in `agents/laravel-gate-writer.md`; R114 in `agents/laravel-builder.md` or its on-demand reference `resources/boost/skills/laravel-gated-build/references/builder-procedures.md` (the gate reads both, as the other builder gates do), in `agents/laravel-reviewer.md` and in `agents/laravel-reviewer-deep.md`; R115 in any `resources/boost/skills/laravel-pitfalls/references/*.md`; R116 in the `## Project files` section of `resources/boost/guidelines/core.blade.php`; R117 in both reviewer files.

## 1. Tests, criteria and red reasons

Each row lists the words ONE line must hold together (regular expressions, `\b` omitted here).

### `tests/gate/test_gate_writer_static_checks_and_whole_table_scope.py` (R112 AC217, R113 AC218), 6 tests

| Test | A line of `agents/laravel-gate-writer.md` holds | Red reason today |
|---|---|---|
| `test_phpstan_and_pint_run_on_every_gate_file_before_the_commit` | `phpstan`, `pint`, `every gate file` (or `each`), `before`, `commit` | no single paragraph or bullet states it |
| `test_both_results_go_in_the_report` | `phpstan`, `pint`, `report` (or `hand-back`), `result` | same |
| `test_a_gate_file_that_fails_either_check_is_not_committed` | `phpstan`, `pint`, `fail*`, `not commit*` (or `never`, `n't`) | same |
| `test_the_dependencys_write_path_is_read_before_a_whole_table_comparison_is_pinned` | `whole-table` (or `whole table`, `entire table`), `write path`, `dependenc*`, `read*`, `before` | same |
| `test_the_comparison_is_scoped_to_rows_that_carry_data` | `whole-table`, `scope*`, `rows`, `carry` (or `carries`, `carrying`), `data` | same |
| `test_rows_a_dependency_writes_anonymously_never_make_a_gate_unpassable` | `anonymous*` or `decoy*`, `dependenc*`, `whole-table` | same |

### `tests/gate/test_post_write_events_deferred_to_commit_and_new_branches_tested.py` (R114, AC219), 7 tests

The deferral line holds `afterCommit` (or `after_commit`), `rollback`, `transaction`, `event` or `side effect`, `write`. The new-branch line holds `fix round` (or `fix-round`), `throw*` or `refus*`, `branch*`, `own test` (or `its own test`, `test of its own`).

| Test | Reads | Red reason today |
|---|---|---|
| `test_the_builder_defers_a_post_write_event_to_the_commit_and_proves_it_with_a_rollback_test` | builder agent file plus `builder-procedures.md` | no single paragraph or bullet states it |
| `test_the_reviewer_checks_a_post_write_event_is_deferred_to_the_commit_with_a_rollback_test` | `agents/laravel-reviewer.md` | same |
| `test_the_deep_reviewer_checks_a_post_write_event_is_deferred_to_the_commit_with_a_rollback_test` | `agents/laravel-reviewer-deep.md` | same |
| `test_the_builder_gives_a_new_throw_or_refusal_branch_of_a_fix_round_its_own_test` | builder agent file plus reference | same |
| `test_the_reviewer_flags_a_new_throw_or_refusal_branch_of_a_fix_round_without_its_own_test` | `agents/laravel-reviewer.md` | same |
| `test_the_deep_reviewer_flags_a_new_throw_or_refusal_branch_of_a_fix_round_without_its_own_test` | `agents/laravel-reviewer-deep.md` | same |
| `test_the_budget_check_passes_for_every_agent` | runs `scripts/agent_budget.py` | green by design: exits 0 today; red when the new lines push an agent over its budget (mutation: grow a reviewer past 48 KB) |

### `tests/gate/test_pitfalls_delete_events.py` (R115, AC220), 4 tests

Each line is in a `laravel-pitfalls` reference. A reference that carries one keeps its `Gap:` line (R1). Where `internal-docs/pitfall-sources.md` exists, that reference's `## <reference stem>` section holds a line citing `skills-gaps row 569` (R2); a new reference file needs its own `## <stem>` section there (the file is git-ignored; the builder edits it in its checkout, the gate skips that half where the file is absent).

| Test | A line holds | Red reason today |
|---|---|---|
| `test_a_force_delete_without_soft_deletes_fires_deleted_only` | `forceDelete` (or `force delete`), `without ... SoftDeletes`, `deleted`, `only` | no laravel-pitfalls reference has a paragraph or bullet that states it |
| `test_a_soft_deletes_force_delete_fires_deleted_and_force_deleted` | `forceDelete` (or `force delete`), `SoftDeletes`, `forceDeleted`, `deleted` | same |
| `test_query_builder_deletes_quiet_deletes_without_events_and_cascades_fire_none` | `query builder` (or `query-builder`), `deleteQuietly`, `withoutEvents`, `cascade*`, `none` (or `no events`, `neither`) | same |
| `test_the_docs_of_a_listener_driven_feature_name_the_deletes_it_does_not_see` | `docs` (or `documentation`), `listener*`, `deletes`, `not see` (or `never see*`, `cannot see`, `misses`, `does not catch`, `does not hear`) | same |

The first two rows may be met by one line when it holds all of both sets of words.

### `tests/gate/test_core_changelog_unreleased_in_the_projects_own_register.py` (R116, AC221), 2 tests

| Test | Pins | Red reason today |
|---|---|---|
| `test_the_project_files_rule_names_the_unreleased_section_in_the_projects_own_register` | a line of the `## Project files` section holds `changelog`, `unreleased`, `section`, `register`, and `own` (or `already`, `existing`) | no single paragraph or bullet states it |
| `test_the_core_guideline_no_longer_hardcodes_the_unreleased_heading` | `core.blade.php` holds no `## [Unreleased]` anywhere | `core.blade.php still hardcodes the ## [Unreleased] heading` |

### `tests/gate/test_reviewers_lock_form_names_each_gate_path_literally.py` (R117, AC222), 4 tests (one per reviewer file and rule)

| Test | A line holds | Red reason today |
|---|---|---|
| `test_the_reviewer_names_each_gate_path_literally` and `test_the_deep_reviewer_names_each_gate_path_literally` | `each gate path` (or `every`, `gate file`), `literal` (or `literally`), `name*`, `written`, `write` or `list*` | no single paragraph or bullet states it |
| `test_the_reviewer_forbids_a_directory_pathspec` and `test_the_deep_reviewer_forbids_a_directory_pathspec` | `directory` (or `directories`), `pathspec`, `gate`, `never` (or `forbid*`, `not`, `no`) | same |

## 2. Constraints from locked tests

1. **Reviewer lock-check lines.** Locked tests pin the reviewers' existing lock-check text (the literal pathspec `:(literal)<path>`, `runs under bash, never zsh`, the exit codes, the fenced `while read` loop of the portable-loop gate). The new lines are added beside them; amending a locked line is a ruling for the owner, not this gate.
2. **Builder startup.** `tests/gate/test_builder_on_demand_procedures.py` keeps the builder startup at most 43008 bytes and `tests/gate/test_builder_startup_headroom.py` keeps it 3 KB under 48 KB. The R114 lines belong in the on-demand reference unless they fit under those caps; the gate reads both files.
3. **Startup headroom of the other agents.** The gate writer and both reviewers keep 1 KB under their budget; `python3 scripts/agent_budget.py` stays green (AC219).
4. **Gate writer wording.** Locked tests pin the existing passability, probe and `Format:` lines of the gate writer; the R112 and R113 rules are new lines beside them, and the `Format:` hand-back line may grow a PHPStan result.
5. **Neutral names.** The new lines name no field-test project or consumer (`tests/gate/test_skill_content_hygiene.py`).
6. **CHANGELOG.** `tests/gate/test_s9b_project_files.py` pins the pack's own `## [Unreleased]` heading in `CHANGELOG.md`: the pack's CHANGELOG keeps it; only the core guideline stops hardcoding it. Each change gets its entry there in the pack's register (`skillpack-changelog`).

## 3. Open

- Contract path: the plan names `tests/S12x/CONTRACT.md`, so the contract sits there as in earlier rounds; the test files carry feature names and no slice id.
- The CHANGELOG entry (a layer of the slice) has no acceptance criterion and no test; it is for the reviewer.
- `agents/laravel-builder.md` (its Project files section) and `agents/laravel-planner.md` still say `## [Unreleased]` or `Unreleased` in their own lines. R116 and AC221 name only the core guideline; the gate does not pin the builder's and planner's wording. The owner may want the same fix there.
- AC219 reads "the builder file" as the builder's rules: `agents/laravel-builder.md` plus its on-demand reference (the helper every builder gate has used since the reference exists).
- Text gates of this kind can only check that a line carries the operative words; whether the words say the right thing is for the reviewer.
