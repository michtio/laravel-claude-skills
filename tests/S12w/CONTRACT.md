# Gate contract: builder room, mutation proofs, gate-writer probes, literal-text tests, gate-amendment severity, server twins

Slice S12w of the laravel-layer spec. R106 to R111 (AC211 to AC216), from gaps rows 552 to 562.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer.

Run, from the repo root:

```
ddev exec vendor/bin/pest --group=AC216
python3 -m unittest discover -s tests/gate -p 'test_builder_startup_room_and_edit_rules.py'
python3 -m unittest discover -s tests/gate -p 'test_mutation_runs_show_failed_tests_and_composer_test_form.py'
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_throwaway_probe_and_needle_grep.py'
python3 -m unittest discover -s tests/gate -p 'test_literal_text_assertions_and_missing_lang_keys.py'
python3 -m unittest discover -s tests/gate -p 'test_gate_amendment_severity_and_portable_lock_loop.py'
ddev exec vendor/bin/pest
sh scripts/check.sh
python3 scripts/agent_budget.py
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run. Each text rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words; the wording around them is the builder's.

## API sketch (the names this gate locks)

- No new class, command, option, config key or profile key. The setup keeps writing the PHPUnit pins it writes today.
- Gate-owned shape of the documented lock loop (section 2): a fenced code block in each reviewer's lock check, a complete script, `<gate commit> <path>` pairs on standard input, exit 0 / nonzero naming the path / 2 on no pairs.
- The moved builder section lands in `resources/boost/skills/laravel-gated-build/references/builder-procedures.md` (the file name is fixed by the criterion). Which section moves, and its heading, are the builder's.

## 1. Tests, criteria and red reasons

### `tests/gate/test_builder_startup_room_and_edit_rules.py` (R106, AC211), 5 tests

"Its cap" is the builder's startup cap of 43008 bytes (48 KB less 6 KB, `tests/gate/test_builder_on_demand_procedures.py`), where it stands 14 bytes under today (gaps row 553). The criterion's 2 KB therefore means a startup of at most 40960 bytes; against the plain 48 KB budget the builder is already 6 KB under, so that reading would gate nothing.

| Test | Red reason today |
|---|---|
| `test_the_builder_startup_is_at_least_2_kb_under_its_cap` | `42994 not less than or equal to 40960`: builder startup is 42994 bytes, 14 under its 43008 byte cap |
| `test_a_procedure_section_moved_to_the_on_demand_reference_so_the_reference_grew` | `6378 not greater than or equal to 7402`: builder-procedures.md did not grow by at least 1 KB |
| `test_the_budget_check_passes_for_every_agent` | green by design: `scripts/agent_budget.py` exits 0 today; it turns red when a rule pushes an agent over its budget |
| `test_the_builder_greps_the_locked_gate_tests_for_reflection_pins_before_changing_a_public_signature` | no line of `agents/laravel-builder.md` has `public signature`, `grep`, `locked`, `gate tests`, `reflection`, `pin` and `before` |
| `test_the_builder_anchors_every_text_insert_on_a_line_unique_to_the_target_section` | no line has `anchor`, `insert`, `unique` and `section` |

### `tests/gate/test_mutation_runs_show_failed_tests_and_composer_test_form.py` (R107, AC212), 4 tests

The criterion reads "the builder and reviewer files", so each rule is read in the agent file itself, never in the references of `laravel-gated-build`.

| Test | Red reason today |
|---|---|
| `test_the_builder_requires_the_tests_line_with_failures_for_a_mutation_run` | no line of `agents/laravel-builder.md` has `mutat*` or `revert-to-prove`, `Tests:`, `fail*`, `above 0` (or `more than 0`, `at least one`, `non-zero`), `filter`, and `matches no` or `matching nothing` |
| `test_the_reviewer_requires_the_tests_line_with_failures_for_a_mutation_run` | same words, `agents/laravel-reviewer.md` |
| `test_the_deep_reviewer_requires_the_tests_line_with_failures_for_a_mutation_run` | same words, `agents/laravel-reviewer-deep.md` |
| `test_the_builder_names_the_redirected_composer_test_form_and_reading_the_file` | no line has `ddev exec`, `composer test > <file> 2>&1`, `hides`, `read` and `file` |

### `tests/gate/test_gate_writer_throwaway_probe_and_needle_grep.py` (R108, AC213), 2 tests

| Test | Red reason today |
|---|---|
| `test_passability_is_probed_only_in_a_throwaway_copy_inside_the_project_mount_never_the_shared_tree` | no line of `agents/laravel-gate-writer.md` has `passab*`, `throwaway`, `copy`, `project mount`, `git-ignored` (or `git ignores`), `never` and `shared tree` (or `shared working tree`) |
| `test_the_locked_gate_tests_are_grepped_for_each_needle_before_it_is_pinned_in_an_agent_or_skill_file` | no line has `grep`, `locked`, `gate tests`, `needle`, `before`, `pin*` and `agent` or `skill file` |

### `tests/gate/test_literal_text_assertions_and_missing_lang_keys.py` (R109, AC214), 4 tests

Pitfalls half: `resources/boost/skills/laravel-pitfalls/references/testing.md` only (its Gap line stays; where `internal-docs/pitfall-sources.md` exists, its `## testing (references/testing.md)` section holds a line citing the row, `skills-gaps row 556`; the builder adds it inside the existing section). Checker half: `agents/laravel-review-checker.md`.

