# Gate contract: field learnings (CI extensions, per-setting gates, session middleware, CSRF pins, builder rules)

Slice S12v of the laravel-layer spec. R101 to R105 (AC206 to AC210), from gaps rows 543 to 550.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer.

Run, from the repo root:

```
ddev exec vendor/bin/pest tests/Profile/CiExtensionsTest.php
python3 -m unittest tests.gate.test_s12v_pitfalls -v
python3 -m unittest tests.gate.test_s12v_agent_rules -v
python3 scripts/agent_budget.py
sh scripts/check.sh
ddev exec vendor/bin/pest
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run. Each text rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words; the wording around them is the builder's.

## API sketch (the names this gate locks)

- Profile key `laravel.ci_extensions`: a list of PHP extension names. The setup writes it into the setup-owned workflow's `shivammathur/setup-php@v2` step as `with.extensions`, the action's own input, a comma separated string (`redis`, or `redis, gd`). The gate splits on commas and trims; the separator spacing and the order of the names are the builder's. No key: the step has no `extensions` line at all.
- No new class, command or option. No other public name is locked.

## 1. Tests, criteria and red reasons

### `tests/Profile/CiExtensionsTest.php` (R101, AC206), 6 Pest tests (8 cases with the two datasets)

| Test | Red reason today |
|---|---|
| lists redis under extensions in the setup-php step when the profile lists redis (dataset: app, package) | `Failed asserting that two arrays are identical`: `[]` where `['redis']` (the step has no `extensions`), both rows |
| lists every extension of the profile, each once, in the setup-php step | `[]` where `['gd', 'redis']` |
| writes no extensions line in the setup-php step when the profile has no ci_extensions (dataset: app, package) | green by design: the workflow has no `extensions` today |
| treats ci_extensions as a known option, not an unknown key | `[]` where `['redis']` (the setup also prints `Ignoring unknown profile key: laravel.ci_extensions`) |
| keeps --check clean with the extensions in place | `[]` where `['redis']` |
| plans the workflow again, not as a hand edit, when the profile adds ci_extensions | the plan output does not match `extensions: redis` (the setup says `No changes.`) |

### `tests/gate/test_s12v_pitfalls.py` (R103, AC208), 2 tests

Both read `resources/boost/skills/laravel-pitfalls/references/sessions.md` only (AC208 names "the sessions entry"); the file keeps its `Gap:` line (R1), and where `internal-docs/pitfall-sources.md` exists its `## sessions (references/sessions.md)` section holds a line citing the row (`skills-gaps row 545`). The builder adds the source line inside the existing section.

| Test | Red reason today |
|---|---|
| `test_the_rule_says_the_alias_protects_only_routes_that_carry_it_and_every_session_route_names_it` | no line has `alias`, `middleware`, `revoked`, `session`, `only`, `route`, `carry`, `consumer` and `name` |
| `test_the_test_calls_the_route_from_a_revoked_session_and_is_red_without_the_middleware` | no line has `test`, `revoked session`, `route`, `middleware`, `red` and `without` |

### `tests/gate/test_s12v_agent_rules.py` (R102, R104, R105; AC207, AC209, AC210), 14 tests

The criteria read "the agent files", so each rule is read in the agent file itself, never in the references of `laravel-gated-build`.

