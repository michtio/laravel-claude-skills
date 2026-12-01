# Gate contract: front-end testing reference and setup wiring

Slice S12t of the laravel-layer spec. R91 (AC196, amended 2026-12-01: the reference lives at `resources/boost/skills/laravel-gated-build/references/front-end-testing.md`) and R92 (AC197), added 2026-12-01 from a field finding on a first Inertia and Vue build. Approved by Michael on 2026-12-01.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer.

Run, from the repo root:

```
python3 -m unittest tests.gate.test_front_end_testing_reference -v
python3 -m unittest tests.gate.test_front_end_gate_text -v
ddev exec vendor/bin/pest tests/Profile/FrontEndGateWiringTest.php
ddev exec vendor/bin/pest
python3 scripts/agent_budget.py
sh scripts/check.sh
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

The Pest gate is selectable by group too: `ddev exec vendor/bin/pest --group=AC197` (16 tests, with datasets). Run the last command last, on a committed tree with no edit during the run (`test_benchmark` compares the checkout before and after). The project has no formatter (no Pint in `composer.json` or `vendor/bin`), so no format check applies.

## 1. Tests, criteria and red reasons

Python tests carry their R and AC ids in the class docstring (the runner is `unittest`); the Pest tests carry them in `->group('R92', 'AC197')`. Each Python rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words.

### `tests/gate/test_front_end_testing_reference.py` (R91, AC196), 12 tests

| Test | Red reason today |
|---|---|
| `TheReferenceExists.test_the_front_end_testing_reference_is_shipped_with_laravel_gated_build` | `resources/boost/skills/laravel-gated-build/references/front-end-testing.md does not exist` |
| `TheReferenceNamesTheTools.test_it_names_vitest_with_vue_test_utils_for_component_tests` | `no single paragraph or bullet states: component tests are Vitest tests that mount Vue components with @vue/test-utils` (one line names `Vitest`, `@vue/test-utils` and `mount` or `component`) |
| `...test_it_names_the_storybook_vitest_addon` | `no single paragraph or bullet states: the Storybook Vitest addon runs the stories as Vitest tests` (one line with `Storybook`, `Vitest`, `addon`) |
| `...test_it_names_the_accessibility_addon_with_zero_violations_in_light_and_dark` | `no single paragraph or bullet states: the accessibility addon must report 0 violations in light and dark` (one line with `accessibility` or `a11y`, `addon`, `0 violations` or `zero violations`, `light`, `dark`) |
| `TheReferenceGivesAKeyboardTable.test_it_says_each_interactive_component_gets_its_own_keyboard_table` | `no single paragraph or bullet states: each interactive component gets a keyboard table` (one line with `keyboard`, `table`, and `per`, `each` or `every` followed by `interactive component`) |
| `...test_it_shows_the_table_with_its_four_columns_in_order_and_one_row` | `no table row has the columns key, focus before, result, focus after, in that order` (a Markdown table whose header starts with those four cells, a separator row, and one example row that names a key) |
| `TheReferenceSaysWhereTestsRun.test_it_says_when_to_use_jsdom_and_when_vitest_browser_mode` | `no single paragraph or bullet states: when to use jsdom and when to use Vitest browser mode` (one line with `jsdom`, `browser mode` and one of `when`, `use`, `choose`, `instead`, `only`) |
| `...test_it_runs_everything_through_ddev_with_playwrights_chromium_in_the_web_container` | `no single paragraph or bullet states: everything runs through DDEV, with Playwright's Chromium installed in the web container` (one line with `DDEV`, `Playwright`, `Chromium`, `web container`) |
| `TheReferenceIsNeutral.test_the_reference_names_no_field_test_project_or_vendor` | `the reference does not exist, so there is nothing to check`; once it exists, the field-test names the pack's hygiene gate already forbids (`FIELD_TEST_NAMES` of `test_skill_content_hygiene.py`) must not occur |
| `...test_the_reference_passes_the_deny_list_check_where_the_list_exists` | same first reason; then `scripts/check_deny_list.py` runs on a copy of the reference against `internal-docs/deny-list.txt` and must exit 0. Where the list is absent (a public clone, CI) the test passes after the existence check, as the script skips the same way |
| `ThePointersToTheReference.test_the_gate_writer_points_to_the_reference_for_a_front_end_slice` | `no single paragraph or bullet states: the gate writer reads references/front-end-testing.md of laravel-gated-build for a slice whose layers include resources/js/**` (one line of `agents/laravel-gate-writer.md` with `front-end-testing.md`, `laravel-gated-build`, `resources/js` or `front-end`, and `.claude/skills/`) |
| `...test_the_builder_procedures_point_to_the_reference_for_a_front_end_slice` | `no single paragraph or bullet states: builder-procedures.md sends the builder to front-end-testing.md when the gate holds Vitest tests` (one line of the reference with `front-end-testing.md` and `Vitest`) |

