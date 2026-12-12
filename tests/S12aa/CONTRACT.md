# Gate contract: field learnings (setup keeps the project's changes, gate writer probes, builder skills check, reviewer class-build check, local CI matrix and argv notes)

Slice S12aa of the laravel-layer spec. R133 to R138 (AC244 to AC249), from gaps rows 592 to 597.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer.

Run, from the repo root:

```
ddev exec vendor/bin/pest --group=AC244 --group=AC245
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_probes_run_in_the_checkout_never_a_copy.py'
python3 -m unittest discover -s tests/gate -p 'test_builder_compares_skills_copies_before_the_first_layer.py'
python3 -m unittest discover -s tests/gate -p 'test_reviewers_check_how_a_named_class_is_built_at_its_call_site.py'
python3 -m unittest discover -s tests/gate -p 'test_local_ci_matrix_legs_and_argv_in_cli_test_scripts.py'
ddev exec vendor/bin/pest
sh scripts/check.sh
python3 scripts/agent_budget.py
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run. Each text rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words; the wording around them is the builder's. All matching is case-insensitive.

## API sketch (the names this gate locks)

All of these come from the requirements; the gate chooses none of them.

- Option `--restore=<path>` of `claude-skills:setup` (repeatable, like `--replace`) and flag `--restore-all`. With `--yes`, a path named by `--restore` (or every path, with `--restore-all`) that the project deleted or changed gets the setup's version back. A path not named stays the project's.
- Profile key `laravel.setup_skip`: a list of paths (relative to the project root, forward slashes) the setup never writes. A known key: no `Ignoring unknown profile key: laravel.setup_skip`. Read beside `Profile::effective()` (as `ci_extensions`, `ci_siblings` and `suite_budget` are, `ProfileValidator::SEPARATE_OPTIONS`); see Constraints, item 6.
- The manifest is the setup's existing record, `.ai/claude-skills-setup.json`, key `files`: path to a value that holds the sha256 of the content the setup wrote (`sha256:<hex>`, line endings read as LF). It is not a profile option.
- Rerun rule (R133), with `--yes`: a setup-owned file that is gone, or whose content differs from its recorded hash, is the project's; the output has one line that holds the file's path and one of `project`, `yours` or `your own`, the file is neither re-created nor re-written, and the same holds on every later rerun. With no manifest (an install made before it), a file that differs from what the setup would write is the project's the same way.
- Support file: `tests/Support/SetupRerunProject.php` (class `Michtio\LaravelClaudeSkills\Tests\Support\SetupRerunProject`, a final fixture builder and reader), locked with the gate.
- No new class, command or option beyond the two options and the key above. Where the text lands:
  - R134: `agents/laravel-gate-writer.md`, its `## Rules` section (one line), and every other line that tells a probe to use a worktree or a copy rewritten or removed.
  - R135: `agents/laravel-builder.md` itself (the check line, before the first layer); the headless line may sit in the agent file or in `builder-procedures.md`.
  - R136: `agents/laravel-reviewer.md`, `agents/laravel-reviewer-deep.md`, and the `- **security**` item of `agents/laravel-review-checker.md` `## Lenses`.
  - R137: the `### Local runs with act` section of `docs/profile.md` (the ci-local docs), and the gated-build docs (every Markdown file of `resources/boost/skills/laravel-gated-build/` plus `docs/outside-builders.md`).
  - R138: `resources/boost/skills/laravel-pitfalls/references/testing.md` (its Gap line stays; the `## testing` section of the git-ignored `internal-docs/pitfall-sources.md` cites row 597 where `internal-docs/` exists, as the earlier testing notes do).
  - R133 docs: the README's `## Upgrading` section.

## 1. Tests, criteria and red reasons

Counts: 3 Pest files (18 cases) and 1 support file, 4 Python files (16 tests).

### `tests/Profile/SetupRerunKeepsProjectChangesTest.php` (R133, AC244 and AC245), 10 cases

