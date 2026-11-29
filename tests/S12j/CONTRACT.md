# Gate contract: release lines for packages, builder consolidation, PHPUnit env pins

Slice S12j of the laravel-layer spec. Three parts: a consolidation of the builder's startup (49151 of 49152 bytes on develop, e622059, so the next rule cannot fit), the release lines for packages (gaps row 397, Michael's ruling 2026-11-29) and a pitfall on PHPUnit `<server>` pins against a per-engine run (gaps row 398). New requirements R43 (builder headroom), R44 (release lines) and R45 (PHPUnit pins pitfall) with AC68 to AC80 (PRD, decisions log 2026-11-29). Michael's ruling is quoted in the decisions log; every other choice below is the orchestrator's, pending Michael, and where the gate writer chose, the contract says so.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes rows 397 and 398 in `skills-gaps.md` with the commit that fixed them (status cell edited in place, the file never rewritten).

Run, from the repo root:

```
ddev exec vendor/bin/pest tests/Profile/PackageReleaseLinesTest.php
ddev exec vendor/bin/pest --group=R44
python3 -m unittest discover -s tests/gate -p 'test_builder_startup_headroom.py'
python3 -m unittest discover -s tests/gate -p 'test_release_lines_docs.py'
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_phpunit_server_pins_and_engine_runs.py'
sh scripts/check.sh
ddev exec vendor/bin/pest
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run (`test_benchmark` compares the checkout before and after). Pest groups: `R44`, `AC71` to `AC76`. The Python files carry their ACs in their class docstrings.

## 1. Triage and design choice

| Part | Requirement | Design |
|---|---|---|
| Budget | R43, AC68 to AC70 | Consolidate agents/laravel-builder.md (and, where it helps, the preloaded laravel-pitfalls SKILL.md) until the builder's startup is at most 46080 bytes (3 KB headroom), with no amendment of any locked agent or skill pin. The builder decides what to cut; section 2 names the candidates. One added builder line points at the `testing` reference before writing or running tests, so a test rule moved there stays reachable |
| Row 397 | R44, AC71 to AC78 | When the profile sets no `branches`, the setup computes the default by kind: a package gets `develop` and `v<major>`, an application keeps `develop`, `uat`, `production`. The settings print shows that effective default, the workflow follows it, docs/profile.md and the README carry the default per kind and the package release flow |
| Row 398 | R45, AC79, AC80 | A pitfall item (two bullets or one line each) in a laravel-pitfalls reference, environments.md being the natural home (DDEV and engines), with its source row. No change to the setup's `<server>` twins or to `laravel.test_pins` (section 6) |

### Stack evidence, row 398

Pinned versions (composer.lock): phpunit/phpunit 13.4.7, vlucas/phpdotenv v5.8.1, laravel/framework v13.44.1.

- `vendor/phpunit/phpunit/src/TextUI/Configuration/PhpHandler.php`: `handle()` sets server variables before env variables (lines 48 and 49). `handleServerVariables()` (lines 132 to 137) assigns `$_SERVER[$name] = $value` unconditionally (line 135). `handleEnvVariables()` (lines 154 to 176) calls `putenv()` only when `$force` or `getenv($name) === false` (lines 166 to 168) and writes `$_ENV` only when `$force` or `$_ENV[$name]` is unset (lines 172 to 174); it never touches `$_SERVER`. The row's line numbers (122, 138 to 147) are from another phpunit version.
- `vendor/vlucas/phpdotenv/src/Repository/RepositoryBuilder.php`: `DEFAULT_ADAPTERS` (lines 25 to 28) is `ServerConstAdapter` then `EnvConstAdapter`; `ServerConstAdapter::read()` reads `$_SERVER` (src/Repository/Adapter/ServerConstAdapter.php line 42).
- `vendor/laravel/framework/src/Illuminate/Support/Env.php`: the repository is `createWithDefaultAdapters()` (line 79), with `PutenvAdapter` added after them (line 82), immutable (line 89). So Laravel reads `$_SERVER` first, then `$_ENV`, then `getenv()`.
- The PHP CLI fills `$_SERVER` from the process environment (the container's `variables_order` is `EGPCS`, checked with `ddev exec php -r`). Precedence for a Laravel app under PHPUnit: a `<server>` pin, then the process env, then a forced `<env>` pin, then an unforced one.
- The setup itself writes both halves of the trap: `PhpunitPlanner::SERVER_TWINS` gives `DB_CONNECTION` and `DB_DATABASE` a `<server>` twin (src/Setup/Planners/PhpunitPlanner.php line 89), and `DdevDatabasePlanner` writes `DB_HOST=db` into `.ddev/config.claude-skills.yaml`'s `web_environment` for a package on the DDEV test database (src/Setup/Planners/DdevDatabasePlanner.php line 109). On a setup-owned phpunit.xml the builder's own rule (no hand edit of a setup-owned file) leaves the per-engine `-c` configuration as the fix a project can apply; the pitfall line may say so.

## 2. Consolidation (`tests/gate/test_builder_startup_headroom.py`)

1. AC68: the builder file plus the SKILL.md of each skill its `skills:` frontmatter preloads, counted by importing `scripts/agent_budget.py` (`parse_frontmatter`, `as_list`, `BUDGET`), is at most 46080 bytes. Red on the gate tip: `builder startup is 49151 of 49152 bytes, 1 bytes free; at least 3072 bytes must stay free`.
2. AC69: every other agent is at least 1024 bytes under its own budget (16 KB for a checker, else 48 KB). Green by design: it keeps today's state, so the consolidation cannot move bytes into the preloaded SKILL.md at the checker's or another agent's cost.
3. AC70: one line of agents/laravel-builder.md carries `` `testing` `` (optionally `reference`, or `references/testing.md`), `laravel-pitfalls`, `before` and a `writ...`/`run...` word followed within 60 characters by `test`/`tests`. Red: `no single paragraph or bullet states: read the `testing` reference of laravel-pitfalls before writing or running tests`. Today line 160 names the `testing` reference of `laravel-pitfalls` without `before`; line 16 has `before` but `testing-best-practices`, which the pattern does not take.

### Budget status (develop, e622059)

`python3 scripts/agent_budget.py`, startup bytes against the budget:

| Agent | Startup | Budget | Free |
|---|---|---|---|
| laravel-builder | 42646 + 6505 (laravel-pitfalls SKILL.md) = 49151 | 49152 | 1 |
| laravel-review-checker | 7570 + 6505 = 14075 | 16384 | 2309 |
| laravel-reviewer | 25216 + 6505 = 31721 | 49152 | 17431 |
| laravel-reviewer-deep | 31665 | 49152 | 17487 |
| laravel-gate-writer | 30273 | 49152 | 18879 |
| laravel-debugger | 12516 + 6505 = 19021 | 49152 | 30131 |
| laravel-planner | 10883 + 4031 (laravel-package-verdicts SKILL.md) = 14914 | 49152 | 34238 |

Only the builder is near its budget; the checker is next (2309 bytes), and it preloads the same SKILL.md.

### Consolidation candidates (the builder chooses; nothing here is ruled)

How the probe read the pins: in a scratch worktree of e622059, each non-blank line of agents/laravel-builder.md (lines 8 to 280) was deleted on its own and every gate file that reads the builder or scans all agents was run (30 files naming `laravel-builder` plus test_s8_round3, test_first_install_docs, test_handback_check, test_s4, test_s9, test_stores_sessions_naming_and_audits and test_skill_content_hygiene; test_release_evals, 21 s a run, only in the final probe). 147 lines are pinned (their deletion turns at least one locked test red), 70 lines (9575 bytes) are not. "Not pinned" means no single pin needs that line alone: a line can still be half of a pin another line also satisfies, so cut sets are checked together (section 7), and a line that carries a rule the builder must follow (the lock check commands on lines 113 and 114, the Skills trigger on line 16) is not a cut just because no test reads it.

1. Duplicates inside the builder (cut one copy):
   - line 40 (No subagents, 195 bytes) restates the Checker gate's cap line (line 187, pinned) and the gate writer and checker starts;
   - line 59 (Values, 134) restates the hand-back's `Values chosen:` line; line 61 (Report per R id, 121) the per-R-id table and the closing line 280; line 37 (Learnings, 185) the hand-back's `Learnings:` line (pinned elsewhere by the hand-back template, not by line 37);
   - line 51 (Spec gate intro, 240) restates line 53 (Refuse to start, pinned);
   - lines 113 and 114 (the two lock check commands) appear again in the hand-back's `Lock check:` line 259; keep one full copy;
   - line 152 (A gate is "I ran it", 267) restates the Build intro (line 135) and the closing line 280.
2. Rules that also live in a reference or skill the builder loads on demand (move or cut, keep a pointer):
   - line 161 (one `--group=` flag per id, 282 bytes, pinned by test_group_flags_and_sibling_worktrees) duplicates `laravel-pitfalls/references/testing.md` line 15; it is pinned, so it may only be shortened to the pinned words, never removed;
   - line 160 (names and groups, 270, pinned by test_readable_test_names) already points at the `testing` reference; the AC70 line can be this line rewritten, if it keeps every word the row's pin reads;
   - line 226 (docs claims and README proof mapping, 374, not pinned) repeats R7 and `laravel-pitfalls/references/docs-claims.md`;
   - line 183 (Reuse before writing, 448, not pinned) is Boost's `laravel-best-practices` territory; the `Reuse:` hand-back line stays;
   - line 14 (Versions first, 133) and line 17 (Tools over shell, 132) restate Boost's guideline and the harness's tool rules.
3. Wording that can move to a reference the builder reads when relevant (one pointer line stays):
   - lines 230 to 233 (Manual checks, 546 bytes for the body) to a gated-build reference (`resources/boost/skills/laravel-gated-build/references/report.md` already holds hand-back material);
   - line 171 (Simplification pass, 473) and lines 237 to 245 (Consolidation mode, partly pinned: only 239 and 245 are free) can be shortened;
   - the Build layer table rows (lines 139 and 142 to 147, about 580 bytes, none pinned alone) can be shortened to the layers whose gate is not obvious;
   - line 32 (Checkout depth, 244), line 38 (Shared state, 142), line 39 (Output density, 163), line 69 (static baseline, 180) and line 9 (opening sentence, 150).
4. The preloaded laravel-pitfalls SKILL.md (6505 bytes, counted for the builder, the debugger, the reviewer and the checker): the Index table's "Read when" cells can be shortened; `sh scripts/check.sh` (listing budget, index links, gap lines) and test_s1, test_s5, test_s11_eval_tools, test_release_evals and test_skill_content_hygiene read it. If row 398 adds an Index trigger, it costs bytes here.

Headroom arithmetic: the probe set of section 7 freed 3369 builder bytes net of the added AC70 line, leaving a startup of 45782 bytes against the 46080 limit. Rewriting pinned lines tighter (lines 189 at 954 bytes, 97, 101, 118 and the Environment bullets) is allowed when every pinned word stays on the same line.

## 3. Release lines

### Setup (`tests/Profile/PackageReleaseLinesTest.php`, Pest, groups R44 and AC71 to AC76)

A package for this rule is a project the setup already detects as `Kind::Package` (orchestra/testbench required and a `workbench/` directory, `Project::detect`, src/Setup/Project.php line 179) or one whose composer.json `type` is set and is not `project`. The major is the integer before the first `.` of composer.json `version`, else of the highest version tag in version order (`v2.1.0` or `2.1.0`, a pre-release suffix allowed), else 1.

1. AC71: the package fixture, host and DDEV, `ci` on, no `branches`, no `version`, no git: the workflow pushes on exactly `develop`, `v1`; the setup exits 0 and prints `branches: develop, v1 (default)`; a `--check` rerun prints `No changes` and exits 0.
2. AC72: composer.json `version` `2.3.0` gives `develop`, `v2`; `1.0.0-beta.2` gives `v1`; `10.0.0` gives `v10`; `3.0.0` with a tag `v2.0.0` gives `v3` (the version wins).
3. AC73: no `version`; a git repository (`git init -b develop`, one empty commit per tag group): `v1.4.0` then `v2.0.0` gives `v2`; `v9.1.0` and `v10.0.0` on one commit give `v10` (text order would give `v9`); `3.2.0` gives `v3`; `v3.0.0-beta.1` gives `v3`; only `nightly` gives `v1`.
4. AC74: the package fixture with orchestra/testbench and `workbench/` removed, `type` `library` or `symfony-bundle`: `develop`, `v1`. The app fixture, `type` `project`: `develop`, `uat`, `production` (green by design, the paired must-still-be-caught row).
5. AC75: a package profile listing `develop`, `develop-v2`, `v2`, `staging`, `uat`, `production` is accepted and pushed in that order; adding `main` or `Master` at index 2 is refused (`Invalid profile .ai/skills-profile.json: laravel.branches.2`) and no workflow is written. Green by design: the validator accepts every valid branch name today and refuses main and master in any case.
6. AC76: a package (version `1.4.0`) whose profile lists `develop-v2`, `v2` pushes on exactly those and prints `branches: develop-v2, v2 (profile)`. Green by design: the profile list already replaces the default.

Red on the gate tip, 13 rows, each on its first assertion: `Failed asserting that two arrays are identical`, actual `develop`, `uat`, `production` against the expected release line.

### Docs (`tests/gate/test_release_lines_docs.py`)

1. AC77: one line of docs/profile.md with `` `branches` ``, `package`, `` `develop` `` and a release line (`` `v<N>` ``, `` `v<major>` `` or `v` plus digits), which also says `major`, `tag`, `` `uat` `` and `` `production` ``.
2. AC78: one line of README.md and one of docs/profile.md each with `release branch`, a release line as above, `tag` and `back-merge` (or `merge back`, `merged back`), which also says `` `develop` `` (or `` `develop-v<N>` ``), `pull request` (or `PR`) and `package`.

Red: `no single paragraph or bullet states: ...` for each of the three cases.

### Amendment of a locked test (Amendment mode, ruled breaking by Michael's ruling)

`tests/Profile/WorkflowBranchesTest.php` ("pushes on develop, uat and production by default", R8, R11, locked since S11d) had a `'package' => ['package', false]` dataset row that the ruling turns wrong. The row is cut, the asserting line only: `git diff --stat e622059 f2f40d9 -- tests/Profile/WorkflowBranchesTest.php`: 1 file changed, 1 deletion. Surviving coverage of the package default: `PackageReleaseLinesTest` "pushes a package on develop and v1 by default" (host and DDEV rows). The test name stays true for the remaining app rows. The lock for that file moves to f2f40d9.

## 4. Pitfall (`tests/gate/test_pitfalls_phpunit_server_pins_and_engine_runs.py`)

A pitfall counts when one line of a `laravel-pitfalls` reference carries it (the first such line over the references in file order, testing.md included), the reference keeps its Gap line, and its `## <stem>` section of the git-ignored `internal-docs/pitfall-sources.md` cites row 398, checked where `internal-docs/` exists.

