# Gate contract: field learnings (pitfalls, gate writer, reviewers, orchestrator, agent tools check)

Slice S12u of the laravel-layer spec. R93 to R100 (AC198 to AC205), from gaps rows 478 to 487.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer.

Run, from the repo root:

```
python3 -m unittest tests.gate.test_s12u_pitfalls -v
python3 -m unittest tests.gate.test_s12u_agent_rules -v
python3 -m unittest tests.gate.test_s12u_agent_tools_check -v
python3 scripts/agent_budget.py
sh scripts/check.sh
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run. Each rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words; the wording around them is the builder's.

## 1. Tests, criteria and red reasons

### `tests/gate/test_s12u_pitfalls.py` (R93 to R96, AC198 to AC201), 7 tests

Through the shared `pitfall` helper: the reference that carries the line keeps its `Gap:` line (R1), and where `internal-docs/pitfall-sources.md` exists its section for that reference (`## <stem> (references/<stem>.md)`, the existing heading) holds a line citing the row (`skills-gaps row 479`, or `skills-gaps rows 479, 480 and 481`). Rows: 479 (AC198), 480 and 481 (AC199), 484 (AC200), 485 (AC201). The builder adds the source lines inside the existing sections.

| Test | Red reason today |
|---|---|
| `test_the_dynamodb_generation_line_names_is_numeric_int_or_float_a_letter_prefix_and_a_check_on_read` | no pitfalls line names `DynamoDb`, `generation`, `is_numeric`, `int`, `float`, `letter prefix` and `on read` |
| `test_the_slot_is_marked_settled_only_after_the_lock_is_stored` | no line has `settled` and `after the lock is stored` |
| `test_the_lock_is_stored_with_add_so_one_winner_escalates` | no line has `` `add` ``, `one winner` and `escalat` |
| `test_the_next_refusal_locks_when_the_count_sits_at_the_limit_without_a_lock` | no line has `count ... at the limit` and `without a lock` |
| `test_an_escalation_memory_is_measured_from_the_end_of_the_lockout` | no line has `escalation memory` and `from ... end` |
| `test_the_after_commit_line_names_any_connection_the_own_connection_a_throwing_callback_and_sessions` | no line has `afterCommit`, `connection`, `any connection`, `own connection`, `throw`, `skip`, `session`, `inside the transaction` |
| `test_the_sensitive_parameter_line_names_framework_frames_set_attribute_a_rethrow_and_no_previous` | no line has `SensitiveParameter`, `framework frames`, `setAttribute`, `rethrow` and `previous` |

### `tests/gate/test_s12u_agent_rules.py` (R97 to R99, AC202 to AC204), 10 tests

The gate writer is `agents/laravel-gate-writer.md` plus every reference of `laravel-gated-build` (AC202 allows the agent or the reference it points to). The gate writer's startup budget holds (`python3 scripts/agent_budget.py`).

| Test | Red reason today |
|---|---|
| `TheGateWriterReportsHonestly.test_the_passability_count_equals_the_gates_test_count_per_file` | no line has `passab`, `count`, `equal`, `test count`, `per file` |
| `...test_a_helper_that_expects_a_mail_is_never_used_for_an_address_that_gets_none` | no line has `helper`, `expect`, `mail`, `address` and a negation |
| `...test_an_encrypter_throws_row_is_added_where_a_secret_is_stored` | no line has `encrypter`, `throws`, `row` and `secret` or `privacy` |
| `...test_every_row_lock_the_plan_demands_gets_a_race_test` | no line has `row lock`, `race test`, `every` or `each`, and `plan` |
| `TheReviewersFlagTheTwoGaps.test_the_reviewer_flags_an_unpinned_row_lock` | `agents/laravel-reviewer.md`: no line has `row lock`, `race test`, and `unpinned` or `pinned` |
| `...test_the_reviewer_flags_a_refusal_routed_through_an_existing_answer` | same file: no line has `refusal`, `existing answer`, and `which calls` or `covers` or `applies` |
| `...test_the_deep_reviewer_flags_an_unpinned_row_lock` | same as the first reviewer row, for `agents/laravel-reviewer-deep.md` |
| `...test_the_deep_reviewer_flags_a_refusal_routed_through_an_existing_answer` | same as the second reviewer row, for the deep reviewer |
| `TheOrchestratorRewritesALaneClonesHostnames.test_a_lane_clone_with_a_renamed_project_rewrites_every_service_hostname_in_web_environment` | `references/orchestrator.md` has no line with `lane clone`, `web_environment`, `hostname` and `rewrit` |
| `...test_the_isolation_step_compares_the_hostnames_with_the_clones_project_name` | no line with `isolation`, `compar`, `project name` and `hostname` or `web_environment` |

