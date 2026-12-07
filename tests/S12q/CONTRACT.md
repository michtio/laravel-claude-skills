# Gate contract: field learnings from two packages' S13, S14 and S21 rounds and the skills delivery

Slice S12q of the laravel-layer spec. Gaps rows 462 to 476 and the setup half of row 434: eight pitfall items and a register row, nine gate writer rules, two planner rules, three orchestrator lines, a setup `boost:update` action and version line, a runner guideline line and a docs note. New requirements R79 to R85 with AC163 to AC188 (PRD, decisions log 2026-11-30). Every choice below is the orchestrator's; the slice and its design choices are approved by Michael (decisions log, 2026-11-30).

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes rows 462 to 476 in `skills-gaps.md` with the commit that fixed them (status cell edited in place, the file never rewritten; rows 474 to 476 have no status cell yet, so it appends one), and closes row 434's open half as met, with the reason in the plan block.

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_throttle_reservations_post_commit_effects_engine_args_and_clocks.py'
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_throttle_racers_side_effects_git_refs_and_lock_engines.py'
python3 -m unittest discover -s tests/gate -p 'test_planner_orchestrator_absence_greps_callers_and_skill_refresh.py'
ddev exec vendor/bin/pest tests/Profile/SetupBoostUpdateActionTest.php tests/Profile/SetupInstalledPackVersionTest.php tests/Profile/RunnerOrphanedRunsDockerTopTest.php tests/Profile/RunnerOrphanedRunsTest.php tests/Profile/InstalledSkillsCheckTest.php tests/Profile/LocalCiWorkflowTest.php
sh scripts/check.sh
ddev exec vendor/bin/pest
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run (`test_benchmark` compares the checkout before and after), and with no scratch worktree inside the checkout.

## 1. Criteria and their tests

| AC | Req | Row | Test |
|---|---|---|---|
| AC163 | R79 | 474 | pitfalls file, `ThrottlesReserveBeforeTheCheck` |
| AC164 | R79 | 474 | pitfalls file, `ThrottleRacersMixInACorrectCode` |
| AC165 | R79 | 475 | pitfalls file, `PostCommitSideEffectsAreContained` |
| AC166 | R79 | 476 | pitfalls file, `PerEngineScriptsPassExtraArguments` |
| AC167 | R79 | 463 | pitfalls file, `SensitiveParameterStopsAtYourFrames` |
| AC168 | R79 | 463 | pitfalls file, `QrWriterDefaultsToLevelL` |
| AC169 | R79 | 466 | pitfalls file, `PublishedTranslationsInTestbench` |
| AC170 | R79 | 471 | pitfalls file, `CookiesNeedAClockNearRealTime` |
| AC171 | R80 | 474 | gate writer file, `ThrottleRacersCarryACorrectCode` |
| AC172 | R80 | 475 | gate writer file, `SideEffectsGetAThrowingListener` |
| AC173 | R80 | 476 | gate writer file, `PerEngineArgumentsAreProvenFirst` |
| AC174 | R80 | 464 | gate writer file, `GitReadingTestsAreProvenByRef` |
| AC175 | R80 | 465 | gate writer file, `ThrowawayAsACommitObject` |
| AC176 | R80 | 467 | gate writer file, `PlanGrepsAreCheckedAgainstTheGateFiles` |
| AC177 | R80 | 470 | gate writer file, `EachRunWritesItsOwnOutputFile` |
| AC178 | R80 | 473 | gate writer file, `LockMutationsNameTheirEngine` |
| AC179 | R80 | 473 | gate writer file, `InterleavePutsTheClockBack` |
| AC180 | R81 | 467 | planner file, `AbsenceGrepsAreScopedToTheCode` |
| AC181 | R81 | 472 | planner file, `PreconditionsListTheirCallers` |
| AC182 | R82 | 462 | planner file, `LibraryDependencyStepCommitsComposerJsonOnly` |
| AC183 | R82 | 469 | planner file, `InstalledSkillsAreCurrentBeforeEachBuild` |
| AC184 | R82 | 468 | planner file, `SetupRerunsRunThroughTheLocalRunner` |
| AC185 | R83 | 469 | `tests/Profile/SetupBoostUpdateActionTest.php` (9 cases) |
| AC186 | R83 | 469 | `tests/Profile/SetupInstalledPackVersionTest.php` (7 cases) |
| AC187 | R84 | 470 | `tests/Profile/RunnerOrphanedRunsDockerTopTest.php` (2 cases) |
| AC188 | R85 | 468 | planner file, `LocalRunnersEvaluateTheVarsFallbackForm` |

