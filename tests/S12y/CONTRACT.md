# Gate contract: builder room, probe directory and resume path, headless run end, after-commit fakes, cascade layer order, axe runner recipe

Slice S12y of the laravel-layer spec. R118 to R123 (AC223 to AC228), from gaps rows 570 to 578.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer.

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_builder_room_and_moved_procedures.py'
python3 -m unittest discover -s tests/gate -p 'test_probe_directory_leftover_check_and_resume_path.py'
python3 -m unittest discover -s tests/gate -p 'test_headless_run_ends_at_process_exit.py'
python3 -m unittest discover -s tests/gate -p 'test_event_fake_honours_after_commit_and_other_fakes_ignore_it.py'
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_cascade_layer_order.py'
python3 -m unittest discover -s tests/gate -p 'test_front_end_axe_runner_recipe_and_deferred_queue.py'
ddev exec vendor/bin/pest
sh scripts/check.sh
python3 scripts/agent_budget.py
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run. Each text rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words; the wording around them is the builder's. All matching is case-insensitive.

## API sketch (the names this gate locks)

- No new class, command, option, config key or profile key. Only text in agent files, the gated-build skill, the pitfalls and the front-end testing reference change.
- Gate support files: `tests/gate/gated_build_docs.py` (reads the gated-build docs) and `tests/gate/builder_rules_snapshot.txt` (a frozen copy of the builder file before the slice, for the no-rule-dropped check). Both are locked with the gate.
- Where the text lands:
  - R118: one more procedure section moves from `agents/laravel-builder.md` to `resources/boost/skills/laravel-gated-build/references/builder-procedures.md`. Which section moves, and its heading, are the builder's.
  - R119: the probe rules in `agents/laravel-gate-writer.md`; the leftover check in the builder's rules (`agents/laravel-builder.md` or its on-demand reference, the gate reads both); the resume path in the gated-build docs (every Markdown file of `resources/boost/skills/laravel-gated-build/`, or `docs/outside-builders.md`).
  - R120: the same gated-build docs.
  - R121: `resources/boost/skills/laravel-pitfalls/references/testing.md` and `agents/laravel-gate-writer.md`.
  - R122: any `resources/boost/skills/laravel-pitfalls/references/*.md` (a new reference file is allowed).
  - R123: `resources/boost/skills/laravel-gated-build/references/front-end-testing.md`.

## 1. Tests, criteria and red reasons

Each row lists the words ONE line must hold together (regular expressions, `\b` omitted here). Counts: 6 gate files, 22 tests.

### `tests/gate/test_builder_room_and_moved_procedures.py` (R118, AC223), 5 tests

"Its cap" is the builder's startup cap of 43008 bytes (48 KB less 6 KB), as in the earlier room gate (`tests/gate/test_builder_startup_room_and_edit_rules.py`): at least 2 KB under it is a startup of at most 40960 bytes. The builder stands at 40821 today, 139 bytes under that line, so the new builder lines (R119) only fit once a section moves. Against the plain 48 KB budget the builder is already 6 KB under, so that reading would gate nothing.

| Test | Red reason today |
|---|---|
| `test_a_procedure_section_left_the_builder_file_for_the_reference` | `0 not greater than or equal to 1024`: no rule line of the pre-slice builder file is gone from `agents/laravel-builder.md` |
| `test_the_reference_grew_by_the_moved_section` | `11149 not greater than or equal to 12173`: `builder-procedures.md` did not grow by at least 1 KB |
| `test_no_builder_rule_was_dropped_by_the_move` | green by design: every rule line is still carried; red when a rule line is in neither file (mutation: delete a section from the builder file without adding it to the reference) |
| `test_the_builder_startup_stays_at_least_2_kb_under_its_cap` | green by design: the startup is 40821 of at most 40960; red when the slice's new builder lines push it over (mutation: add the leftover-probe line without moving a section) |
| `test_the_budget_check_passes_for_every_agent` | green by design: `scripts/agent_budget.py` exits 0; red when new lines push an agent over its budget |