### `tests/gate/test_front_end_gate_text.py` (R92, AC197), 4 tests

| Test | Red reason today |
|---|---|
| `TheBoostGuidelineNamesTheFrontEndGate.test_the_guideline_names_the_front_end_gate_as_npm_run_test_with_vitest` | `no single paragraph or bullet states: the front-end gate is npm run test, which runs the Vitest tests` (one line of `resources/boost/guidelines/core.blade.php` with `front-end` or `front end`, `npm run test`, `Vitest`) |
| `AVitestRunWithNoTestFilesIsNotAPass.test_the_builder_reads_no_test_files_found_as_a_failure` | `no single paragraph or bullet states: a Vitest run that finds no test files (No test files found) is a failure, never a pass` (a line of the builder's rules, the agent file plus `builder-procedures.md`, with `Vitest`, `No test files found`, and `fail`, `failure`, `broken run` or `never a proof` or `never a pass`) |
| `...test_the_reviewer_reads_no_test_files_found_as_a_failure` | same, for `agents/laravel-reviewer.md` |
| `...test_the_deep_reviewer_reads_no_test_files_found_as_a_failure` | same, for `agents/laravel-reviewer-deep.md` |

### `tests/Profile/FrontEndGateWiringTest.php` (R92, AC197), 8 tests, 16 cases

Helper: `tests/Support/FrontEndProject.php` (a project with composer.json requiring Boost, Pint and Pest and no `scripts.test` of its own unless given, plus the front end of the kind: `vitest-dev` and `vitest-prod` (Vitest in `devDependencies` or `dependencies` of `package.json`), `resources-js` (a `resources/js` directory, no `package.json`), `bundler-only` (a `package.json` with Vite and no Vitest, no `resources/js`), `none`). Each case runs `claude-skills:setup --yes` (or `--check`) on a temporary copy of the `app` fixture, with DDEV (`.ddev/config.yaml`) or without.

| Test (cases) | Red reason today |
|---|---|
| adds npm run test to the one gate command of a project with a front end, in the same form on every runner (4: Vitest in devDependencies on host, Vitest in dependencies on DDEV, only resources/js on host, only resources/js on DDEV) | `scripts.test` holds no `npm run test` (`-Array [ 0 => 'npm run test' ] +Array []`): afterwards `scripts.test` is the setup's four steps plus exactly one `npm run test`, and no step carries `ddev` |
| shows the added step in the plan and writes nothing without a yes (1) | `--check` output has no `npm run test` (`Expected: Detected: app ... To contain: npm run test`) |
| adds npm run test to a scripts.test that already has other npm steps, keeping every step of its own in order (2: Vitest, resources/js) | same as the first row: no `npm run test` step. The project's own steps `npm run lint` and `npm run typecheck` must not count as the step present |
| does not add npm run test a second time to a scripts.test that already runs it (1) | green by design (section 6) |
| sets Node up in the workflow before the step that runs the front-end tests (4, the same four cases, with `laravel.ci` true) | `Expecting null not to be null`: no workflow step uses `actions/setup-node@v7` |
| pins every action of the workflow to its latest major, the Node action included (1) | `Failed asserting that an array contains 'actions/setup-node@v7'` |
| is idempotent for a project with a front end: a second run reports no changes (1) | `Failed asserting that an array contains 'npm run test'` (the step is asserted before the `--check` run) |
| keeps the plan unchanged for a project with no front end (2: no `package.json` and no `resources/js`; a `package.json` without Vitest and no `resources/js`) | green by design (section 6) |

## 2. What AC196 pins, and where the pointers go

The reference is `resources/boost/skills/laravel-gated-build/references/front-end-testing.md`. It needs no frontmatter (the pack's other references have none). It must say, each in one line: Vitest with `@vue/test-utils` (mounting components); the Storybook Vitest addon; the accessibility addon with 0 violations in light and dark; a keyboard table per interactive component with the four columns `Key`, `Focus before`, `Result`, `Focus after` (a header row, a separator, an example row); when to use jsdom and when Vitest browser mode; running everything through DDEV with Playwright's Chromium in the web container. It names no field-test project, vendor or deny-listed term (the pack's neutral-wording check, which `scripts/check_deny_list.py` and `test_skill_content_hygiene.py` apply to every shipped file).

Pointers, both required:

1. **Gate writer: one line in `agents/laravel-gate-writer.md`**, next to its front-end line (the one that starts "A slice whose layers include `resources/js/**` gets its gate as Vitest tests"). The line names `references/front-end-testing.md` of `laravel-gated-build` and says it is read in `.claude/skills/` for a slice whose layers include `resources/js/**`. The gate writer has about 7.5 KB free of its 48 KB startup budget and must keep at least 1 KB free (`test_vitest_gates_and_lock_checks.py`, `StartupBudgetsHold`), so one line fits.
2. **Builder: one line in `resources/boost/skills/laravel-gated-build/references/builder-procedures.md`**, in its `## Vitest gate files` section, naming `front-end-testing.md` next to Vitest. Never in `agents/laravel-builder.md`: its startup (agent plus preloaded skill) sits at 42.0 KB against the 43008 bytes limit of `test_builder_on_demand_procedures.py`, and its existing On demand line already names the Vitest gate file as the trigger that sends the builder to `builder-procedures.md`.

## 3. What AC197 pins

A project has a front end when its `package.json` lists `vitest` (in `dependencies` or `devDependencies`) or it has a `resources/js` directory (R92). Then:

1. **Gate command.** `composer.json` `scripts.test` holds the step `npm run test` exactly once after `claude-skills:setup --yes`, the setup's own four steps (`@php artisan config:clear --ansi`, `pint --test`, `pest`, `bash .githooks/gitleaks-check`) are still there in order, and no step carries `ddev`. Where the step goes is not pinned. The merge is the one of R9 and R86: a project's own steps stay in their order; its own `npm run lint` and `npm run typecheck` do not make `npm run test` count as present; its own `npm run test` is not added again.
2. **Workflow.** With `laravel.ci` true, the workflow has a step that uses `actions/setup-node@v7` before the step that runs the front-end tests: either a step whose `run` is `npm run test`, or the gate step `composer test` (which runs it, as `scripts.test` now holds it). The workflow contains no `ddev`. Every `uses` stays pinned to a major tag.
3. **Plan.** `--check` shows the composer.json diff with the step and writes nothing.
4. **Idempotence.** After `--yes`, `--check` exits 0 with `No changes`.
5. **No front end.** With no `package.json` and no `resources/js`, or with a `package.json` that has no Vitest and no `resources/js`, `scripts.test` is exactly the setup's four steps and the workflow has no `setup-node` and no `npm`.

`actions/setup-node`: latest release v7.1.0 (2026-10-08, `gh api repos/actions/setup-node/releases/latest`, checked 2026-12-01); the `v7` tag points at the same commit (`949feb2`) and its `action.yml` says `using: 'node24'`. The gate pins the major tag `v7`. A new latest major means the builder re-verifies and the gate writer updates `FrontEndProject::SETUP_NODE`.

The Vitest exit rule: the pack has Pest exit rules (the builder's `Pest exits` bullet in its agent file, and the reviewers' rerun bullet: exit 0 a pass, exit 1 or exit 2 with a `Tests:` line a fail, no result line a broken run, never a proof). The mirror is gated: a line in the builder's rules (agent file or `builder-procedures.md`; the builder's agent file has no room, so the reference), in `laravel-reviewer.md` and in `laravel-reviewer-deep.md` that names `Vitest` and `No test files found` and says the run is a failure (or a broken run that is never a proof or a pass). Vitest's default exit code for that case is 1.

## 4. Names this gate locks

None in `src/`. Texts and paths: the reference path above; the step text `npm run test`; the workflow action `actions/setup-node@v7`; the helper class `Michtio\LaravelClaudeSkills\Tests\Support\FrontEndProject`. The planners' structure is the builder's (the plan names `ComposerScriptPlanner` and `WorkflowPlanner` and a front-end detection; the passability probe added `Project::hasFrontEnd()`).

## 5. Constraints and open points for the builder

Constraints from locked tests:

1. `tests/Profile/ComposerScriptMergeTest.php` pins `ComposerScriptPlanner::tool('npm run lint')` to `npm`, so `tool()` cannot be changed to read `npm run <script>`. The merge must still tell `npm run test` from `npm run lint` (gated here): compare npm steps by their whole text in `merge()`, not by `tool()`.
2. `tests/Profile/ProfileCiWorkflowTest.php` pins every `uses` of the workflow to its action table, on a project with no front end. The Node step appears only for a front end, so that table stays as it is.
3. `OwnProjectFiles::stepsComplete()` (tests of R86) holds `npm run test` in a project that has no front end: the setup must not remove or reorder a step of its own, whatever the front end detection says.
4. Startup budgets: `agents/laravel-builder.md` is at its limit (`test_builder_on_demand_procedures.py`, `test_vitest_gates_and_lock_checks.py`); builder text goes in `builder-procedures.md`. The reviewers have about 15 KB free.
5. `scripts/check.sh` symbols, deny-list and frontmatter gates read the new reference, the guideline and the agent lines; the probe passed them.

Open points (raised, not pinned):

1. **The runner's form of the step.** The brief says "DDEV: `ddev npm run test`; host: `npm run test`". The gate pins `npm run test` on both runners, in `scripts.test` and in the workflow, because the gate command runs inside the runner: `ddev composer test` runs in the web container, where `ddev` is a stub (`ddev --version` there prints "many DDEV commands are not available"), so a `ddev npm run test` step would fail every DDEV run. The DDEV form is what a person or agent types on the host; the runner guideline already maps `npm <command>` to `ddev npm <command>`, and `Project::npm()` is not used for the step. If the spec means the literal `ddev npm run test` in `scripts.test`, the criterion needs a ruling and the two Pest tests that assert no `ddev` change.
2. **`npm run test` with no `test` script.** A `resources/js`-only project has no `package.json` (the gate's fixture), and a `package.json` with Vitest may have no `test` script: the step fails then. R92 asks for the step in both; the criteria do not say whether the setup adds a `test` script, skips the step or advises. Not pinned.
3. **The workflow's Node step.** The criterion names a Node setup step with the current major and the test step. The gate pins `actions/setup-node@v7` before the step that runs the tests, and accepts a dedicated `npm run test` step or the gate step `composer test` as that step (a dedicated step beside a `scripts.test` that holds it runs the tests twice, which the gate does not forbid). Not pinned: `node-version` (the probe used `24`), an `npm ci` step (without installed dependencies `npm run test` cannot run in CI; the probe added one before the gate step), and the step's position among the Composer steps.
4. **Packages.** A Testbench package with a front end is not gated: R92 says "a project" and the criteria name only a fixture app.
5. **House style off.** The guideline rule is gated on the file, not on the `@if ($houseStyle)` block: with `house_style` false a front-end section placed inside that block would vanish. Placing it outside, like the Project files section, is the safe choice; not pinned.
6. **The wording of the Vitest exit rule.** The brief says a Vitest run with `No test files found` counts as a failure "like Pest's no-tests rule". The pack's Pest rule says a run with no result line is a broken run, never a proof, and a filter that matches nothing is not red; the gate accepts either family of words, as both mean the run is never a pass.
7. **The deny-list half of the neutral test** runs only where `internal-docs/deny-list.txt` exists; `scripts/check_deny_list.py` in `scripts/check.sh` covers the published tree with it in CI the same way.

## 6. Green by design, and the mutation that turns each red

Of the 16 Pest cases, 3 pass today (1 for the no-duplicate test, 2 for the no-front-end test) and 13 are red.

- `does not add npm run test a second time to a scripts.test that already runs it`: today's merge leaves a `scripts.test` that already holds every step as it is (existing behavior, R9). Mutation (proved in the probe): drop the presence check in `merge()` (always insert the missing step); the test, the two "other npm steps" cases and the idempotence test go red.
- `keeps the plan unchanged for a project with no front end` (2 cases): today's plan for a project with no front end (the criterion keeps existing behavior). Mutation (proved): make the front-end detection always true; both cases go red.

## 7. Proofs

Passability: a throwaway implementation in a scratch copy (`/private/tmp/claude-501/-Users-michtio-dev/72852ea8-205f-4234-8041-f158eb255b62/scratchpad/s12t/`, its own git repository, never committed, left in place) made all 32 gate tests pass (12 + 4 Python, 16 Pest cases) and left the rest of the suite as it was. The throwaway: the reference file; one pointer line each in the gate writer and `builder-procedures.md`; the Vitest exit line in `builder-procedures.md`, `laravel-reviewer.md` and `laravel-reviewer-deep.md`; a `## Front-end gate` section in the Boost guideline; `Project::hasFrontEnd()`; `npm run test` in `ComposerScriptPlanner::steps()` with npm steps compared by whole text in `merge()`; and, in the workflow, `actions/setup-node@v7` (with `node-version: 24`) and an `npm ci` step before the gate step. Pest ran in a git-ignored copy of the scratch inside the checkout (`internal-docs/s12t-probe/`, own `vendor/`, removed before the commit) because DDEV's container sees only the project mount: the whole Pest suite there was 1026 passed, 12 skipped (the copy has no `internal-docs/` or git history, as in the S12r probe). `scripts/agent_budget.py`, `scripts/check_deny_list.py` (0 hits), `scripts/laravel_source.py check` and `scripts/validate-skills.sh` were clean in the scratch. Mutations (each turned only its tests red): a `ddev` prefix on the step (4 cases), always-true detection (2 cases), `tool()`-based npm comparison (2 cases), no presence check (4 cases), a field-test name in the reference (the neutral test).

## Amendment 45a0be9 (2026-12-01, orchestrator)

R92 was amended in place: a project with `resources/js` and no `package.json`, or a `package.json` with neither Vitest nor a `test` script (the stock Laravel skeleton), gets no `npm run test` step and no Node steps. The `only resources/js` rows of section 1 (the four-case dataset and the "other npm steps" row) and section 3 item 1 are superseded: `FrontEndGateWiringTest.php` now runs the two Vitest rows in `FRONT_END_KINDS`, the Vitest row of the "other npm steps" test, and a new test "adds no npm run test step to a project with resources/js and no package.json, on every runner" (host and DDEV), red before the change because the setup added the step. Open point 2 is resolved by that ruling.