"Planner file" is `tests/gate/test_planner_orchestrator_absence_greps_callers_and_skill_refresh.py`: it holds the planner rules, the orchestrator lines and the docs note, the prose rules that are not pitfalls or gate writer lines. Row 434's setup half has no criterion (it closes as met, no behavior added).

## 2. Pitfalls and the register row (`tests/gate/test_pitfalls_throttle_reservations_post_commit_effects_engine_args_and_clocks.py`, R79)

Each pitfall case reads the first line over the laravel-pitfalls references in file order that matches its leading patterns, then asserts the rest; the reference keeps its Gap line and its `internal-docs/pitfall-sources.md` section cites the row (checked where internal-docs/ exists).

1. AC163 (474): leading `reserv` and `throttl`; also `atomic`, `before the check`, give(s)/giving/return(s)/release(s) ... `back` (or `back` ... `on a pass`), `pass`, `burst` or `concurrency`, `guesses per window`, `never` ... count ... `after the check`.
2. AC164 (474): leading `correct code` and `racer`; also `burst`, `held` ... `limit`, `throttled`, `wrong code(s)` with `only`, `green`.
3. AC165 (475): leading `commit` and `throwing listener`; also `sync`, `one-time code(s)`, a session end, `audit record`, `all-or-nothing`, `complet...` ... `record`, `one throwing listener` ... `side effect` (or `each side effect`, `per side effect`).
4. AC166 (476): leading `test:<engine>` or `per-engine composer script`, and `argument(s)`; also the literals `--filter`, `` `--` ``, `Tests:`, `vendor/bin/pest -c`; `Pest`, `probe`, `silent`, `never`.
5. AC167 (463): leading `SensitiveParameter` and `vendor`; also `you own`, `secret`, `trace`, rethrow ... `previous` (or without ... previous), `accept`, `document`.
6. AC168 (463): the register row `bacon/bacon-qr-code`, five cells, Use `use` or `depends`; Reason or Conditions name `writeString`, level L as the default, `ErrorCorrectionLevel::M()`, `explicit`; the checked date is 2026-11-30 or later (the decision day, tighter than the helper's 2026-11-27 floor).
7. AC169 (466): leading `lang_path('vendor/`; also `namespace override` (or `override path`), `setLoaded([])`, `lang/vendor`, `fallback_locale`, `green by design`.
8. AC170 (471): leading `frozen`/`freez...` and `cookie(s)`; also `isCleared()`, `time()`, `guest`, `near real time`, `never` ... `fixed`.

The plan's suggested homes are not pinned: any reference file carries the line. The `queued-payloads.md` link of row 463 and the pitfall-sources rows are the builder's; only the source row of each pitfall is checked.

## 3. Gate writer (`tests/gate/test_gate_writer_throttle_racers_side_effects_git_refs_and_lock_engines.py`, R80)

Each rule is the first line of `agents/laravel-gate-writer.md` with its leading patterns.

1. AC171: `throttle` and `correct code`; also `racer`, `burst`, `held` ... `limit`, `throttled`, `wrong code(s)` with `only`, `count` ... `after the check`.
2. AC172: `throwing listener`; also `each side effect` (or `per side effect`), `after a commit` or `after the commit`, `all-or-nothing`, `complet...` ... `record`.
3. AC173: `test:<engine>` or `per-engine composer script`, and `arguments`; also `--filter`, `Tests:`, the literal `vendor/bin/pest -c phpunit.<engine>.xml`, `contract`.
4. AC174: `DDEV worktree` and `git`; also `.git`, `host path`, `container`, `--ref` or `ref-based` or `main checkout`, `never` ... `only`, `Passability:`.
5. AC175: `commit-tree`; also `GIT_INDEX_FILE`, `read-tree`, `hash-object -w`, `write-tree`, `one checkout`, `sha`, `CI gate`, `never` ... `pushed`, `branch`.
6. AC176: `plan grep` and `gate files`; also `before locking`, `message`, `never` ... `writ...`, `forbidden token`.
7. AC177: `output file(s)` and `run(s)`; also `its own` (or each ... own), `never reus...`, `leftover`, `runner guideline`.
8. AC178: `lock mutation` and `engine`; also `contract`, `PostgreSQL`, `MySQL` or `MariaDB`, `next-key` or `READ COMMITTED`, `green`.
9. AC179: the line that exists today (`interleave(s)` and `second consume`); also `inner`, `clock`, put(s)/putting/restor... ... `back` (or `restor...`), `outer`, `differ...`. Extends that line; a second copy fails because the first match is the old line.

## 4. Planner, orchestrator and docs (`tests/gate/test_planner_orchestrator_absence_greps_callers_and_skill_refresh.py`, R81, R82, R85)

1. AC180 (`agents/laravel-planner.md`): `find(s) nothing`; also `src`, `resources`, `gate files`, `failure message`.
2. AC181 (planner): `precondition` and `earlier slice`; also `locked test(s)`, `caller(s)`, `amendment`, `helper`, `slice block`, `before the gate`.
3. AC182 to AC184: the first line over `laravel-gated-build/SKILL.md`, then `references/*.md` in name order without `as-builder.md` and `builder-procedures.md`, in a reference SKILL.md names (the S12p helper): AC182 `dependency step` and `composer.lock`, also `composer.json`, `library` or `package`, `ignor...`, `never` ... `force`; AC183 `installed skills` and `build`, also `composer update`, `boost:update`, `--check`, `before each build`, `if present`; AC184 `setup rerun` and `local runner` (or `local CI runner`), also `workflow`, `before ... commit`.
4. AC188 (`docs/profile.md`): inside the `### Local runs...` section, the first line with `vars.` and `||`; also `unset` ... `empty`, `literal`, `act`, `GitHub`, `gap`, and the gap is the runner's (`runner's gap`, or `gap` and `runner` near each other).

## 5. Setup (Pest, R83, R84; `tests/Profile/`)

1. AC185 (`SetupBoostUpdateActionTest.php`): for an app with `laravel-pitfalls` (and `laravel-gated-build`) copied into `.claude/skills/` and files made stale, `--check` prints exactly one `Run:` line that mentions `boost:update`, however many files or skills differ (`php artisan boost:update`); the line is the runner's form for host app, DDEV app, host package (`env APP_DEBUG=true php vendor/bin/testbench boost:update`) and DDEV package; with `--yes` the action runs (`Ran php artisan boost:update`; the fixture's `artisan` is an empty marker, so the command succeeds and rewrites nothing) and the setup still writes no installed file itself (R4); a run with no `--yes` and no TTY plans the action but runs nothing (`Nothing written`, no `Ran` line, non-zero exit). Green by design: the two no-action cases (every installed skill current; Boost installed none of the pack skills) keep today's behavior: no `boost:update` line, `No changes`, exit 0.
2. AC186 (`SetupInstalledPackVersionTest.php`): a `vendor/composer/installed.json` (Composer 2 shape, `packages` list, `source` and `dist` references) holds the pack at `dev-develop` or `dev-feature/field-learnings`: exactly one output line contains `composer update michtio/laravel-claude-skills`, the version, the source reference (the full reference or its first seven characters), and the runner's `boost:update` form; no HTTP request is sent (`Http::fake()` then `assertNothingSent()`). At `1.2.0` the line names the version and neither the reference nor its first seven characters. The four runner forms are checked on the version line with `--check`.
3. AC187 (`RunnerOrphanedRunsDockerTopTest.php`): for the `app` and `package` fixtures on DDEV, after `claude-skills:setup --yes`, the one guideline line matching `orphan` (the line AC133 pins) contains `docker top`, `ddev-fixture-web` (the fixtures' DDEV project is `fixture`, no `<project>` placeholder left), `-eo args`, `can miss`, `docker exec -u root` and `pkill`.

## 6. Constraints

- Every existing locked pin stays green. No amendment is needed: AC5, AC11, AC35, AC47, AC125, AC133, AC146, AC156 and AC158 are untouched by the patterns above (section 8: no new failure in the probe).
- Gate writer first-match pins: the AC171 to AC178 leading patterns match no line today; AC179 takes the single-use interleave line (line 86 of the agent file); the other interleave lines do not carry `second consume`. A new line must not take an earlier pin's first match (the probe of section 8 placed all eight new lines at the end of the file, and the full gate suite showed no new failure).
- Pitfall first-match pins: AC163 to AC170 leading patterns match no line today; the new lines may sit in any reference. `SensitiveParameter` is already on `queued-payloads.md` (line 21) and `testing.md` (lines 60 and 61), none with `vendor`; keep `vendor` out of those lines, or AC167 takes the first one.
- Orchestrator: AC123, AC124, AC132, AC145 and AC158 take their first match over the same file list; the AC182 to AC184 lines carry none of those pairs (`checkout` plus `resum...`, `sibling` plus `consumer`, `brief` plus `per-engine`, `brief` plus `return type`, `rerun` plus `manifest`). AC184's line must not carry `rerun` plus `manifest` (that is AC158's line): say `setup rerun` and the runner, and keep the manifest wording on AC158's line.
- Runner guideline: the AC187 additions go on the one `orphan` line (AC133 stays green: its `ddev exec "ps -eo pid,args"`, `background`, `stop`, `pest`, `kill` and `next run` stay); no new guideline line may match `orphan`. No new Pest description names PHPStan (`test_s3.py` filters on it).
- Setup: the version line is printed on every run and is not an action; the action is planned through an `ActionPlanner` and shown as a `Run:` line. A stale installed skill still fails `--check` (existing InstalledSkillsCheckTest stays green: it asserts exit code and the names, not the absence of an action).
- Budgets: the builder adds nothing (AC125, startup 42625 of 43008); every agent under 48 KB (gate writer 36386 plus this slice's lines).
- Spelling: US (`behavior`, never `behaviour`); test_s9b_project_files and test_s9c_owner_rules scan the agent files.
- Sources: each new pitfall's section in the git-ignored `internal-docs/pitfall-sources.md` cites its row (463, 466, 471, 474, 475, 476). Shipped text: no private project or package name, generic examples, no em dashes; the symbol check resolves every Illuminate symbol named, and non-Laravel symbols (`Writer::writeString`, `ErrorCorrectionLevel::M()`) need `scripts/data/symbol-allow.tsv` lines.

## 7. Not testable as written, or tested more loosely than the text

1. AC186 "no network call is made": proven only for Laravel's HTTP client (`Http::fake()` plus `assertNothingSent()`); a `curl` or stream call would not be seen. The reading from `vendor/composer/installed.json` is the only input the tests feed.
2. AC186 "source reference": the test accepts the full reference or its first seven characters (the AC does not say which).
3. AC185 "run with `--yes`": proven on the host app only. A DDEV or package form would run `ddev` or Testbench from the host test process; those forms are proven by the plan lines (`--check`), not by running them.
4. AC187 "the project's name filled in": proven with the fixtures' DDEV project name, `fixture`.
5. AC168 "a checked date": the date is checked against 2026-11-30 (the decision day), not an arbitrary date.
6. R79 pitfall items name homes ("suggested") and a link from `queued-payloads.md`: neither is an AC, so neither is tested; only the content, the Gap line and the source row are.
7. AC171 to AC179, AC180 to AC184: key facts only, never wording; the leading patterns are the AC's own nouns, so a builder that names them in one line passes.
8. Row 434: the row's setup half closes as met (package-owned sidecars); there is no behavior to gate.

## 8. Proofs

- Red on develop (2507c21) with the gate files in place: 23 Python cases (AC163 to AC184, AC188) and 16 of 18 Pest cases (AC185 to AC187), each on its leading assertion, never an import or a missing file: Python `no laravel-pitfalls reference has a paragraph or bullet that states: ...`, `no single paragraph or bullet states: ...`, `no line of laravel-gated-build (SKILL.md or an orchestrator reference it names) states: ...`, `register.md has no row for bacon/bacon-qr-code`, and for AC179 `Regex didn't match: '(?i)\binner\b' not found in '- A single-use gate also interleaves a second consume ...'`; Pest `Failed asserting that two arrays are identical` (no `boost:update` Run line), `Failed asserting that actual size 0 matches expected size 1` (no version line), `To contain: docker top`. The two Pest cases green by design are the no-action cases of AC185.
- Passable, proven by a throwaway implementation of every line in sections 2 to 5 (a scratch copy of the tree outside the checkout for the Python gates, with the git-ignored `pitfall-sources.md` row added; a minimal `ActionPlanner`, a version line and an orphaned-runs sentence in the checkout, reverted with `git status` clean afterwards, for the Pest files): the three Python files 23 of 23 green; the three new Pest files and RunnerOrphanedRunsTest, InstalledSkillsCheckTest and LocalCiWorkflowTest green (18 new plus 24 existing). The probe found one over-tight pattern in AC174 ("never only" as an exact phrase), loosened in a follow-up commit. The full Python gate suite ran in the scratch copy (no `vendor/` or git there, so 24 failures and 24 errors are environment, the same set in a baseline copy of the unmodified tree with the gate files): the probe added no failure to that set; the suite on the real committed tree is the builder's final run.
- Format: none (no Python formatter, no Pint in this repo); PHPStan's `paths` cover `src` only.

## 9. Gate commits

One commit per file, subjects `test(gate): S12q <path>`: ee4832e (tests/gate/test_pitfalls_throttle_reservations_post_commit_effects_engine_args_and_clocks.py), 38783a9 and f6fc09c (tests/gate/test_gate_writer_throttle_racers_side_effects_git_refs_and_lock_engines.py, the second loosens one pattern), 93e7994 (tests/gate/test_planner_orchestrator_absence_greps_callers_and_skill_refresh.py), 16f33f8 (tests/Profile/SetupBoostUpdateActionTest.php), bf6bb4f (tests/Profile/SetupInstalledPackVersionTest.php), 10a96a3 (tests/Profile/RunnerOrphanedRunsDockerTopTest.php), then this contract.