The fixture (`SetupRerunProject::install`) is a DDEV app with a MySQL development database, pint and pest required, and `ci` on, on which the setup ran once with `--yes`. The project's script edit drops the `pint --test` step; its hook edit deletes `.ddev/config.claude-skills.yaml`; its `phpunit.xml` edit removes the `SESSION_DRIVER` pin. Each is an edit the old rerun put back.

| Test | Group | Red reason today |
|---|---|---|
| does not create a deleted DDEV hook again and does not write an edited composer test script again | AC244 | `the hook the project deleted was created again` |
| names the edited composer script and the deleted hook in the output, by path, as the project's | AC244 | `no output line names .ddev/config.claude-skills.yaml as the project's` |
| leaves both of them on every later rerun too | AC244 | `the hook came back on the second rerun` |
| creates the deleted hook again with --restore naming it and still leaves the edited script | AC244 | `The "--restore" option does not exist.` |
| restores every path that --restore names when it is given more than once | AC244 | same |
| restores the setup's version of the script with --restore and leaves the deleted hook | AC244 | same |
| puts back everything the project changed or deleted with --restore-all | AC244 | `The "--restore-all" option does not exist.` |
| reports a phpunit.xml that differs from the setup's plan and leaves it, when no manifest exists yet | AC245 | `Failed asserting that two strings are identical`: the removed pin is written back |
| does not take a phpunit.xml it left for its own on the next rerun | AC245 | same |
| records every file the setup wrote in the manifest it writes on that rerun | AC245 | green by design (see Open) |

### `tests/Profile/SetupSkipPathsTest.php` (R133, AC245), 5 cases

| Test | Group | Red reason today |
|---|---|---|
| never writes a path named in laravel.setup_skip, on the first run or on a rerun, and writes the rest (dataset: the DDEV hook, the commit hook, the CI workflow) | AC245 | `<path> was written on the first run` |
| writes a path again once it leaves laravel.setup_skip | AC245 | `the hook was written although laravel.setup_skip names it` |
| takes laravel.setup_skip as a known profile key | AC245 | `Expecting ... not to contain 'Ignoring unknown profile key: laravel.setup_skip'` |

### `tests/Profile/ReadmeUpdateStepsTest.php` (R133, AC245), 3 cases

| Test | Group | Red reason today |
|---|---|---|
| has an update section to read | AC245 | green by design: guards the scan of `## Upgrading` |
| says that boost:update alone refreshes the skills | AC245 | `no line of the README's update steps says boost:update alone refreshes the skills` |
| says that a setup rerun is only needed for new setup-owned files | AC245 | `no line of the README's update steps says a setup rerun is only needed for new setup-owned files` |

### Python files, one command per file

| File | Tests | AC | Red today |
|---|---|---|---|
| `test_gate_writer_probes_run_in_the_checkout_never_a_copy.py` | 3 | AC246 | all red: no `## Rules` line bans `git worktree add` and a copy naming `internal-docs/` and `/tmp`; 15 lines still name a worktree, `.gate-probe` or a scratch or throwaway copy with no negation before it (lines 28, 30 to 34, 36, 37, 39 to 41, 64, 117, 150, 196); `composer install -d`, `--dir=<path>` and `git worktree remove` are still in the file |
| `test_builder_compares_skills_copies_before_the_first_layer.py` | 2 | AC247 | both red: no line holds `first layer`, `.claude/skills/`, a compare word, `boost:update` and `stop`; no line holds `headless`, `stale`, `paths`, `hand-back` and `work from` |
| `test_reviewers_check_how_a_named_class_is_built_at_its_call_site.py` | 3 | AC248 | all red: neither reviewer file nor the checker's security item has a line with `constructor`, `arity`, `call site` and `before any write` |
| `test_local_ci_matrix_legs_and_argv_in_cli_test_scripts.py` | 8 | AC249 | all red: no `act --matrix` line, no `--concurrent-jobs 1` line and no `CI_` port line in the act section or the gated-build docs (6); testing.md has no `$argv[1] ?? ''` line and no every-PHP-version static analysis line (2) |