1. AC79: the first line with `<server`, `$_SERVER` and `<env`, which also says `force...`, `process env` or `shell env`, `DB_CONNECTION`, `per-engine` (or `each engine`, `engine matrix`, `another engine`), `drop`/`remov...`, `unforced` (or `non-forced`, `not forced`) and `-c` (not inside a word or after `-`) or `--configuration`.
2. AC80: the first line with `DB_HOST`, `DDEV`, `sidecar`/`service` and `engine...`, which also says `DB_HOST=db`, `driver` and `version()`.

Red: `no laravel-pitfalls reference has a paragraph or bullet that states: ...` for both.

## 5. Constraints

- Every existing locked pin stays green with no amendment beyond section 3's: the consolidation never moves a rule a locked pin reads out of its file. Section 2 lists which builder lines the probe found pinned.
- AC69 counts the preloaded SKILL.md for the debugger, the reviewer and the checker too: the checker has 2309 bytes of headroom, so the SKILL.md may grow by at most 1285 bytes before AC69 goes red. Trimming the SKILL.md helps both the builder and the checker.
- Docs: `test_branches_docs_and_gated_build_reset.py` (row 186) needs one docs/profile.md line with `` `branches` ``, develop, uat and production, and one with `` `branches` `` and staging (any line, not first-match); and no shipped text names `main` as a branch (`MAIN_AS_BRANCH`: no `` `main` `` in backticks, no `main branch`, no `--base main`). Write "main and master" bare, as docs/profile.md line 122 does.
- Pitfall: no existing reference line matches either AC79's or AC80's leading patterns (grep of `<server`, `$_SERVER`, `DB_HOST`, `version()` over the references: only environments.md line 10, which has `DB_HOST` but neither `DDEV` nor `service`/`engine`). Keep the AC80 line from reading as an earlier match: a new line earlier in file order (authorization to edge-validation) with `DB_HOST`, `DDEV` and `service` would take the pin. Shipped text names no private project and no named package; generic examples only (`pgsql`, `mariadb`, `phpunit.pgsql.xml`). No em dashes.
- Setup: `WorkflowBranchesTest`, `ProfileRound2Test` and `S9bRound3Test` pin `develop`, `uat`, `production` for the app fixture and `Profile::effective()['branches']` for an app (`['develop', 'uat', 'production']`): the app default and `ProfileValidator::BRANCHES` stay. The settings line keeps the form `  branches: <a, b> (default|profile)`. `S9bRound3Test` pins the option order (`branches` before `ci_composer_auth`). `ProfileDefaultBranchTest` pins that origin HEAD and `init.defaultBranch` never decide the branches. The probe computed the default in `SetupCommand` (section 7); where it lives is the builder's.
- The new Pest tests create git repositories in temporary fixture copies with `-c user.name`, `-c user.email`, `-c commit.gpgsign=false` and `-c tag.gpgsign=false`; tag reading must work in the DDEV web container's git.