No rule was dropped is read against `tests/gate/builder_rules_snapshot.txt`: every line of 40 characters or more of it must have at least 80 percent of its words in one line of the builder file or of `builder-procedures.md`. A verbatim move, or a move with a few words changed, passes. The pointer line that `tests/gate/test_builder_on_demand_procedures.py` pins keeps its triggers; a new trigger for the moved section is the builder's.

### `tests/gate/test_probe_directory_leftover_check_and_resume_path.py` (R119, AC224), 5 tests

| Test | A line holds | Red reason today |
|---|---|---|
| `test_the_probe_goes_in_the_gate_probe_directory_inside_the_project_never_under_tmp` | `internal-docs/.gate-probe`, `/tmp`, `never`, `probe`, `git-ignored` (or `ignored path`, `ignored directory`) (gate writer) | no single paragraph or bullet states it |
| `test_the_probe_directory_is_removed_before_the_hand_back` | `remov*`, `probe`, `before`, `hand-back`, `.gate-probe` (or `probe directory`) (gate writer) | same |
| `test_the_builder_checks_for_a_leftover_probe_at_hand_back` | `leftover`, `probe`, `hand-back`, `.gate-probe` (or `probe directory`), `check*` (builder file plus reference) | same |
| `test_a_committed_gate_with_a_stopped_gate_writer_resumes_without_a_new_gate_writer` | `resum*`, `gate committed` (or `committed gate`), `gate writer`, `stopped`, and `no` (or `never`, `not`, `without`) before `new gate writer` (gated-build docs) | same |
| `test_every_gate_file_is_read_before_the_resume` | `resum*`, `read*` before `every gate file` (or `each`, `all`), `first` or `before`, `gate writer` (gated-build docs) | same |

### `tests/gate/test_headless_run_ends_at_process_exit.py` (R120, AC225), 1 test

| Test | A line of the gated-build docs holds | Red reason today |
|---|---|---|
| `test_a_headless_run_is_finished_only_when_its_process_exits_never_at_its_first_result_event` | `headless`, `process` near `exit*`, `result` event, `first`, `only` (or `never`, `not`) | no single paragraph or bullet states it |

### `tests/gate/test_event_fake_honours_after_commit_and_other_fakes_ignore_it.py` (R121, AC226), 2 tests

Each line holds `Event::fake`, `ShouldDispatchAfterCommit`, `honour*`, `Queue`, `Bus`, `Mail`, `Notification`, `ignore*`, `afterCommit`, `rollback`, `never`. `testing.md` keeps its Gap line (R1), and where `internal-docs/pitfall-sources.md` exists, its `## testing` section holds a line citing `skills-gaps row 571` (R2; the file is git-ignored, the builder edits it in its checkout, the gate skips that half where it is absent).

| Test | Reads | Red reason today |
|---|---|---|
| `test_the_testing_notes_say_event_fake_honours_after_commit_and_the_other_fakes_ignore_it` | `laravel-pitfalls/references/testing.md` | no paragraph or bullet states it |
| `test_the_gate_writer_says_event_fake_honours_after_commit_and_the_other_fakes_ignore_it` | `agents/laravel-gate-writer.md` | same |

### `tests/gate/test_pitfalls_cascade_layer_order.py` (R122, AC227), 4 tests

Each line is in a `laravel-pitfalls` reference. A reference that carries one keeps its `Gap:` line (R1). Where `internal-docs/pitfall-sources.md` exists, that reference's `## <reference stem>` section holds a line citing `skills-gaps row 574` (R2); a new reference file needs its own `## <stem>` section there and a link from the pitfalls `SKILL.md` index (`tests/gate/test_skill_content_hygiene.py`).

| Test | A line holds | Red reason today |
|---|---|---|
| `test_a_package_style_in_a_cascade_layer_loses_to_unlayered_app_css` | `cascade layer` (or `@layer`), `unlayered`, `package`, `loses` (or `lose to`, `beaten`) | no laravel-pitfalls reference has a paragraph or bullet that states it |
| `test_a_package_layer_printed_later_beats_an_apps_layered_css_in_tailwind_v4` | `layer`, `Tailwind`, `v4`, `layered`, `package`, `later`, `beats` (or `wins`, `overrides`) | same |
| `test_the_app_declares_the_layer_order_first_so_the_print_order_stops_deciding` | `declar*`, `layer order` (or `order of the layers`), `first`, `@layer` | same |
| `test_the_docs_claim_says_which_of_the_two_outcomes_applies` | `docs` (or `documentation`, `readme`, `claim`), `layer`, `says` (or `states`, `names`), `which`, `package` | same |