| Test | Red reason today |
|---|---|
| `AGateIsGreenWithASettingAsConfigDatasets.test_the_gate_writer_says_per_setting_gates_are_config_datasets_when_phpunit_forces_the_setting` (AC207) | no line of `agents/laravel-gate-writer.md` has `phpunit.xml`, `forc*`, `dataset`, `config`, `green with` or `per setting` or `per case`, and `env var` or `env` |
| `...test_the_planner_says_per_setting_gates_are_config_datasets_when_phpunit_forces_the_setting` (AC207) | same words, `agents/laravel-planner.md` |
| `...test_the_planners_plan_format_words_such_a_gate_that_way` (AC207) | same words, within the `## Plan format` section of the planner (the pack's plan template, see Open) |
| `EveryStateChangingRouteHasItsCsrfPin.test_the_gate_writer_names_the_per_route_csrf_pin` (AC209) | no line has `CSRF`, `419`, `without a token`, and `per route`, `each ... route` or `state-changing route` |
| `...test_the_gate_writer_switches_the_app_out_of_the_testing_environment_for_that_pin` (AC209, R104) | no line has `CSRF`, `419`, `environment`, `testing` and `switch`, `out of` or `leav*` |
| `...test_the_reviewer_names_the_per_route_csrf_pin` (AC209) | `agents/laravel-reviewer.md`: same words as the gate writer's pin line |
| `...test_the_reviewer_flags_an_unpinned_route` (AC209) | `agents/laravel-reviewer.md`: no line has `CSRF`, `flag*`, `unpinned` or `not pinned` or `no test` or `no pin`, and `route` |
| `...test_the_deep_reviewer_names_the_per_route_csrf_pin` (AC209) | same, `agents/laravel-reviewer-deep.md` |
| `...test_the_deep_reviewer_flags_an_unpinned_route` (AC209) | same, `agents/laravel-reviewer-deep.md` |
| `TheBuilderRules.test_each_guard_the_slice_adds_is_mutated_once_in_revert_to_prove_and_each_red_is_reported` (AC210) | no line of `agents/laravel-builder.md` has `mutat*`, `each guard`, `revert-to-prove`, `red`, `middleware`, `filter`, `event dispatch` and `swapped call` |
| `...test_the_hand_back_test_counts_are_pasted_from_the_last_run_of_the_exact_gate_command` (AC210) | no line has `paste*`, `count`, `hand-back`, `last run`, `exact`, `gate command` |
| `...test_a_testbench_cache_file_miss_on_a_first_larastan_run_is_a_rerun_reported_with_both_runs` (AC210) | no line has `Larastan`, `Testbench`, `cache`, `first`, `rerun` and `both` |
| `...test_host_shell_scripts_keep_to_posix_sh_or_bash_3_2_because_macos_ships_it` (AC210) | no line has `POSIX`, `bash`, `3.2`, `macOS`, `mapfile`, `associative array` and `${var,,}` |
| `...test_the_agent_budget_still_holds_with_the_new_rules` (AC210) | green by design: `python3 scripts/agent_budget.py` exits 0 today; it turns red when the rules push an agent over its budget |

Green by design: 2 of the 22 gate tests (the no-key Pest test, both dataset rows, and the budget test); the other 20 are red. Mutation line for the budget test: any agent file grown past 48 KB of startup bytes makes `scripts/agent_budget.py` exit non-zero.

## 2. Constraints from locked tests

1. **Profile::effective() is pinned.** `tests/Profile/S9bRound3Test.php` pins the exact key list of `Profile::effective()` (`runner` ... `branches`, `ci_composer_auth`) and `tests/Profile/CiComposerAuthTest.php` pins `ci_composer_auth` as its last key. Adding `ci_extensions` to `effective()` (or to `ProfileValidator::OPTIONAL_DEFAULTS`) turns those locked tests red. Read the key outside `effective()` (and keep `OPTIONAL_DEFAULTS` as it is), or ask for an amendment ruling first; this gate does not authorize one. The gate does not pin the settings output line for `ci_extensions`.
2. **Unknown-key notice.** `ProfileValidator::unknownLaravelKeys()` lists `ci_extensions` as unknown today (the setup prints `Ignoring unknown profile key: laravel.ci_extensions`); the gate wants it known.
3. **Startup headroom.** `tests/gate/test_builder_startup_headroom.py` keeps the builder at least 3 KB under 48 KB (it is 6 KB under today) and every other agent at least 1 KB under (the gate writer is 6.4 KB under). The new gate-writer, planner, reviewer and builder lines must fit; a rule that does not may move out of the agent file only where the criterion does not read the agent file (AC207 to AC210 all do).
4. **Existing wording.** `agents/laravel-gate-writer.md` already names `app()->environment()` (the in-process switch); the CSRF pin line is a different line (it needs `CSRF` and `419`).
5. **Neutral names.** The new lines name no field-test project (`tests/gate/test_skill_content_hygiene.py`).
6. **No literal `bash 3.2` in the builder agent file.** `tests/gate/test_builder_on_demand_procedures.py` (`test_the_agent_file_keeps_no_copy_of_a_moved_rule`) fails when any line of `agents/laravel-builder.md` matches `bash 3\.2` (the moved lock-check loop rule). The host shell rule of AC210 therefore says `3.2` and `bash` without that adjacent spelling (for example "bash 3 (macOS ships 3.2)"); the gate's host-shell test requires `POSIX`, `bash`, `3.2` (as a word), `macOS`, `mapfile`, `associative arrays` and `${var,,}` on one line, not the literal `bash 3.2`. Amending the locked test is a ruling for the owner, not this gate.
7. **Docs.** `docs/profile.md` should list `ci_extensions` in its options table, as it does `ci_services`; the gate does not pin it. Tests of other docs (`tests/gate/test_first_install_docs.py`) pin the table rows of `ci_composer_auth` only.

## 3. Open points for the builder and the owner

1. **The plan template.** The spec skill's `plan-template.md` lives outside this pack (the owner's `spec-driven-development` skill). The gate reads the pack's own template, the `## Plan format` section of `agents/laravel-planner.md` (its slice block and the lines around it), as AC207's "plan template". The external template is not gated; if the owner wants it changed, that is a change in that skill's repository.
2. **Invalid values.** The criteria do not say what a non-list or a duplicate name in `ci_extensions` does, so the gate pins no refusal (unlike `ci_services`, which refuses). If the builder adds one, its own test pins it.
3. **Which line carries the CSRF environment switch.** R104 says the test switches the app out of the testing environment; the gate writer's line pins that on its own line (`CSRF`, `419`, `environment`, `testing`, a switch word). One bullet may carry both the pin and the switch.

## 4. Proofs

Passability: the Pest file passed 6 of 6 tests (8 of 8 cases) in the checkout with a throwaway change (a four-line workflow addition in `src/Setup/Planners/WorkflowPlanner.php`, `ci_extensions` made a known key in `ProfileValidator::unknownLaravelKeys()`), reverted and checked with `git status`. The two Python files passed 16 of 16 tests in a throwaway copy of the repo (a temp directory, removed after) with one minimal line per rule appended to each agent file and to `sessions.md`, and a `skills-gaps row 545` line in its `## sessions` source section.