## 6. Open (orchestrator defaults, pending Michael)

Ruled by the orchestrator after the first gate commits (pending Michael, decisions log S12j row): 1 not narrowed, as defaulted; 2 overruled (section 9: an application has `type` `project` or an `artisan` file, a missing `type` is a package); 3 `v1`, 4, 5 and 8 as defaulted (5 with a CHANGELOG line); 6 as defaulted (per-engine `-c` configurations); 7 fixed in this slice (section 9).

1. Validator narrowing: the brief lists the forms the validator accepts. Default: no narrowing, every valid branch name stays accepted (the locked `release/1.0`, `hotfix/1.0.1`, `feature/x.y`, `v1.2.3` case in WorkflowBranchesTest), main and master stay refused. A narrowing would need an amendment of that locked test.
2. A composer.json without `type` and without Testbench: Composer's default type is `library`, so the brief's "type not project" would make it a package. Default: an application (Laravel apps carry `project`; a missing type is rare and ambiguous). Not gated.
3. A 0.x version or highest tag: `v0` or `v1`? Not gated. Suggested default: `v1` (the first release line holds the 0.x releases too).
4. "Latest tag": the highest version tag over all tags (version order), not the nearest (`git describe`). Gated only where both agree (AC73 rows); a maintenance checkout on `develop-v9` whose newest tag is `v9.x` while `v10.0.0` exists would get `v10`.
5. An already applied package keeps a workflow pushing on `develop`, `uat`, `production`; after the change the next setup run plans the workflow to `develop`, `v<major>` (setup-owned file). Default: as planned, named in the CHANGELOG.
6. Row 398, the setup's own `<server>` twins for `DB_CONNECTION` and `DB_DATABASE`: a per-engine run in a setup-managed project needs a per-engine `-c` configuration. Default: no setup change in this slice (no `laravel.test_pins` support for the database keys).
7. Found defect, needs a ruling: the builder's and the gate writer's isolation rule counts `<env name="DB_DATABASE" ... force="true"/>` as isolated, but a forced `<env>` pin loses to a `DB_DATABASE` the process env carries (a DDEV `web_environment` entry, a shell export). The setup's `<server>` twin covers projects it manages; a hand-written phpunit.xml with only the forced `<env>` pin is reported isolated while a process-env `DB_DATABASE` would reach the named database. Raised, not gated.
8. Store-shipped apps (iOS and the like): not ruled, not added.

