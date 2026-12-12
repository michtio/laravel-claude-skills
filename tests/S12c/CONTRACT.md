# Gate contract: a package's first gate, build and review (pack side)

Slice S12c of the laravel-layer spec, pack side: the findings a package's S1 gate, build and review logged as rows 312 to 331 of the git-ignored `internal-docs/skills-gaps.md`. No new requirement: the rows are field findings against R1 and R2 (the pitfall references and testing notes), R8 (the setup and its docs), and R15 and R16 (agent and skill rules). The rulings below are the orchestrator's, pending the owner; where the gate writer had to choose, the contract says so.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes each row in `skills-gaps.md` with the commit that fixed it, or with this contract's section for a row that needs no pack change.

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_env_traits_and_names.py'
python3 -m unittest discover -s tests/gate -p 'test_lock_loops_and_builder_handoffs.py'
python3 -m unittest discover -s tests/gate -p 'test_package_config_and_component_notes.py'
ddev exec vendor/bin/pest tests/Profile/PestAwarePhpstanTest.php
sh scripts/check.sh
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
ddev exec vendor/bin/pest
```

## 1. Triage

Twenty rows: 19 need a pack change (b), 1 is not a pack issue (c), none is fixed already as a whole (a) and none is Craft pack only (d). Row 319 splits: its half (a) is already fixed (class a, fa1e31c), its half (b) needs a change; it is counted under (b).

| Row | Class | Where it is gated, or why not |
|---|---|---|
| 312 | b | Section 2.1 (gate writer), section 4.1 (testing note with the restore list) |
| 313 | b | Section 2.2 |
| 314 | b | Section 2.3 (gate writer), section 4.4 (docs), section 5 (setup) |
| 315 | b | Section 2.4 |
| 316 | b | Section 3.1 (one ruling with 326 and 329) |
| 317 | b | Section 2.5 |
| 318 | b | Section 2.6 |
| 319 | a and b | (a) fixed in fa1e31c: the gate writer (`The gate itself is run as --group=<id> ... not a word filter`), the planner (`Write gates as --group=AC8 ... never a word filter`) and testing.md (`Run gates as --group=<id> ... a plain --filter is a case-insensitive match`). (b) section 4.2: no orchestrator ruling names it; the gate follows the row's own proposed fix (see Open) |
| 320 | b | Section 3.2 |
| 321 | b | Section 3.3 |
| 322 | b | Section 3.4 |
| 323 | b | Section 4.3 |
| 324 | b | Section 4.3 (pitfall), section 3.5 (checker grep), one ruling with 328 |
| 325 | b | Section 4.3, one ruling with 330 |
| 326 | b | Section 3.1 (the builder half of row 316's ruling) |
| 327 | c | A learning with no cause found and no reproduction: a Larastan bootstrap error once, right after `ddev composer require` rewrote `bootstrap/cache`, gone on every rerun. Nothing in the pack caused or can prevent it; closed by the ruling as a learning, no pack change |
| 328 | b | Section 4.3 and section 3.5 (ruled with 324) |
| 329 | b | Section 3.1 (the reviewer half of row 316's ruling) |
| 330 | b | Section 4.3 (ruled with 325) |
| 331 | b | Section 4.1 |

Counts: (b) 19 rows (312 to 326, 328 to 331), (a) none as a whole row (319 (a) in part, fa1e31c), (c) 1 row (327, a learning), (d) 0.

## 2. Gate writer rules (`tests/gate/test_gate_writer_env_traits_and_names.py`)

A rule counts only when one line of `agents/laravel-gate-writer.md` carries all its operative words (tests/SkillContent/CONTRACT.md section 1).

1. Row 312: a line with `fresh app...`, `finally`, `env...`, `restor...` and `testing` (it points at the helper and its restore list in the `testing` reference). The existing line "env vars, `.env` and the `phpunit.xml` pins stay off limits" and the Rules line "Never make a test red or green by changing the environment" stay: they are pinned by `tests/gate/test_s9c_gate_writer.py` (row 47); the new line is the exception beside them, for an acceptance criterion about the environment itself.
2. Row 313: a line with `trait_exists`, `separate file` (or `separate test file`), `fatal`, and why (`whole run`, `the run`, `every test` or `all tests`): a double that uses a trait the slice adds is guarded by `trait_exists` or kept in a separate file, so a missing trait fails one test instead of the run.
3. Row 314: a line with `phpstan`, `your files` (or `your test files`, `your gate files`), `stub` and `missing` (run PHPStan on your own files with a passability stub, only missing-symbol errors may remain); and a line with `$this` and `pestphp/pest-plugin-phpstan` (write tests without `$this` unless the project requires the plugin).
4. Row 315: every line naming `gitleaks dir` has no `<your files>`, `<files>` or `<test files>` placeholder after it inside its code span, and at least one says one path per call (`one path`, `per path`, `per file`, `each file` or `for f in`). The `ddev exec gitleaks` line stays (pinned by `test_gate_writer_briefs_and_proofs.py`, rows 216 and 254).
5. Row 317: a line with `workbench/`, `tests/Support/` and `note` or `Constraints:`.
6. Row 318: a line with `API sketch`, `greenfield` or `public API`, `top`, `first` or `start`, and `contract`; and the hand-back's fenced block has a line starting `Names chosen: `.

## 3. Lock loops and builder hand-offs (`tests/gate/test_lock_loops_and_builder_handoffs.py`)

1. Rows 316, 326, 329 (one ruling): each of `resources/boost/skills/laravel-gated-build/SKILL.md`, `agents/laravel-builder.md` and `agents/laravel-reviewer.md` has a line with `loop`, `union` and `summary line`: the lock check may be one loop over the union of gate commits and paths, reported as one summary line. The skill's `## 2.` section also has a line with `test(gate): <slice id>` followed, inside the same code span, by `<path>`: one gate commit per file is accepted, so the `git log -1 --format=%s` check no longer fails on a per-file subject.
2. Row 320: the builder has a line with `laravel-gated-build`, `section 8` and `never` or `not` (it never runs the skill: it is the skill's section 8 fallback and follows its own agent file); the skill's frontmatter `when_to_use` line says `main session`. The gate writer chose this option of the ruling (the builder names the skill) over the other (briefs stop telling builders to load it): only the first is pinnable in the pack, since briefs are the orchestrator's.
3. Row 321: the builder's `## Checker gate` section has a line with `Checker: not run (caller forbids agents)`, naming the `caller` or `orchestrator` and the `lens`, `review` or `checker` it runs; and the skill has a line with `caller forbids agents` and `laravel-review-checker` (the main session starts the checker the builder could not).
4. Row 322: the builder's `## Revert-to-prove` section has a line with `view:clear`, `Blade` and `each` or `every`.
5. Rows 324 and 328 (checker half): `agents/laravel-review-checker.md` has a line with `grep`, `register` and `config(`.

## 4. Pitfalls, testing notes and docs (`tests/gate/test_package_config_and_component_notes.py`)

A pitfall counts when one line of a `laravel-pitfalls` reference carries it, the reference keeps its Gap line, and its `## <stem>` section of the git-ignored `internal-docs/pitfall-sources.md` cites the row (`skills-gaps row N`, or `skills-gaps rows ..., N`), checked where `internal-docs/` exists. A testing note goes in `references/testing.md` under the same rules (`## testing`).

1. Testing notes: row 312, one line with `Application::create`, `finally`, `$_ENV`, `$_SERVER`, `Env::enablePutenv()`, `Container::setInstance(`, `Facade::clearResolvedInstances()` and `Facade::setFacadeApplication(` (the restore list, below); row 331, a line with `inline`, `@var` and `invalid`.
2. Row 319 (b): a testing note with `web`, `app key` (or `app.key`, `APP_KEY`) and `phpunit.xml`.
3. Pitfalls (any reference; package-authoring.md is the natural one): row 323, a line with `laravel: ./`, `testbench`, `publish` and `config`; row 324, a line with `another package`, `register()` and `nested`, `shallow` or `array_merge`, and a line with `non-default` and `sibling`, `nested` or `other` `key(s)`; row 328, a line with `booting(`, `validat...`, `forward` and `same`; row 330, a line with `constructor`, `props`, `render()` and `service` or `attribute`; row 325, a line with `exists()` and `view-string`.
4. Row 314 (docs): docs/profile.md's `## PHPStan` section has a line with `pestphp/pest-plugin-phpstan` and `tests`.

The restore list (row 312, from a package's helper on testbench-core 11): `Foundation\Application::create(null, null, ['extra' => ['providers' => [...], 'env' => [...], 'dont-discover' => ['*']]])` leaves the variables in `$_ENV` and `$_SERVER`, calls `Env::disablePutenv()` and re-enables it only on terminate, and makes the fresh app the container instance and the facade root. So the helper, in a `finally`: unsets each key it set from `$_ENV` and `$_SERVER`, calls `Env::enablePutenv()`, `Container::setInstance($testApp)`, `Facade::clearResolvedInstances()` and `Facade::setFacadeApplication($testApp)`, where `$testApp` is the test's own application.

## 5. Row 314 (setup): Pest support for a package's tests (`tests/Profile/PestAwarePhpstanTest.php`)

The ruling offered two options; the gate writer chose Pest's PHPStan plugin and pins it. Why not `tests` left out: a fresh package has an empty `src`, and PHPStan then fails with `No files found to analyse` (probed: exit 1 with only an empty `src` in `paths`, PHPStan 2.3.7); `tests` is in the paths for that reason (tests/S9b/CONTRACT.md section 4), and the locked `S9bPackageSkeletonTest.php` and `S9bRound3Test.php` pin `['src', 'tests']`, `['tests']` and `['src', 'tests', 'workbench/app']`. The plugin (`pestphp/pest-plugin-phpstan` 5.3.1, type `phpstan-extension`, Pest 5 and PHPStan 2.2.5 or later; https://github.com/pestphp/pest-plugin-phpstan, `extension.neon` on the 5.x branch) registers `TestClosureThisTypeExtension` and `TestCallMethodsClassReflectionExtension`, which type `$this` in test closures as the test case. The setup never installs a package, so it includes the plugin when the package requires it and says so when it does not.

1. A Pest package on Larastan that requires `pestphp/pest-plugin-phpstan`, without `phpstan/extension-installer`: the written `includes` is exactly `vendor/larastan/larastan/extension.neon`, `vendor/michtio/laravel-claude-skills/extension.neon`, `vendor/pestphp/pest-plugin-phpstan/extension.neon`, in that order; exit 0; paths `['src', 'tests']`.
2. Green by design: with `phpstan/extension-installer` as well, no `includes` key and no `extension.neon` in the file (the installer includes the plugin through its `extra.phpstan.includes`).
3. Adding the plugin after an applied run: `--check` shows the added include line (`+    - vendor/pestphp/pest-plugin-phpstan/extension.neon`), plans `phpstan.neon` (and the setup manifest, nothing else), exits 1, and says nothing about `edited by hand`.
4. Green by design today, kept: a rerun with the plugin included is `No changes`, exit 0.
5. Without the plugin, while the written `phpstan.neon` analyzes `tests`: exactly one printed line (an output line that does not start with `+`, `-`, `@` or a space) naming `pestphp/pest-plugin-phpstan`, and it names `tests`; on the first `--yes` run (exit 0) and on `--check` of a set-up package (exit 0, `No changes`: a notice, not a finding). The paths stay `['src', 'tests']`.
6. Green by design: no printed line naming the plugin when it is required, nor for an app (whose paths never hold `tests`).

Not pinned: an app that requires the plugin, a project with its own PHPStan config (left alone), the line's wording beyond the two names.

## 6. Constraints

- Locked lines the new rules sit beside, not in place of: builder "Write one literal command per gate commit, never a loop or a variable" (`test_s9c_builder.py`, row 66) and "literal `git cat-file -e <gate commit>:<path>`" (`test_builder_consolidation_and_proofs.py`, row 222); gate writer "env vars, `.env` and the `phpunit.xml` pins stay off limits" (`test_s9c_gate_writer.py`, row 47) and the `ddev exec gitleaks` line naming the host (`test_gate_writer_briefs_and_proofs.py`). Keep each line and its words; add the union loop, the environment exception and the one-path form as their own lines or within them.
- The includes pins of `ProfileLevelTest.php` and `ProfileRound3Test.php` (exactly Larastan then the pack) hold for projects without the plugin: the plugin's include is appended only when it is required.
- Changing the gated-build skill's `when_to_use` changes its listing: `scripts/lexical_route.py` (in check.sh) must still hold the ranks in `evals/routing-baseline.json`, the listing must stay under 1300 characters and the body under 12 KB (`validate-skills.sh`). The agent files stay under the 48 KB startup budget and the checker under 16 KB (`agent_budget.py`).
- Every Illuminate class and method a skill or agent names must exist in the pinned framework (`laravel_source.py`): `Env::enablePutenv()`, `Container::setInstance()`, `Facade::clearResolvedInstances()`, `Facade::setFacadeApplication()` and `Factory::exists()` do; check any other name you add.
- Behaviour cases in `evals/behavior-sets` pin text (`facts_check.py`): an edit to a pinned line must keep the pinned text.

## 7. Open

- Row 319 (b) has no orchestrator ruling; the gate follows the row's proposed fix (a testing note). Confirm or cut.
- Row 314: the plugin over leaving `tests` out is the gate writer's choice, for the reasons in section 5. The plugin itself was not installed or run here (the setup only writes config); its `$this` typing is read from its `extension.neon`, not probed.
- Row 320: the option chosen (the builder names the skill) is the gate writer's.

## 8. Proofs

- Red on develop (b1589c4), each for its missing line or behaviour: the 28 Python cases (8, 10 and 10 per file) fail on their own assertion (`no single paragraph or bullet states: ...`, the `gitleaks dir ... <your files>` match, the missing `Names chosen:` line, `when_to_use` without `main session`). In PestAwarePhpstanTest, four cases fail on new content (the includes list without the plugin; no `+    - vendor/pestphp/pest-plugin-phpstan/extension.neon` line; `actual size 0 matches expected size 1` for the notice, twice) and four pass by design (5.2, 5.4, 5.6).
- Passable: with backed-up copies of the four agent files, the gated-build skill, testing.md, package-authoring.md, the git-ignored pitfall-sources.md, docs/profile.md and `src/Setup/Planners/PhpstanPlanner.php`, a mutation (one line per rule in the agent and skill files, the notes and pitfalls, source rows citing the rows, the docs line, and in the planner: the plugin's include appended when it is required and `tests` is in the paths, and `notice()` returning one line naming the plugin and `tests` when it is not) turned every new case green; the whole Pest suite passed (799 tests). The whole unittest suite under it failed only on the mutation's own shortcuts, which are constraints for the builder (section 6): the skill body went to 12521 bytes (max 12288; the skill has about 200 bytes of headroom today), and `phpstan analyse` and `analyses` tripped the US spelling check of `test_s9b_project_files.py` (it scans the builder, checker and gate writer agents, README.md and docs/profile.md; write `analyze`, which PHPStan accepts as an alias). Files restored, each `cmp` clean, `git status` showing only the gate files.
- PHPStan on the gate's own PHP file (`ddev exec vendor/bin/phpstan analyze --level=8 -c phpstan.neon.dist tests/Profile/PestAwarePhpstanTest.php`): 20 errors, every one from `$this` on the test case (`TestCall::setupRun()`, `project()`, `diffPaths()`, and the unresolvable type that follows on line 118); the suite's helpers live on the base case, as in every other `tests/Profile` file (`S9bPackageSkeletonTest.php` has 25 of the same), and this repository's PHPStan config analyzes `src` only. No other error.
- Secret scan, one path per call: `ddev exec gitleaks dir --no-banner <file>` on each gate file, each `no leaks found` with the scanned size matching the file.
- Suite on the gate tip: `sh scripts/check.sh` passes. `ddev exec vendor/bin/pest`: 4 failed, 795 passed (the four cases above). `python3 -m unittest discover -s tests/gate`: 1038 run, 29 failures: the 28 new cases, and `test_s3.RuleSuite.test_pest_phpstan_filter_is_green`, which runs `pest --filter=PHPStan` and so picks up `PestAwarePhpstanTest.php` (a case-insensitive name match); it goes green with section 5.

## 9. Gate commits

One commit per file, subjects `test(gate): laravel-layer S12c <path>`: f114b2f (tests/gate/test_gate_writer_env_traits_and_names.py), c27a518 (tests/gate/test_lock_loops_and_builder_handoffs.py), 24c6519 (tests/gate/test_package_config_and_component_notes.py), c584e3b (tests/Profile/PestAwarePhpstanTest.php), then this contract. The lock check may run as one loop over the union of these commits and paths (the ruling of section 3.1).