### `tests/gate/test_front_end_axe_runner_recipe_and_deferred_queue.py` (R123, AC228), 5 tests

Each line is in `resources/boost/skills/laravel-gated-build/references/front-end-testing.md`.

| Test | A line holds | Red reason today |
|---|---|---|
| `test_an_axe_run_in_a_browser_on_ddev_is_named` | `axe`, `browser`, `DDEV` | no single paragraph or bullet states it |
| `test_chromium_comes_through_webimage_extra_packages_in_a_ddev_config_file_with_one_restart` | `chromium`, `webimage_extra_packages`, `.ddev/config.<...>yaml`, `restart` | same |
| `test_testbench_pages_are_served_by_php_dash_s_with_a_throwaway_sqlite` | `Testbench`, `php -S`, `sqlite`, `throwaway` | same |
| `test_the_focus_check_mutation_sets_outline_none` | `focus`, `mutat*`, `outline: none` | same |
| `test_a_harness_that_serves_real_requests_uses_the_deferred_queue_when_a_dependency_refuses_sync` | `deferred`, `queue`, `sync`, `refuse*` (or `reject*`), `dependenc*`, `real request*` (or `serves requests`) | same |

## 2. Constraints from locked tests

1. **Builder startup.** `tests/gate/test_builder_on_demand_procedures.py` keeps the startup at most 43008 bytes, `tests/gate/test_builder_startup_room_and_edit_rules.py` at most 40960, and `tests/gate/test_builder_startup_headroom.py` 3 KB under 48 KB. The builder stands 139 bytes under 40960 today, so the leftover-probe line (R119) must come with the moved section (R118).
2. **Moved builder rules.** Many locked gates read rules in `agents/laravel-builder.md` alone (not the agent file plus the reference). Before moving a section, grep `tests/gate/` for the strings and headings it holds; a section some gate reads only in the agent file stays, or its pointer keeps the words that gate pins. The pointer line pinned by `test_builder_on_demand_procedures.py` keeps every trigger it has.
3. **Gate writer wording.** Locked tests pin the existing passability, probe, throwaway-copy and `Format:` lines of the gate writer; the R119 and R121 lines are new lines beside them. The gate writer keeps 1 KB under its budget (`tests/gate/test_builder_startup_headroom.py`).
4. **Neutral names.** The new lines name no field-test project or consumer (`tests/gate/test_skill_content_hygiene.py`).
5. **Pitfalls checks.** A pitfall line is placed in a reference with a `Gap:` line; a new reference is linked from the pitfalls `SKILL.md` index and passes `scripts/check_pitfalls.py`.
6. **CHANGELOG.** `tests/gate/test_s9b_project_files.py` pins the pack's own `## [Unreleased]` heading in `CHANGELOG.md`. Each change gets its entry there in the pack's register (`skillpack-changelog`).

## 3. Open

- Contract path: the plan names `tests/S12y/CONTRACT.md`, so the contract sits there as in earlier rounds; the test files carry feature names and no slice id.
- "Its cap" for R118 and AC223 reads as the earlier room gate read it (43008 bytes, so 40960 bytes of startup). The builder is 139 bytes under that line today, so `test_the_builder_startup_stays_at_least_2_kb_under_its_cap` is green by design; the move is pinned by the two red tests above it.
- "The gated-build docs" and "the gated-build orchestration docs" read as every Markdown file of `resources/boost/skills/laravel-gated-build/` (SKILL.md and its references) plus `docs/outside-builders.md`.
- The probe path rule accepts the project's own ignored scratch path in place of `internal-docs/.gate-probe/`, as R119 states, but the rule line must name `internal-docs/.gate-probe`.
- The CHANGELOG entry (a layer of the slice) has no acceptance criterion and no test; it is for the reviewer.
- Text gates of this kind can only check that a line carries the operative words; whether the words say the right thing is for the reviewer.