## 7. Proofs

- Red on the gate tip (f2f40d9), each on its own assertion, never on an import, a missing file or a bootstrap error:
  - Pest: `ddev exec vendor/bin/pest tests/Profile/PackageReleaseLinesTest.php`: 13 failed, 3 passed; every failure `Failed asserting that two arrays are identical`, the actual array `develop`, `uat`, `production`. The 3 green rows are green by design (AC74 app row, AC75, AC76).
  - Python: 7 cases fail: AC68 (`builder startup is 49151 of 49152 bytes, 1 bytes free; at least 3072 bytes must stay free`), AC70, AC77, AC78 (two files) (`no single paragraph or bullet states: ...`), AC79 and AC80 (`no laravel-pitfalls reference has a paragraph or bullet that states: ...`). AC69 is green by design.
- Passable, proven in a scratch worktree inside the project mount (`git worktree add --detach internal-docs/s12j-wt`, git-ignored, its own `vendor/` from `ddev composer install -d internal-docs/s12j-wt` with the checkout's `composer.lock`; the checkout's `src/` untouched), with the gate files, the git-ignored pitfall-sources.md and deny-list.txt copied in:
  - Setup: a throwaway default in `SetupCommand` after `Project::detect` (when the profile does not set `branches` and the project is a Testbench package or has a non-`project` type: major from composer.json `version` by `^v?(\d+)\.`, else the first `git tag --sort=-v:refname` matching `^v?(\d+)\.\d+\.\d+`, else 1) and a nullable branches default on `Profile` that `effective()` uses: `PackageReleaseLinesTest` 16 passed; the full Pest suite 855 passed, 1 failed, the failure being the locked package row of WorkflowBranchesTest that section 3 cuts; after the cut, nothing else red.
  - Docs: docs/profile.md's `branches` table row with the default cell "`develop`, `uat`, `production`; a package `develop` and `v<major>` (the major of composer.json `version`, else of the latest tag, else 1)", and in README.md (before the stacked-merge paragraph) and docs/profile.md: "A package releases from its release line: cut a release branch (`release/<version>`) from the work line (`develop`, or `develop-v<N>` for an older major), open a pull request into `v<N>`, tag the release there, then back-merge `v<N>` into the work line." AC77 and AC78 green; test_branches_docs_and_gated_build_reset green.
  - Pitfall: environments.md, a `## Pitfall 8: PHPUnit pins and a per-engine run` before `## How to test it`, with "PHPUnit writes each `<server>` pin into `$_SERVER` unconditionally, and Laravel's env repository reads `$_SERVER` first, so a `<server name="DB_CONNECTION">` pin beats the process env; a forced `<env>` pin only sets `putenv()` and `$_ENV`, so it loses to a variable the process env already carries. A per-engine run that sets `DB_CONNECTION=pgsql` in the shell is then tested on the pinned engine: drop the `<server>` pin for the variables a run moves and keep an unforced `<env>` pin as the default, or give each engine its own PHPUnit configuration (`-c phpunit.pgsql.xml`)." and "On DDEV the web container carries `DB_HOST=db` (a `web_environment` entry), so a run that names only another engine reaches DDEV's own database and passes: set a `DB_HOST` the engine's service answers to (the sidecar's service name), and add a test that the connection's driver matches what `select version()` reports.", and a `Pitfall 8 ... skills-gaps row 398` line in the `## environments` section of pitfall-sources.md. AC79 and AC80 green.
  - Consolidation: builder lines 9, 14, 17, 32, 37, 38, 39, 40, 51, 59, 61, 69, 152, 183, 226, 232 and 233 deleted together, and after line 160 "- Before writing or running tests, read the `testing` reference of `laravel-pitfalls` (names, groups, Testbench suites, racers).": builder 39277 bytes, startup 45782 of 49152 (3370 free); AC68 to AC70 green; `sh scripts/check.sh` all gates passed. This set only proves the gate passable together; it is not the recommended cut (it drops the Manual checks body and Reuse rule outright instead of moving them).
  - Gate suite in that worktree, all probes in place: 1133 run, 5 failures, 3 skipped, every failure from the worktree itself (a worktree path DDEV does not map as the project root, and internal-docs/spikes absent): test_runnable_install_blocks, test_s1 (spike notes), test_s6b, test_s7_round2, test_s9b_ddev. No agent, skill or docs pin red.
  - The probe worktrees are removed after the hand-back's proofs (`git worktree list` shows the checkout only).
