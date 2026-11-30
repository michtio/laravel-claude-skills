# Gate contract: field learnings from a package's S4 rounds, another package's S15 gate and the S12l build

Slice S12m of the laravel-layer spec. Gaps rows 420 to 431 (equality gates that gain a branch, burned-link reasons, mutation restores, email verification, forced amendments, commit-delay races, PHPStan red by design, zsh host loops, a stale Larastan cache, the gated-build skill read by a builder, path-repository siblings, an orchestrator's checkout). New requirements R59 to R64 with AC109 to AC124 (PRD, decisions log 2026-11-30). Every choice below is the orchestrator's, pending Michael; where the gate writer chose, the contract says so.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes rows 420 to 431 in `skills-gaps.md` with the commit that fixed them (status cell edited in place, the file never rewritten).

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_new_branch_baselines_mutation_restores_and_amendments.py'
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_burned_link_reasons_verify_email_and_slow_commits.py'
python3 -m unittest discover -s tests/gate -p 'test_path_repository_sibling_builds.py'
python3 -m unittest discover -s tests/gate -p 'test_gated_build_orchestrator_scope_checkouts_and_siblings.py'
python3 -m unittest discover -s tests/gate -p 'test_gated_build_running_as_the_builder.py'
python3 -m unittest discover -s tests/gate -p 'test_builder_startup_headroom.py'
ddev exec vendor/bin/pest tests/Profile/RunnerHostLoopAndLarastanCacheTest.php tests/Profile/RunnerPathListTest.php tests/Profile/RunnerQuotingTest.php
sh scripts/check.sh
ddev exec vendor/bin/pest
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run (`test_benchmark` compares the checkout before and after), and with no scratch worktree inside the checkout. The Python files carry their R and AC ids in their class docstrings; the Pest file in its docblock and `->group('R63', 'AC119')` / `->group('R63', 'AC120')`.

## 1. Triage: one decision per row

| Row | Decision | Where the rule lives | Builder bytes |
|---|---|---|---|
| 420 | Pack change: a gate writer Test design line | gate writer (R59, AC109) | 0 |
| 421 | Pack change: a pitfall item, generalized (no package, method or reason names from the source; `unknown` and `already_used` as the generic reasons) | suggested `single-use-and-counters.md`, a new pitfall before How to test it (R60, AC113) | 0 |
| 422 | Pack change: a gate writer line (the builder's mutation bullet already has `cmp`, R41/R52) | gate writer (R59, AC110) | 0 |
| 423 | Pack change: a pitfall item pinned by its decision phrases (row 417's lesson): the condition (the base User uses the trait), the check (`instanceof` the contract) and the refusal (never `method_exists()` or the trait); plus the `Verified` event line | suggested `sessions.md`, a new pitfall (R60, AC114) | 0 (no Index trigger change required; one would cost builder bytes) |
| 424 | Pack change: a gate writer line; the existing "run the whole suite and put its counts on `Suite:`" line stays | gate writer (R59, AC111) | 0 |
| 425 | Pack change: a testing note in Concurrency gates in a package | `testing.md` (R61, AC115) | 0 |
| 426 | Pack change, half: the PHPStan line names red-by-design identifiers and config noise. The gitleaks half is already the gate writer's secret-scan line (`ddev exec gitleaks dir --no-banner <path>` when the host has none, one path per call): no change, closed by citing it | gate writer (R59, AC112) | 0 |
| 427 | Pack change in the setup: one runner guideline line (DDEV only, beside R57's path-list line), so a Pest gate | `RunnerGuidelinePlanner` (R63, AC119) | 0 |
| 428 | Finishes c2a51b8 (as-builder.md has the Larastan line, no gate): one runner guideline line for every project that gets the guideline, with the runner's form | `RunnerGuidelinePlanner` (R63, AC120) | 0 |
| 429 | Finishes c2a51b8 (as-builder.md opens with the scope, no gate, brief template unchanged): SKILL.md's opening says main session only and names `references/as-builder.md`; docs/brief-format.md's Pointers line names that page, never the skill | gated-build SKILL.md (R64, AC121); docs/brief-format.md (R64, AC122) | 0 |
| 430 | Pack change: environments Pitfall 7 (extend its "tests whatever the sibling checkout holds" bullet), a gate writer line, a Gate reruns sub-bullet in both reviewers, and an orchestrator line. No builder line: 27 bytes free, and the builder builds one repository; the scheduling is the orchestrator's | environments.md (R62, AC116); gate writer (R62, AC117); reviewers (R62, AC118); gated-build reference (R64, AC124) | 0 |
| 431 | Pack change: an orchestrator line | a gated-build reference SKILL.md names, suggested `references/orchestrator.md` (R64, AC123) | 0 |

No row is closed as a learning only. No builder-facing rule goes into the builder file.

### Stack evidence

- Row 423: laravel/framework v13.44.1: `Foundation/Auth/User.php` line 19 uses `MustVerifyEmail` (the trait, `Illuminate\Auth\MustVerifyEmail`) and implements only `AuthenticatableContract`, `AuthorizableContract`, `CanResetPasswordContract`; `Auth/MustVerifyEmail.php` `markEmailAsVerified()` is a `forceFill()->save()` with no event; `Foundation/Auth/EmailVerificationRequest.php` lines 48 to 51 dispatch `Verified` after it; `Auth/Listeners/SendEmailVerificationNotification.php` line 18 checks `instanceof MustVerifyEmail` (the contract).
- Row 425: MySQL and MariaDB InnoDB REPEATABLE READ establish the consistent-read snapshot at the transaction's first read; Eloquent fires `creating` before and `created` after the insert.
- Row 428: the error and fix are the source row's (Larastan 3.x, `phpstan clear-result-cache` is a PHPStan command).

## 2. Gate writer (`tests/gate/test_gate_writer_new_branch_baselines_mutation_restores_and_amendments.py`, R59)

Each is the first line of agents/laravel-gate-writer.md with the leading patterns:

1. AC109 (row 420): `equal...`, `new branch`; also `baseline`, `every`/`each row`, `effect`, `first`, `fall(s) back`, `green`.
2. AC110 (row 422): `mutation`, `cmp`, `restor...`; also `one`/`a single backup` (path or copy), `every`/`each mutation`, `stop`, `stack...`.
3. AC111 (row 424): `throwaway`, `whole`/`full suite`; also `group(s)`, `every`/`each amendment`, `plan`, `intent`.
4. AC112 (row 426): `phpstan`, `red by design` (hyphens allowed); also `arguments.count`, `method.void`, `identifier(s)`, `ddev exec vendor/bin/phpstan analyse`/`analyze`, `paths`, `noise`.

Red on the gate tip: `no single paragraph or bullet states: ...` for all four.

## 3. Pitfalls and the note (`tests/gate/test_pitfalls_burned_link_reasons_verify_email_and_slow_commits.py`, R60, R61)

1. AC113 (row 421): the first pitfall line (references in file order) with `burn...`, `unknown`, `already used`/`already_used`; also `hash`, `second consume`/`call`/`use`, `no row`/`finds nothing`, `never` within 60 characters before `already used`, `reason`, `as given`/`returned`/`reported`, `gate`. Gap line; source row 421.
2. AC114 (row 423), two cases: the first pitfall line with `MustVerifyEmail` and `instanceof` names `Illuminate\Contracts\Auth\MustVerifyEmail`, says `never` within 80 characters before `method_exists` or `trait` (see section 8: say `trait`), `Foundation\Auth\User` (or base `User`), `every`/`each`/`all user model(s)` (or `every model`), and `opted in`/`implements`; the first pitfall line with `markEmailAsVerified(` and `Auth\Events\Verified` says `no`/`never`/`does not` within 60 characters before `Verified`/`event`, `dispatch...`, and `caller`/`yourself`/`your code`. Gap line; source row 423.
3. AC115 (row 425): the first `testing.md` line with `creating` and `created`; also `commit...`, `transaction`, `slot(s)`, `mutation`, `per`/`each`/`every engine`, `whole call`, `REPEATABLE READ`, `snapshot`. Source row 425 under `## testing`.

Red: `no laravel-pitfalls reference has a paragraph or bullet that states: ...` (AC113, both AC114 cases); `laravel-pitfalls/references/testing.md has no paragraph or bullet that states: ...` (AC115).

## 4. Path-repository siblings (`tests/gate/test_path_repository_sibling_builds.py`, R62)

`BUILT` is `being built`, `mid-build` or `under construction`.

1. AC116 (row 430): the first pitfall line with `sibling` and `BUILT`; also `consumer`, `never`, `ref`, `worktree`. Gap line; source row 430 under `## environments`.
2. AC117 (row 430): the first gate writer line with `sibling` and `BUILT`; also `consumer`, `never`, `ref`, `worktree`.
3. AC118 (row 430), two cases: the first line of agents/laravel-reviewer.md and of agents/laravel-reviewer-deep.md with `sibling` and `path repositor...`; also `BUILT`, `not rerun`, `ref`.

Red: `no laravel-pitfalls reference ...` (AC116); `no single paragraph or bullet states: ...` (AC117, both AC118 cases).

## 5. Runner guideline (`tests/Profile/RunnerHostLoopAndLarastanCacheTest.php`, R63)

1. AC119 (row 427): for the `app` and `package` fixtures on DDEV, after `claude-skills:setup --yes`, exactly one line of `.ai/guidelines/claude-skills-runner.md` contains `${=`; it contains `zsh`, `loop` or `set -- $`, `literal`, and `once per`/`one call per`/`each`.
2. AC120 (row 428): for `app` on DDEV, `package` on DDEV and `package` on the host, exactly one line contains `clear-result-cache`; it contains `ddev exec vendor/bin/phpstan clear-result-cache` (DDEV) or `vendor/bin/phpstan clear-result-cache` with no `ddev exec` (host), `LARAVEL_VERSION`, `once` and `broken`.

Red on the gate tip: `Failed asserting that actual size 0 matches expected size 1.` for all five cases.

## 6. Gated-build orchestrator scope (`tests/gate/test_gated_build_orchestrator_scope_checkouts_and_siblings.py`, R64)

1. AC121 (row 429): SKILL.md from the level-1 heading to the first level-2 heading names `references/as-builder.md`, `main session` or `orchestrator`, `only`, and `builder`.
2. AC122 (row 429): the first docs/brief-format.md line containing `## Pointers` names `laravel-gated-build`, `as-builder.md`, and `never`/`not`.
3. AC123 (row 431): the first line, over SKILL.md and then `references/*.md` in name order with `as-builder.md` left out, with `checkout` and `resum...`; when it is in a reference, SKILL.md names `references/<file>.md`; it says `never`, `git show`, `worktree`, `outside`, and `exactly`/`the same branch` (or `branch` within 40 characters before `checked out`).
4. AC124 (row 430): the first such line with `sibling` and `consumer`; it says `path repositor...`, `apart` (or `one after the other`, or `never` within 60 characters before `same time`), and `buil...`.

Red on the gate tip: AC121 `Regex didn't match: 'references/as-builder\\.md' not found in ...` (the opening exists; its `main session` assertion already passes); AC122 `Regex didn't match: 'laravel-gated-build' not found in "- `## Pointers`: ..."`; AC123 and AC124 `no line of laravel-gated-build (SKILL.md or a reference it names) states: ...`.

## 7. Size limits

- Builder (AC68 of R43, `test_builder_startup_headroom.py`): 46053 of 46080 on the gate tip (39641 + 6412 SKILL.md, 27 bytes free). S12m puts no text in the builder file or the laravel-pitfalls SKILL.md; an Index trigger change (for example "email verification" on the Sign-in row for AC114) costs builder bytes and is the builder's choice only with a matching cut. Other agents: gate writer 32.1 KB, reviewer 31.4 KB, deep reviewer 31.5 KB of 48 KB; AC69 (1 KB free) holds with room.
- Gated-build SKILL.md body: 12275 of 12288 on the gate tip (13 free). The probe's bytes: section 8's line "Running as the builder yourself: [references/as-builder.md](references/as-builder.md)." removed; section 6's "Sensitive paths: [references/checker.md](references/checker.md)." removed and the later line made "Sensitive paths, brief, agent cap and severities: [references/checker.md](references/checker.md)."; one opening line added after the first paragraph, paths in code spans rather than links: "Main session only; running as the builder: `references/as-builder.md`; checkouts and sibling builds: `references/orchestrator.md`." Probe body: 12271 (17 free). A first probe with markdown links and a reworded first sentence was 12356, a second 12296: both failed the cap. The orchestrator rules (AC123, AC124) live in the new `references/orchestrator.md`, which needs no SKILL.md bytes beyond its path.

## 8. Constraints

- Every existing locked pin stays green with no amendment. First-match pins near the new lines:
  - AC108 (S12l) needs a SKILL.md line naming `references/as-builder.md` and `running as the builder`/`run as a builder`: the opening line that replaces section 8's line keeps that phrase.
  - Gate writer: `test_gate_writer_briefs_and_proofs.py` reads the first line with `passability`, a worktree or `tests/` stub and `src` (keeps `cmp` and `git status`), and the first with `green` and `mutation`: the AC109 line (has `green`) carries no `mutation`, the AC110 line no `green`. `test_gate_writer_env_traits_and_names.py` reads the first line with `phpstan`, `your test files`, `stub` and `missing`: the probe extends that line in place for AC112. `test_gate_writer_dependency_gaps_and_filters.py` reads the first line with `throwaway implementation`, `HTTP`, `passab...` and `expected`: the AC111 line carries no `HTTP`. `test_group_flags_and_sibling_worktrees.py` reads the first line with `worktree`, `path repositor`, `relative`, `sibling`, a link and `remov...`: the AC117 line carries no `relative`.
  - Runner guideline: `RunnerPathListTest.php` (R57) wants exactly one line with a path-list phrase and `variable`; `RunnerQuotingTest.php` exactly one with `metacharacter`/`pipe` and a double-quoted phrase: the AC119 and AC120 lines carry neither pair.
  - single-use-and-counters.md: the S12l decoy line (AC101) and rows 300 and 392 first-match on `decoy`/`429`, `window`, `INSERT`, `DatabaseStore`: the AC113 line uses none.
  - Row 119's pin (`test_pitfalls_cache_and_concurrency.py`, first pitfall line over the references in file order with `method_exists` and `never`/`not proof`) reads sessions.md before single-use-and-counters.md: an AC114 line in a reference that sorts earlier must not name `method_exists` next to `never`; the probe says "never the trait or a check that the methods exist" (a first probe naming `method_exists()` turned row 119's case red).
  - `test_s3.py` runs `ddev exec vendor/bin/pest --filter=PHPStan` in the checkout: no new Pest description names PHPStan (the AC120 test says "the analyzer"; a first version named PHPStan and turned that case red on the gate tip).
  - docs/brief-format.md: `test_brief_and_handback_docs.py` asserts `## Pointers` is present; the AC122 change extends the existing line.
- Sources: each new item's reference section in the git-ignored `internal-docs/pitfall-sources.md` cites its row (rows 421, 423, 425, 430). The source cells may name the field project; the shipped lines may not.
- Shipped text: no private project or package name, generic examples only, no em dashes; the symbol check must resolve every Illuminate symbol named (`Illuminate\Contracts\Auth\MustVerifyEmail`, `Illuminate\Auth\Events\Verified`, `markEmailAsVerified()`, `hasVerifiedEmail()`, `EmailVerificationRequest::fulfill()` resolve in the probe).
- R1: every reference touched keeps its `Gap:` line. US spelling in the agent files (`test_s9b_project_files.py`).

## 9. Open (orchestrator defaults, pending Michael)

1. Row 421 is generalized: a store that burns by replacing the hash; the source package's method names stay out of the shipped text.
2. Row 423 lands in `sessions.md` (suggested); an Index trigger change is optional and paid for by the builder.
3. Row 426: the gitleaks half is already covered; only the PHPStan half changes.
4. Row 427: DDEV only, like R57; the host Testbench guideline gets no host-loop line.
5. Row 428: every project that gets the guideline (DDEV app, DDEV package, host package), whether or not Larastan is installed yet.
6. Row 430: no builder line (budget, and the scheduling is the orchestrator's); the reviewers report `claimed, not rerun` rather than build a sibling worktree themselves.
7. Rows 430 and 431 orchestrator rules go in a new gated-build reference (suggested `references/orchestrator.md`), not in SKILL.md.

## 10. Proofs

- Red on the gate tip (6358a4d), every case on its own leading assertion, never an import or a missing file: 16 Python cases and 5 Pest cases (AC109 to AC124), messages as in sections 2 to 6. AC68 and AC108 green.
- Passable, proven in a scratch worktree of the gate tip inside the project mount (`git worktree add --detach internal-docs/s12m-wt`, git-ignored; the checkout untouched) with the git-ignored `pitfall-sources.md`, `deny-list.txt` and `spikes/` copied in and `vendor/` cloned (`cp -Rc`), and the probe lines of sections 1 and 7 plus a source row per item. Results: the four new Python gate files, AC68, AC108 and `test_gated_build_skill.py` green; `ddev exec --dir /var/www/html/internal-docs/s12m-wt vendor/bin/pest` on the new file, RunnerPathListTest, RunnerQuotingTest, RunnerGuidelineAdvisoryTest and RunnerGuidelinePublishingTest 17 passed; `sh scripts/check.sh` all gates passed; the full Pest suite in the worktree 872 passed; the full gate suite in the worktree (`env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate`, no edit during the run) 1180 run, 6 failures, 3 skipped: four from the worktree itself, as in S12j to S12l (test_runnable_install_blocks, test_s6b, test_s7_round2, test_s9b_ddev), plus the two collisions fixed above (row 119's pin, test_s3's PHPStan filter), after which every `test_pitfalls_*.py`, `test_gate_writer_*.py` and `test_gated_build_*.py` file, AC68, test_s9b_project_files and test_brief_and_handback_docs reran green. The worktree was removed before the checkout's project-wide runs.
- Format: none for Python (no Python formatter in this repo); no Pint in vendor/bin, and PHPStan's `paths` cover `src` only.
- Secret scan: `ddev exec gitleaks dir --no-banner <file>` per gate file, no leaks.

## 11. Gate commits

One commit per file, subjects `test(gate): S12m <path>`: 0effdf0 (tests/gate/test_gate_writer_new_branch_baselines_mutation_restores_and_amendments.py), 9a0348a (tests/gate/test_pitfalls_burned_link_reasons_verify_email_and_slow_commits.py), ecfbba9 (tests/gate/test_path_repository_sibling_builds.py), 5b71c91 (tests/Profile/RunnerHostLoopAndLarastanCacheTest.php), 216fbe7 (tests/gate/test_gated_build_orchestrator_scope_checkouts_and_siblings.py), 6358a4d (tests/Profile/RunnerHostLoopAndLarastanCacheTest.php again: the AC120 description no longer names PHPStan; lock against 6358a4d for that path), then this contract. The lock check may run as one loop over these commits and paths (tests/S12c/CONTRACT.md section 3.1).