| Test | Red reason today |
|---|---|
| `test_the_testing_notes_say_to_assert_the_literal_text_never_text_built_from_the_same_key` | no line of testing.md has `literal`, `translation key`, `never`, `assert*`, `view` and `same` |
| `test_the_testing_notes_say_every_key_a_view_uses_exists_in_the_language_file` | no line has `every key`, `view`, `exists` and `language file` |
| `test_the_checker_flags_a_test_that_builds_its_expected_text_from_the_views_own_key` | same words as the first, `agents/laravel-review-checker.md` |
| `test_the_checker_checks_that_every_key_a_view_uses_exists_in_the_language_file` | same words as the second, `agents/laravel-review-checker.md` |

### `tests/gate/test_gate_amendment_severity_and_portable_lock_loop.py` (R110, AC215), 8 tests

| Test | Red reason today |
|---|---|
| `test_the_reviewer_names_the_severity_of_a_gate_amendment` | no line of `agents/laravel-reviewer.md` has `gate commit`, `amend*`, `locked test`, `conflict` (or `contradict`), `Important`, `decisions log`, `orchestrator` (or `owner`) and `ruled` (or `ruling`) |
| `test_the_deep_reviewer_names_the_severity_of_a_gate_amendment` | same words, `agents/laravel-reviewer-deep.md` |
| `test_the_gated_build_rules_name_the_severity_of_a_gate_amendment` | same words, over the Markdown files of `resources/boost/skills/laravel-gated-build/` (SKILL.md and references) |
| `test_the_gated_build_rules_name_the_portable_loop_form_for_a_union_of_gate_commits` | no line there has `loop`, `while read`, `zsh` and `/bin/bash` (or `bash 3.2`) |
| `TheDocumentedLockLoopRunsUnderZshAndBash.test_untouched_gate_files_exit_zero_in_each_shell` | `agents/laravel-reviewer.md documents no fenced while read lock loop` |
| `...test_a_changed_gate_file_exits_nonzero_and_is_named_in_each_shell` | same |
| `...test_a_change_committed_after_the_gate_commit_exits_nonzero_in_each_shell` | same |
| `...test_reading_no_pairs_exits_two_in_each_shell` | same |

### `tests/Setup/PhpunitServerTwinsTest.php` (R111, AC216), 3 tests (7 cases with the two datasets)

Green by design: 7 of 7 cases. The setup writes the `<server>` twins of `DB_URL`, `DB_CONNECTION` and `DB_DATABASE` today (`PhpunitPlanner::SERVER_TWINS`, locked by the earlier isolation gates), so the criterion holds on develop; the gate pins it so it cannot regress. Mutation line (proved in a scratch worktree with its own `vendor/`): dropping any one of `DB_URL`, `DB_CONNECTION` or `DB_DATABASE` from `SERVER_TWINS` turns all 7 cases red (`no <server> twin for ...`).

| Test | Pins |
|---|---|
| gives every forced database pin a server twin with the same value (dataset: app on mysql under DDEV, app on pgsql from `.env.example`, app on sqlite, package) | each forced `<env>` named `DB_URL`, `DB_CONNECTION`, `DB_DATABASE` has a `<server>` element of the same name and value |
| adds the missing twins to a file an earlier setup wrote with forced pins and only the queue twin | `--check` exits 1 for it, `--yes` adds the twins with the project's own value kept (`shop_test`) |
| changes nothing on a rerun (dataset: app under DDEV, package) | a second `--yes` and `--check` both say `No changes.`, exit 0, and the file is byte-identical |

Not pinned (exclusions): the twins of `APP_ENV`, `CACHE_STORE`, `SESSION_DRIVER` and `BCRYPT_ROUNDS` (see section 2, constraint 7), and a `DB_*` element a project forces itself.

## 2. The documented lock loop (the shape the gate runs)