- Static analysis: `ddev exec vendor/bin/phpstan analyse tests/Profile/PackageReleaseLinesTest.php`: only the known `method.notFound` on Pest's `TestCall` receiver (`$this->project()` and friends, the ProfileTestCase helpers every Profile test uses) and `argument.templateType` on `->and()`, the same noise the locked Profile tests show; no missing-symbol error.
- Format: none (no formatter in this repo: no Pint in vendor/bin, no composer scripts, no Python formatter).
- Secret scan, one path per call: `ddev exec gitleaks dir --no-banner <file>` on each gate file and this contract: no leaks found.

Suite on the gate tip (f2f40d9, this contract untracked): `sh scripts/check.sh` passes. `ddev exec vendor/bin/pest`: 842 passed, 13 failed (the 13 new rows). `env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate`, run on the committed tip with no edit during the run: 1133 run, 7 failures, 3 skipped: exactly the 7 new cases, nothing else.

## 8. Gate commits

One commit per file, subjects `test(gate): S12j <path>`: babeb4a (tests/gate/test_builder_startup_headroom.py), 6b68adb (tests/Profile/PackageReleaseLinesTest.php), 8928031 (tests/gate/test_release_lines_docs.py), e3d6330 (tests/gate/test_pitfalls_phpunit_server_pins_and_engine_runs.py), f2f40d9 (tests/Profile/WorkflowBranchesTest.php, the section 3 amendment), then this contract (bcba64f); the section 9 round adds 7638cb8 (tests/Profile/ReleaseLinesAppDetectionTest.php), e734e72 (tests/gate/test_isolation_pins_the_process_env_cannot_beat.py) and this contract's amendment commit. The lock check may run as one loop over the union of these commits and paths (tests/S12c/CONTRACT.md section 3.1).