Reading notes:
- AC244: "named as the project's" is one output line with the path and `project`, `yours` or `your own` (the setup's existing hold-back line, "a file of yours", counts). "Not re-written" is the file's content and the absence of a `Created <path>` or `Updated <path>` line. The exit code is 0. Every case runs with `--yes`; the criteria say nothing pinned about a run without it (Open, item 2).
- AC244 restore: `--restore=<path>` gives back the setup's version of that path only; for `composer.json` that is the first run's `scripts.test` (the project's edit removed a step, so the setup's merge and the first run agree).
- AC245: "no manifest yet" is the fixture after a full setup run with the manifest deleted, so every other setup file is already what the setup would write and `phpunit.xml` is the only difference. The manifest the rerun writes must hold a key for every file the first run created (the DDEV hook and Dockerfile, the commit hook, the gate script, the workflow, `.gitleaks.toml`, `.mcp.json`, the two `.ai/guidelines` files) and for `composer.json`, with `phpunit.xml` the one file it need not hold; the whole-file entries (the hook, the gate script, the workflow) carry the sha256 hex of the content. A second rerun must still leave `phpunit.xml` byte for byte and name it: the project's file is never absorbed into the manifest as the setup's.
- AC246: the `## Rules` line holds `git worktree add`, `copy`, `internal-docs/`, `/tmp`, `never` (or `forbid`), `probe`, `checkout` and `not at all`. Every other line that names a worktree, `.gate-probe` or a scratch or throwaway copy or clone names it after a negation (`never`, `forbid...`, `no`, `not`, `nor`, `without`) in its own sentence.
- AC247: the compare check is in the agent file (the rule that did not fire sat on a page read on demand); the headless line may be on the page.
- AC248: the line holds `class`, a validation word (`valid...`, `allowlist`, `is_subclass_of` or `instanceof`), `caller`, `config`, `constructor`, `arity`, `type(s)`, `call site` and `before any write`; for the checker it is the `- **security**` item.
- AC249: three lines per docs set (`act --matrix`, `leg`, `one`, `services`, `ports`; `--concurrent-jobs 1`, `matrix`, `not`, `serial...`; `CI_`, `ports`, `move...`, `other`, `projects`, `hold...`), and two testing.md lines (`$argv[1] ?? ''`, `tests/`, `variable`, `once`, `Larastan`, `PHP 8.5`; `static analysis`, `every`, `PHP version`, `matrix`, `before ... merge`). The pitfalls source line for row 597 is checked where `internal-docs/` exists.

## 2. Constraints from locked tests

The builder may not edit a locked test. Where a locked test pins text or behavior this slice must change, the gate "supersedes" it: the builder asks for an amendment ruling, and the gate writer amends the named assertions in a gate round (Amendment mode); this gate does not authorize one. Found by grepping `tests/` for the words and the strings below.

1. **The deleted-file rerun (R133, superseded, amended in Round 2).** Before the build, a `--yes` rerun created a deleted recorded file again. The locked tests that pinned that were amended in Round 2 (section 5): a rerun without `--restore` leaves the file (still noted `deleted since the last run: <path>`), and `--restore=<path>` creates it. The builder may not edit them.
   - `tests/Setup/SetupReviewFixesTest.php`: the core override stays deleted under `--yes` (one test), and `--yes --restore=<path>` creates it again (a new test).
   - `tests/Profile/FirstInstallSetupTest.php`: "prints the ddev restart line when a rerun writes only one DDEV file" (two rows) and "prints no ddev restart line when a run writes no DDEV file", row "a DDEV rerun that writes only the runner guideline", now write the deleted file with `--yes --restore=<path>`.
   Not in conflict: the `phpstan.neon` takeover tests (`ProfilePhpstanRenameTest`, `S9d1OutputTest` "exits 0 on --check after the takeover"): a deleted `phpstan.neon` next to a `.dist` of the project's stays unwritten.
2. **Edited and merged files (R133 and R86).** Today `--yes` merges into a file the project edited: it adds a missing `scripts.test` step and a missing PHPUnit pin (`tests/Profile/SetupKeepsProjectFilesTest.php`, "keeps every step of a project's own scripts.test in its order and adds only the missing gate step" and "keeps the test database a project's own PHPUnit file pins"; `tests/Profile/YesMergesProjectValuesTest.php`, which expects `Updated phpunit.xml`; `tests/Setup/SetupIsolationTest.php`, "merges into a stock Laravel phpunit.xml: unforced pins replaced, everything else kept"; `tests/Profile/ComposerScriptMergeTest.php`). Those run on a project the setup never ran on (no manifest and no other setup file). This gate pins the rerun on a project the setup ran on (AC244) and the pre-manifest project whose other setup files exist (AC245), so the first-install merges stay green when "no manifest yet" is read as "the manifest is missing but the setup's other files are there". Read as "any project without a manifest", they turn red and need an amendment ruling: the gate does not choose.
3. **Interactive yes (not pinned, Open item 2).** R133 says "with or without `--yes`". These locked tests have a hand edit replaced after a yes at the prompt: `tests/Setup/SetupIsolationTest.php` "restores a hand-edited phpunit.xml pin only after a yes" and "adds its steps to an existing scripts.test only after a yes, keeping the project's own step"; `tests/Setup/SetupCommandTest.php` "overwrites a hand-edited file only after the confirmation is yes"; `tests/Profile/SetupDevelopmentDatabasePinTest.php` "changes a pin that names the development database after a yes at the prompt, and only that pin". The gate keeps them: a yes at the prompt is read as the explicit consent a `--restore` is, so it may still replace what it shows.
4. **The gate writer's probe lines (R134, superseded, amended in Round 2).** `agents/laravel-gate-writer.md` no longer tells a probe to run in a scratch worktree or a throwaway copy; the locked tests that pinned those lines now pin the requirement in its negative form (section 5). A line of the gate writer that names a worktree, `.gate-probe`, a scratch or throwaway copy, `composer install -d`, `--dir=<path>`, a sibling link at a relative path or `testbench-core/laravel/.env` for a probe copy fails one of them again. The builder may not edit them.
   - Amended in Round 2: `test_gate_writer_throwaway_probe_and_needle_grep.py`, `test_probe_directory_leftover_check_and_resume_path.py` (its two gate-writer tests; the builder-side leftover test stays), `test_gate_writer_testbench_worktrees_and_shared_test_databases.py`, `test_gate_writer_worktree_runs_name_claims_status_and_wrong_types.py`, `test_group_flags_and_sibling_worktrees.py`, `test_gate_writer_lock_structure_replicas_and_contract_doubles.py`, `test_gate_writer_locked_callers_fakes_and_proof_trees.py`, `test_path_repository_sibling_builds.py`.
   - Still satisfiable and unchanged: "a git reading test is never proven only in a ddev worktree" (the `DDEV worktree` rationale after a negation, the ref-based run of the local CI runner), `tests/gate/test_gate_writer_briefs_and_proofs.py` "passability is proved without editing src in the checkout", `tests/gate/test_s9c_gate_writer.py`, `tests/gate/test_gate_writer_dependency_reds_old_input_and_claim_reverts.py`, and "a throwaway implementation can be a commit object" (R80): a commit object is not a directory copy, so R134 keeps it.
   - Still open for a ruling (not amended in Round 2, the brief did not name them): `tests/gate/test_gate_writer_dependency_gaps_and_filters.py` "a throwaway implementation is the expected passability probe of an http slice" and `tests/gate/test_gate_writer_new_branch_baselines_mutation_restores_and_amendments.py` "the throwaway implementation runs the whole suite and names every amendment", if either goes red against the final build.
5. **Agent budgets.** `python3 scripts/agent_budget.py`, `tests/gate/test_builder_startup_headroom.py` and the room gates read these figures today:
   - Builder: 40956 bytes of startup (agent file plus the preloaded `laravel-pitfalls` `SKILL.md`), 4 bytes under the 40960 that `tests/gate/test_builder_room_and_moved_procedures.py`, `tests/gate/test_builder_startup_room_and_edit_rules.py` and `tests/gate/test_builder_fix_round_tests_key_fixtures_pushes_and_artifacts.py` hold (2 KB under the 43008 cap of `tests/gate/test_builder_on_demand_procedures.py`). The AC247 check line goes in the agent file, so at least as many bytes as it adds (about 330) must move to `builder-procedures.md`; a moved section keeps its pointer words (`tests/gate/test_builder_procedure_pointers.py`, `test_builder_on_demand_procedures.py`, and the no-rule-dropped check against `tests/gate/builder_rules_snapshot.txt`), and no line of the agent file matches `bash 3.2`.
   - Gate writer: 46687 bytes, 2465 under the 48 KB budget and 1441 above the 1 KB headroom of `tests/gate/test_builder_startup_headroom.py`. The one new `## Rules` line costs about 300 bytes; the worktree and copy lines removed under item 4 free several KB.
   - Review checker: 15260 of 16384 bytes, 1124 free, 100 above the 1 KB headroom. The AC248 clause in the security item costs about 250 bytes, so about 150 bytes elsewhere in the checker must go first (a line a locked test does not pin; check with `grep -rn` over `tests/gate/`).
   - Reviewers: 10 KB free each; no constraint.
6. **Profile::effective() is pinned.** `tests/Profile/S9bRound3Test.php` and `tests/Profile/CiComposerAuthTest.php` pin the key list of `Profile::effective()` and `ProfileValidator::OPTIONAL_DEFAULTS`. Read `setup_skip` beside `effective()` (`ProfileValidator::SEPARATE_OPTIONS`, as `ci_extensions`, `ci_siblings` and `suite_budget` are), or ask for an amendment ruling first. The `unknownLaravelKeys()` docblock counts the options ("fourteen"); a new key changes that sentence, not a test.
7. **README.** `tests/gate/test_stores_sessions_naming_and_audits.py` ("the readme has an upgrade recipe") keeps `composer update`, `claude-skills:setup`, `boost:update` and `--check` in the `## Upgrading` section, with `boost:update` after `composer update`; `tests/gate/test_ll2_readme_updates.py` keeps the plugin and Composer route lines. The existing sentence "Update the package, rerun the setup, refresh Boost's copies" and the steps block change; the section's other pins stay.
8. **Neutral names and no dashes.** The new lines name no field-test project or consumer (`tests/gate/test_skill_content_hygiene.py`, `scripts/check_deny_list.py`), and no em dash anywhere.
9. **Pitfall source line.** The `## testing` section of `internal-docs/pitfall-sources.md` (git-ignored, the builder's checkout) gets a source line citing `skills-gaps row 597` (`tests/gate/skill_content.py` `note()` reads it where `internal-docs/` exists). The Gap line of `testing.md` stays (`scripts/check_pitfalls.py`).
10. **CHANGELOG.** `tests/gate/test_s9b_project_files.py` pins the pack's `## [Unreleased]` heading; each change gets its entry there in the pack's register (`skillpack-changelog`).
11. **docs/profile.md.** `docs/profile.md` "Your own files" (composer `scripts.test`, "every other file ... a copy you changed ... replaced only after a yes") and the "Rerun: only the difference" section describe the old rerun; the new behavior, `laravel.setup_skip`, `--restore` and `--restore-all` belong there. No test pins the new wording; it is for the reviewer.

## 3. Open

- Contract path: the plan names `tests/S12aa/CONTRACT.md`; the test files carry feature names and no slice id.
- "Without `--yes`": R133 says a rerun "with or without `--yes`", but the criteria pin only `--yes` (AC244) and a bare "reruns" (AC245). Every case here runs with `--yes`. If an answer yes at the prompt must also leave the project's files, the four tests of Constraints item 3 and the interactive hand-edit tests that expect a confirmation (`tests/Setup/SetupIsolationTest.php`, `tests/Setup/SetupCommandTest.php`, `tests/Profile/ProfileRound3Test.php`, `tests/Profile/ProfilePhpstanOwnershipTest.php` and the others that print `edited by hand`) need a ruling. The gate reads the prompt's yes as explicit consent.
- "No manifest yet": read as a project whose other setup files exist and whose `.ai/claude-skills-setup.json` is missing (Constraints item 2), the one reading under which the first-install merges of R9 and R86 keep working. A first install on a project with no setup file is outside AC245.
- "The ci-local docs": no file of this repository is named that; read as the `### Local runs with act` section of `docs/profile.md`, which is where the pack documents running the workflow locally. "The gated-build docs": every Markdown file of `resources/boost/skills/laravel-gated-build/` plus `docs/outside-builders.md`, as the earlier slice read them.
- R137's third line (the `CI_*` port variables moved off the ports other local projects hold) is part of the requirement text but not of AC249; it is pinned in both doc sets. Drop the two cases if the owner reads AC249 narrowly.
- R135 is pinned in the agent file (the stale-copy rule of AC231 sat there too and did not fire when it was a page rule); the check's method (a `diff -r`, or `claude-skills:setup --check`, which already names each stale skill file) is the builder's.
- Not pinned (the criteria say nothing): how `laravel.setup_skip` refuses an invalid value, whether `--restore` of a skipped path writes it, whether `--check` exits 0 on a project that keeps a changed or deleted file (it plans that file today), what a restore of a path the setup never wrote does, and the exact wording of the "project's" line.
- A defect noted, not fixed (outside `tests/`): `docs/profile.md` "Your own files" says the setup adds a missing `scripts.test` step on every run, which R133 reverses for a script the project edited after the setup wrote it.
- Text gates of this kind can only check that a line carries the operative words; whether the words say the right thing is for the reviewer. The AC246 negation scan is a heuristic: a line that names a worktree after "never" in a sentence that still tells a probe to use one passes it.

## 4. Manual

None.

## 5. Round 2 (amendment of locked tests, R133 and R134)

The build is in the working tree; the requirements are approved. Each locked test below stated the behavior R133 or R134 replaces, and is amended minimally (only the asserting lines and the names that no longer fit). Requirement text, verbatim from prd.md:

- R133: a rerun of `claude-skills:setup` (with or without `--yes`) MUST NOT re-create a setup-owned file the project deleted or re-write one the project changed; a file whose content differs from its recorded hash, or that is gone, is reported by path as the project's and left as it is; with no manifest yet, a file that differs from what the setup would write is treated the same way. `--restore=<path>` (repeatable) and `--restore-all` put the setup's version back.
- R134: the gate writer's hard rules MUST forbid probing in a git worktree or in a copy of the repository anywhere (`internal-docs/` and `/tmp` named): a probe runs in the checkout itself or not at all.

Pest (R133):

| Test | Change | Why |
|---|---|---|
| `tests/Setup/SetupReviewFixesTest.php` "notes a generated file deleted since the last run and leaves it deleted under --yes" (was "... before recreating it") | the deleted core override is still noted `deleted since the last run: <path>`; the file is now absent after `--yes` | R133: a deleted recorded file is the project's and is left |
| same file, new test "creates a generated file deleted since the last run again when --restore names it" | `--yes --restore=<path>` creates it | R133: `--restore` puts the setup's version back |
| `tests/Profile/FirstInstallSetupTest.php` "prints the ddev restart line when a rerun writes only one DDEV file" (two rows) | the rerun passes `--restore=<path>` | R133: only `--restore` writes the deleted file |
| same file, "prints no ddev restart line when a run writes no DDEV file", row "a DDEV rerun that writes only the runner guideline" | the rerun passes `--restore=<guideline>` and asserts the file is written (it was green by a diff shown for a left file, not a written one) | R133 |
| `tests/Profile/YesMergesProjectValuesTest.php` "keeps a non-stock unforced PHPUnit value ..." and "keeps a pin the project forced ... and still adds the missing pins" | start from a project the setup never ran on (a first install), where the merge still applies; the `--replace=phpunit.xml` steps stay | R133 reads a project with no setup file as a first install; the R86 and R87 merge keeps its intent there |
| same file, new test "leaves a PHPUnit file the project changed after a setup run as it is under --yes and writes the setup's with --restore" (groups R133, AC244) | pins the rerun: byte for byte left, on a second rerun too, and `--restore=phpunit.xml` writes the setup's pins | R133 |

Python (R134), each test amended to the negative form unless noted:

| Test | Change | Why |
|---|---|---|
| `test_gate_writer_throwaway_probe_and_needle_grep.py` (class `PassabilityIsProbedInTheCheckoutNeverACopy`) | one line holds passability, the checkout, a stub under `tests/`, never, worktree, copy and `src/` | R134: the probe runs in the checkout |
| `test_probe_directory_leftover_check_and_resume_path.py` (class `TheGateWriterNeverProbesInACopyAndLeavesNothingBehind`, two tests) | "the probe goes in `.gate-probe`" becomes: a line forbids a probe copy, naming `internal-docs/` and `/tmp`, `not at all`; "the probe directory is removed" becomes: a probe is never committed, reverted, `git status` clean before the commit (green by design: the existing line it reads is unchanged) | R134 |
| `test_gate_writer_testbench_worktrees_and_shared_test_databases.py` (both tests) | the Testbench worktree needing `composer.lock` and the skeleton `.env`: no line copies them into a probe copy; the worktree and checkout suites never overlapping: a leftover run on the same test database is checked and each run writes its own output file | R134: no worktree, so no second suite; the shared-database harm is kept |
| `test_gate_writer_worktree_runs_name_claims_status_and_wrong_types.py` (class `NoProbeCopyForAProjectWideRunToScan`) | the scratch worktree removed before a project-wide run becomes: no line ties a worktree to a project-wide run, and the formatter runs on the gate files only | R134 |
| `test_group_flags_and_sibling_worktrees.py` (class `SiblingPathRepositoryNeedsNoWorktree`) | linking the sibling into the worktree becomes: no line links or copies a sibling for a probe, and the sibling is tested against a pinned ref through the local CI runner, never in a worktree | R134 |
| `test_gate_writer_lock_structure_replicas_and_contract_doubles.py` (class `DdevProbeNeedsNoScratchWorktree`) | the DDEV scratch worktree with its own `vendor/` becomes: a DDEV project runs through `ddev exec` in the container, the probe is in the checkout, and no line gives a probe copy its own `vendor/` | R134 |
| `test_gate_writer_locked_callers_fakes_and_proof_trees.py` `RefusedCheckoutFallback` | the chain is a stub under `tests/`, then sample-line checks, then the uniform-reasons note, in that order, with no worktree or copy step | R134 |
| `test_path_repository_sibling_builds.py` `GateWriterSibling` | the `worktree` assertion becomes: the line names the project's local CI runner and names a worktree only after `never` | R134: a pinned ref through the local CI runner, never a worktree |

`SiblingPitfall` in the same file (the `laravel-pitfalls` reference) still asserts the word `worktree`; it is not an agent rule R134 covers, and is unchanged.

Not amended (no ruling the requirements settle): none.

### Round 3 (amendment of locked tests, R133 readings 1 and 3, and the suite hang)

The 2026-12-12 row "S12aa readings" settles Open item 2 and Constraints item 3: (1) on a rerun a yes at the prompt applies the same held-back plan as `--yes`, so the project's changed and deleted files are left and only `--restore` and `--restore-all` write them; (3) on a rerun `--replace` writes nothing and points to `--restore`. A first install keeps its prompt and its `--replace`. Each test below pinned the old rerun behavior and is amended minimally (the asserting lines and a name that no longer fits).

| Test | Change | Why |
|---|---|---|
| `tests/Setup/SetupIsolationTest.php` "restores a hand-edited phpunit.xml pin only after a yes" (now "... only after a yes with --restore naming it") | a plain rerun asks nothing, prints `Left as it is: phpunit.xml` and keeps the edit; the yes at the prompt comes with `--restore=phpunit.xml` | reading 1 |
| same file, "shows the diff for a hand-edited phpunit.xml, asks, and keeps the edit on no" (now "... and keeps the edit on a rerun") | the `no` answer becomes `Left as it is: phpunit.xml`: with the edit held back there is nothing to ask | reading 1 |
| same file, "shows a diff for a hand-edited hook, asks, and keeps the edit on no" (now "... and keeps the edit on a rerun") | same | reading 1 |
| `tests/Setup/SetupCommandTest.php` "overwrites a hand-edited file only after the confirmation is yes" (now "... yes with --restore naming it") | a plain rerun leaves the guideline; the yes comes with `--restore=<guideline>` | reading 1 |
| same file, "shows the diff for a hand-edited guideline, asks, and keeps the edit on no" and "... .mcp.json Boost entry, asks, and keeps the edit on no" (both now "... and keeps the edit on a rerun") | the `no` answer becomes `Left as it is: <path>` | reading 1 |
| `tests/Profile/ProfileCiWorkflowTest.php` "does not touch a hand-edited workflow when the confirmation is declined" (now "... on a rerun") | same | reading 1 |
| `tests/Profile/ProfileRound3Test.php` "replaces the rewritten phpstan.neon only after the confirmation, and not when declined" (now "... only with --restore, and not on a plain rerun") | `Left as it is: phpstan.neon` for the `no` answer; `--replace=phpstan.neon` becomes `--restore=phpstan.neon` | readings 1 and 3 |
| `tests/Profile/YesMergesProjectValuesTest.php` lines 131, 133, 241, 248 | the hint and the second run name `--restore=phpunit.xml`: the second run is a rerun | reading 3 |
| `tests/Setup/SetupReviewFixesTest.php` "refuses to write a file that changed since the plan was built" (line 189) | `--replace` becomes `--restore` (a rerun) | reading 3 |
| `tests/Profile/SetupYesNeverReplacesTest.php` "replaces a file under --yes when its path is named with --replace", "replaces only the paths named with --replace", "replaces every path named when --replace is given more than once" (each now names `--restore`) | `--replace=` becomes `--restore=`: every run after the fixture's first is a rerun | reading 3 (AC192's `--replace` now holds on a first install only) |
| `tests/Profile/TestbenchOwnValuesTest.php` "leaves a testbench.yaml ... and replaces it under --replace" (now "... under --restore") | the second run, a rerun, names `--restore=testbench.yaml` | reading 3 |
| `tests/Profile/SetupBoostUpdateActionTest.php` "does not run the boost:update action without consent" (line 111) | the run passes `--no-interaction`, so `confirm()` never waits on stdin; it still exits non-zero with `Nothing written` | the full suite hung on this prompt |

Not amended: `tests/Profile/SetupDevelopmentDatabasePinTest.php` "changes a pin that names the development database after a yes at the prompt, and only that pin" runs on a first install, which keeps its prompt, and stays green unchanged. `tests/Setup/SetupReviewFixesTest.php` line 205 (`--replace=.mcp.json`) runs on a first install and stays green unchanged.