### `tests/gate/test_s12u_agent_tools_check.py` (R100, AC205), 7 tests

The agent check (`scripts/agent_budget.py --root <tmp>`) runs on a fixture agent written into a temp tree (a debugger that passes the budget check at cap 0, only its `tools:` line varied), never on the real `agents/`.

| Test | Red reason today |
|---|---|
| `test_a_tools_list_of_only_grep_and_glob_fails_naming_the_agent` | exit 0: the check passes `tools: Grep, Glob`; it must exit non-zero with a `FAIL` line naming `laravel-debugger` |
| `test_the_failure_says_the_tools_are_not_registered` | no `FAIL` line (the check passes); the line must say `not registered`, `unregistered`, `dropped` or `no tool` |
| `test_a_block_list_of_only_grep_and_glob_fails_too` | exit 0 (the block-list form of the same list passes) |
| `test_a_list_of_grep_glob_and_todowrite_fails` | exit 0 (row 478 names `TodoWrite` with `Grep` and `Glob` as unregistered on 2.1.332) |
| `test_a_list_that_keeps_read_still_passes` | green by design: `Read, Grep, Glob` has a registered entry |
| `test_a_list_that_keeps_bash_still_passes` | green by design: `Bash, Grep` |
| `TheDocsNameTheSilentDrop.test_the_docs_say_unregistered_tool_entries_are_dropped_silently` | no line of `docs/*.md` or `README.md` has `Grep`, `Glob`, `silent` and `drop`, `ignored` or `removed` |

Green by design: 2 of the 7 here. The other 22 of the 24 gate tests are red.

## 2. Notes and open points for the builder

1. **Which docs (AC205).** The criterion says "the docs name the silent drop". The gate reads `docs/*.md` and `README.md`; the line must name `Grep`, `Glob`, silent and dropped. `CHANGELOG.md` is not read.
2. **How the check knows the version's tool set (R100).** The criterion asks for "at least one entry the running Claude Code version registers"; the gate pins only the two cases that need no version probe: a list made of `Grep`, `Glob` and `TodoWrite` fails, a list with `Read` or `Bash` passes. The registered set may be a constant in `scripts/agent_budget.py` (2.1.332's). The gate pins no failure wording beyond the agent's name and one of `not registered`, `unregistered`, `dropped` or `no tool`.
3. **Real agents.** Every real agent already keeps `Read`; `python3 scripts/agent_budget.py` must stay green on `agents/`. A `scripts/check.sh` self-test row and an `evals/fixtures/` fixture for the new failure are the builder's, like the existing `agent self-test` rows (not pinned here).
4. **Pitfall section placement.** The test accepts the line in any pitfalls reference; the plan's layers name `single-use-and-counters` (R93), `races` (R94), `transactions` (R95) and `pii-logs` (R96). R94's four lines may sit in one bullet or several. The source lines go in the section of the reference that carries the line.
5. **Neutral names.** The new lines name no field-test project (`test_skill_content_hygiene.py`).

## 3. Proofs

Passability: in a throwaway copy of the repo (a temp directory, removed after) a minimal text change per rule and a three-line check in `scripts/agent_budget.py` made all 24 tests of the three files pass: 7 of 7, 10 of 10 and 7 of 7. The pitfall tests also pass the `Gap:` and source-line half once the source lines sit inside the existing `## <stem> (...)` sections (a first attempt that appended new sections after the existing ones failed on the source half, which reads the first matching section).