## 9. Amendment: application detection and isolation pins (orchestrator rulings, pending Michael)

### Application detection (`tests/Profile/ReleaseLinesAppDetectionTest.php`, groups R44 and AC81)

The ruling on Open 2: Composer's default `type` is `library`, so a composer.json without `type` is a package. A repository is an application when its composer.json `type` is `project` or it has an `artisan` file (a Laravel app skeleton); everything else (a Testbench package, `library`, `laravel-package`, no `type`) gets release lines. Section 3's definition is superseded by this one; AC71 to AC76 hold under both (the package fixture has `type` `library`, the app fixture `type` `project` and an `artisan` file).

AC81, one dataset, each row with `workbench/` and orchestra/testbench removed: no `type`, no `artisan` gives `develop`, `v1`; `type` `laravel-package`, no `artisan` gives `develop`, `v1`; `type` `project`, no `artisan` gives `develop`, `uat`, `production`; the app fixture with `type` removed (its `artisan` file kept) gives `develop`, `uat`, `production`. The last two are the paired must-still-be-caught rows, green by design. Red on e734e72: the first two rows, `Failed asserting that two arrays are identical`, actual `develop`, `uat`, `production`.

Not ruled, not gated: a Testbench package (orchestra/testbench and `workbench/`) whose `type` is `project`. The probe treated `Kind::Package` as a package first.