Each reviewer's lock check (step "Lock check") carries the loop over many gate commits as a fenced code block that holds a `while read` loop. The gate extracts every such block (from both reviewers, and from the gated-build rules when they carry one), writes it to a file and runs it, under `zsh -f` and under `/bin/bash`, in a throwaway git repository with two gate commits (one file each; one path holds a space), from the repository root:

- the block is a complete script: no placeholder, no argument, no environment variable;
- standard input holds one pair per line: `<gate commit> <path>`, the commit, one space, then the rest of the line as the path;
- each path is compared with `git diff --quiet <gate commit> -- ":(literal)<path>"`: the working tree against that gate commit (a change committed after the gate commit differs too);
- exit 0 when every path is unchanged; a nonzero exit, with the changed path in the output (stdout or stderr), when any path changed or was changed by a later commit; exit 2 when the loop read no pairs;
- the form is `while read`, never `for x in $(...)` or a word-split variable (zsh does not split), and uses no associative array (`declare -A` fails on bash 3.2) and no `mapfile`.

zsh traps the block must avoid: a loop variable named `path` (zsh ties the array `path` to `PATH`, so `read -r commit path` clobbers `PATH` and `git` is not found: the loop exits 1 on clean files), and the same for `status`, `argv`, `cdpath`, `fpath`, `manpath`. Name the variable `file`.

On a runner whose `/bin/bash` is bash 5 (Linux CI) the gate runs the block under that bash: only macOS proves 3.2. The gate fails, never skips, when `zsh` or `/bin/bash` is missing from the PATH: the CI job installs zsh (a workflow edit that is not part of this gate).

## 3. Constraints from locked tests

1. **Builder startup.** `tests/gate/test_builder_on_demand_procedures.py` keeps the builder startup at most 43008 bytes and pins the pointer line (`builder-procedures.md`, its triggers, `missing ... stop`); it also fails when the agent file still holds any of `bash 3.2`, `perl -pi`, `! cmp -s`, `view:clear`, `assertion count`, `claude-skills:setup --yes` (the moved rules). `tests/gate/test_builder_startup_headroom.py` keeps the builder 3 KB under 48 KB. The new builder lines and the moved section respect all of them; the moved section's trigger, if it needs one, goes into the existing pointer line.
2. **The builder's host shell rule** (`laravel-builder.md`, the Shell bullet) and the lock-loop text in the reference keep their locked wording (`tests/gate/test_builder_contradicting_gates_and_bash_lock_loops.py`, `tests/gate/test_s9c_builder.py`).
3. **Reviewer lock-check lines.** Locked tests pin the reviewers' existing lock-check text (the literal pathspec, `runs under bash, never zsh`, the exit codes). The new fenced `while read` loop is added beside them; amending a locked line is a ruling for the owner, not this gate.
4. **Gate writer.** `tests/gate/test_gate_writer_briefs_and_proofs.py` and `tests/gate/test_gate_writer_locked_callers_fakes_and_proof_trees.py` pin the existing passability line (`never by editing src/ in the checkout`, `cmp`, `git status`) and the refused-checkout-fallback line. R108 says "only in a throwaway copy"; the new rule is a separate line, and the old fallback line stays until the owner rules on it (this gate does not authorize an amendment).
5. **Startup headroom of the other agents.** Every other agent keeps 1 KB under its budget: the review checker (a 16 KB checker budget, 14630 bytes today with its preloaded pitfalls skill) has about 730 bytes for its two new lines; the gate writer (43182 bytes) about 4.9 KB.
6. **Neutral names.** The new lines name no field-test project (`tests/gate/test_skill_content_hygiene.py`).
7. **Twins other than `DB_*`.** `tests/Profile/S9bTestPinsTest.php` ("writes the same pins as without test_pins for every name it does not list") compares a plain run with a run whose profile overrides `CACHE_STORE`, `<server>` set included, and changes only the `<env>` value it expects: a twin for `CACHE_STORE` (or `SESSION_DRIVER`) would hold `array` in one run and the override in the other, and turn it red. R111 says "every forced isolation pin"; this gate covers the `DB_*` pins the criterion names. Extending the twins to the cache store, the session driver or `APP_ENV` needs an amendment ruling first.

## 4. Open

- "Its cap" in AC211 is read as the 43008 byte startup cap (section 1); the owner confirms or names another number.
- AC216 passes today (see section 1): the rule of gaps row 561 seems to describe an older pack version. The gate keeps it from regressing.
- The documented loop's interface (section 2) is this gate's choice; the criteria only fix that it runs under zsh and bash 3.2 in the `while read` form.