### Isolation on a pin the process env cannot beat (`tests/gate/test_isolation_pins_the_process_env_cannot_beat.py`, R46, AC82)

The found defect of Open 7, fixed in this slice: a forced `<env>` `DB_DATABASE` pin loses to a `DB_DATABASE` the process carries (section 1's evidence), so it alone is not isolation. Every agent that judges isolation before running tests carries the rule: the builder, the gate writer, the reviewer, the deep reviewer, and the debugger (its "Isolation before any test run" bullet has the same defect; added beyond the four the ruling names, as a found defect in the same rule).

AC82, one case per agent: a line with `DB_DATABASE`, `<server` and `web_environment`, which also says `force...`, `shell` or `process env`, and `alone`, `not enough`, `not isolated` or `not by itself`. Red on e734e72, all five: `no single paragraph or bullet states: agents/<agent>.md: a forced <env> DB_DATABASE pin alone is not isolation; ...`.

Constraints:
- The builder's line counts against AC68: the probe's isolation line is 350 bytes with its indent, so the consolidation must free about 3.4 KB net. The probe cut (section 7's set plus the Manual checks intro, line 230) gave a builder of 39471 bytes, startup 45976 (3176 free).
- Keep every locked isolation pin green: the existing lines with `force="true"` stay (reviewer line 46 and 75, deep reviewer 43 and 128, gate writer step 4, builder lines 79 and 83, debugger line 16). The probe put the new line right after each agent's existing isolation line and nothing else turned red.
- The probe line, used in all five files: "A forced `<env>` pin alone is not isolation: a `DB_DATABASE` the shell or process env carries (a DDEV `web_environment` entry, an export) beats it, since PHPUnit puts only a `<server>` pin into `$_SERVER`, which Laravel reads first; isolated means a `<server>` twin pins `DB_DATABASE` too, or `web_environment` and the shell set no `DB_DATABASE`."
- The setup's own projects already carry the `<server>` twin of `DB_DATABASE` (`PhpunitPlanner::SERVER_TWINS`), so a setup-managed suite stays isolated under the new rule.

### Proofs for this round

- Red on e734e72: Pest AC81, 2 of 4 rows (above); Python AC82, all 5 cases (above). Nothing else red.
- Passable, proven in a fresh scratch worktree of e734e72 inside the project mount (`internal-docs/s12j-wt`, own `vendor/`, checkout untouched, removed afterwards) with every probe of section 7 plus: the setup probe's package test changed to "`Kind::Package`, or a `type` (default `library`) other than `project` with no `artisan` file", and a 0.x major mapped to `v1`; the isolation line after each agent's isolation line; the builder cut of section 7 plus line 230. Results: `ddev exec vendor/bin/pest` 859 passed, 0 failed (PackageReleaseLinesTest and ReleaseLinesAppDetectionTest included); `python3 scripts/agent_budget.py` 0 failing, builder 45976 of 49152; `sh scripts/check.sh` all gates passed; the full gate suite 1138 run, 5 failures, 3 skipped, the same five worktree-only failures as section 7 (test_runnable_install_blocks, test_s1, test_s6b, test_s7_round2, test_s9b_ddev), every new case green.
- Secret scan, one path per call: no leaks found in the two new gate files and this contract.
- Suite on the amended gate tip: see the hand-back (run after this commit, on the frozen tree).
