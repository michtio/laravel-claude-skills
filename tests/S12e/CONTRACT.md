# Gate contract: local CI, path-repository siblings, stacked PR merges (pack side)

Slice S12e of the laravel-layer spec, pack side: the findings Warp's local CI run and its S1 to S2 stack merge logged as rows 349 to 351 of the git-ignored `internal-docs/skills-gaps.md`. New requirements R28, R29 and R30 with AC33 to AC38 (PRD, decisions log 2026-11-29). The rulings below are the orchestrator's, pending the owner; where the gate writer had to choose, the contract says so.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes each row in `skills-gaps.md` with the commit that fixed it.

Run, from the repo root:

```
ddev exec vendor/bin/pest tests/Profile/LocalCiWorkflowTest.php
ddev exec vendor/bin/pest tests/Profile/PathRepositoryAdvisoryTest.php
python3 -m unittest discover -s tests/gate -p 'test_local_ci_path_repos_and_stacked_merges.py'
sh scripts/check.sh
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
ddev exec vendor/bin/pest
```

The Pest gates also run by group: `--group=R28` (AC33, AC34), `--group=R29` (AC36). The Python file carries AC35, AC37 and AC38 in its class docstrings.

## 1. Triage and design choice

| Row | Requirement | Design (smallest change that fixes the row) |
|---|---|---|
| 349 | R28 | One workflow, `laravel.ci` stays boolean. Each service's host port reads an optional workflow variable, `${{ vars.CI_DB_PORT \|\| 3306 }}:3306` (`CI_REDIS_PORT` for redis); the `composer test` step's env carries `DB_HOST`, `DB_PORT`, `REDIS_HOST`, `REDIS_PORT` as `${{ vars.CI_<NAME> \|\| <default> }}`; the gitleaks step picks its archive by `uname -m`; docs/profile.md documents a local run with act. On GitHub nothing changes: unset variables are empty strings, so the defaults apply |
| 350 | R29 | With CI on, the setup prints one line per Composer path repository (it names the url, says `path repository`, points at docs/profile.md); the environments pitfall reference carries the sibling recipe; docs/profile.md says `ci_composer_auth` does not reach a path repository. No generated DDEV mount (see Open) |
| 351 | R30 | README, beside the merge-commit rule for gated pull requests: retarget the stack before merging bottom-up, why (a deleted base closes the next PR), and auto-delete off per merge in a private repository without rulesets |

Evidence for the 349 design (act 0.2.99 on OrbStack, a throwaway workflow with a redis service, run in the scratchpad):

- a job on the runner (no `container:`) on act's default host network cannot resolve the service name, and reaches `127.0.0.1` only on a fixed published host port;
- act leaves `job.services.<id>.ports` empty, so GitHub's random host port (`ports: [6379]` read back through the job context) does not work under act;
- a variable-driven host port worked: `${{ vars.CI_REDIS_PORT || 6379 }}:6379` with `--var CI_REDIS_PORT=16380`, the step reaching `127.0.0.1:16380` (`+PONG`);
- only a container job resolves service names under act, which needs setup-php inside a container image: a larger change, not taken.

Docs consulted: GitHub contexts reference (https://docs.github.com/en/actions/reference/workflows-and-actions/contexts: `vars` is allowed in `jobs.<job_id>.services`, an unset variable is an empty string, `job` is not available in `jobs.<job_id>.env`); service containers (https://docs.github.com/en/actions/tutorials/use-containerized-services/use-docker-service-containers: runner jobs reach services on `127.0.0.1` through mapped ports, container jobs by label); act usage (https://nektosact.com/usage/index.html: `--var`, the `ACT` variable) and `act --help` 0.2.99 (`--env-file` default `.env`, `--network` default `host`); Composer path repositories (https://getcomposer.org/doc/05-repositories.md#path: `symlink`, `options.versions`, the version inferred from the checked-out branch of a local VCS checkout).

## 2. R28: the workflow on a local runner (row 349)

`tests/Profile/LocalCiWorkflowTest.php` (Pest, groups R28 and AC33 or AC34). The project is a package on the DDEV test database (`fakeDdevDatabase` mariadb 11.8 or postgres 17) with `ci: true` and `ci_services: ["redis"]`.

1. AC33: the `database` and `redis` services each have exactly one `ports` entry, matching `^\$\{\{\s*vars\.CI_DB_PORT\s*\|\|\s*'?<port>'?\s*\}\}:<port>$` (3306 or 5432; `CI_REDIS_PORT` and 6379 for redis). No fixed host port remains.
2. AC33: the env the step whose `run` is exactly `composer test` runs with (`array_merge(job env, step env)`) has `DB_HOST` `${{ vars.CI_DB_HOST || '127.0.0.1' }}`, `DB_PORT` `${{ vars.CI_DB_PORT || <port> }}`, `REDIS_HOST` `${{ vars.CI_REDIS_HOST || '127.0.0.1' }}`, `REDIS_PORT` `${{ vars.CI_REDIS_PORT || 6379 }}` (whitespace and quotes around the default free).
3. AC34: the step whose `run` holds `gitleaks` and `curl` is run with `bash -e`, its own `env`, and stubbed `uname` (answers `-m` with the case's value), `curl` (logs each https URL, creates the `-o` file), `sha256sum` (logs its stdin and arguments) and `tar`. x86_64 asks for `/v8.30.1/gitleaks_8.30.1_linux_x64.tar.gz` and checks the x64 sum, never the arm64 one; aarch64 and arm64 ask for `linux_arm64` and check the arm64 sum (`e4a487ee...b080`), never the x64 one; each exits 0.
4. AC34: `s390x` exits non-zero with no curl call.

AC35 lives in `tests/gate/test_local_ci_path_repos_and_stacked_merges.py` (`LocalCiRuns`), each a single line of docs/profile.md: `act` with `--env-file` and `.env`; `--var` with `CI_DB_PORT` and a collision word (`collid`, `clash`, `already in use` or `host port`); `CI_DB_HOST` with `CI_REDIS_HOST` and `network`; `gitleaks` with `arm64` and `uname`.

## 3. R29: sibling packages through a path repository (row 350)

`tests/Profile/PathRepositoryAdvisoryTest.php` (Pest, groups R29 and AC36).

1. AC36: an app and a package with two symlinked path repositories (`../sibling-package`, `../other-sibling`) and `ci: true`: for each url, some output line that matches `path repositor` (any case) holds the url and `docs/profile.md`; the run exits 0.
2. AC36: a VCS repository with `ci: true`, and a path repository with `ci: false`: no output line matches `path repositor`; exit 0.

AC37 lives in the Python file (`SiblingPathRepositories`). Each item is one line of `laravel-pitfalls/references/environments.md`, which keeps its Gap line, and its `## environments` section in `internal-docs/pitfall-sources.md` cites `skills-gaps row 350` (checked where internal-docs/ exists): `path repositor` with `symlink`, `versions` and `branch`; `docker-compose.` with `:ro` or `read-only` and `/var/www/`; `symlink` with `uncommitted`; `CI` or `workflow` with `path repositor`, `mount` and `same relative path`. docs/profile.md: one line with `ci_composer_auth` and `path repositor`.

## 4. R30: stacked pull requests (row 351)

AC38, Python file (`StackedPullRequests`), each one line of README.md: `stack`, `gh pr edit`, `--base`, `bottom` and `--delete-branch`; `stack`, `delet` and `clos`; `auto-delete`, `ruleset`, `private` and `each merge` or `per merge`.

## 5. Constraints

- tests/Profile/S9bTestDatabaseTest.php (locked, S9b) asserts the gate job's `env` has `DB_HOST` `127.0.0.1` and `DB_PORT` the literal port, and tests/Profile/CiServicesTest.php asserts `REDIS_HOST` in the job env: keep the job env literal and put the overrides on the `composer test` step's env (a step's env wins over the job's). Moving the overrides to the job env needs an amendment of the S9b pin (see Open).
- tests/Profile/S9d1GitleaksTest.php pins the same gitleaks version and x64 checksum in the workflow and the DDEV Dockerfile; `GitFiles::GITLEAKS_SHA256_ARM64` already holds the arm64 sum, so reuse it rather than a second literal.
- The docs gates read one line each: write each rule as its own paragraph or bullet. README and docs text never names `main` as a branch (tests/gate/test_branches_docs_and_gated_build_reset.py); use `develop` in the `gh pr edit` example.
- Shipped text names no private project (tests/gate/test_skill_content_hygiene.py): the recipe uses generic names (`../sibling-package`).
- Every Illuminate name a skill or agent adds must exist in the pinned framework (`scripts/laravel_source.py`); the passability probe added none.

## 6. Open

- Row 349: no `laravel.ci: "local"` value and no shipped runner (the row's proposal). The variables make the one workflow runnable under act; a reusable local runner (per-job networks, no host ports at all) stays a project's own tool. Confirm, or rule a `"local"` mode.
- Row 349: the overrides sit on the gate step because the S9b pin locks the job env literal. If the owner prefers the job env, that is an amendment of tests/Profile/S9bTestDatabaseTest.php (two asserting lines).
- Row 349: variable names `CI_DB_HOST`, `CI_DB_PORT`, `CI_REDIS_HOST`, `CI_REDIS_PORT` are the gate writer's choice (`CI_` plus the env key). Confirm or rename before the build.
- Row 350: the setup does not write `.ddev/docker-compose.<name>.yaml` for a path repository (the row's proposal); the recipe documents it. Confirm, or rule a generated mount.
- Row 350: the advisory fires for any `path` repository, relative or absolute; only the relative case is gated.

## 7. Proofs

- Red on develop (e291958), each on its own assertion: AC33 `Failed asserting that '3306:3306' matches PCRE pattern ...` (and `5432:5432`), `Failed asserting that '127.0.0.1' matches ...`; AC34 aarch64 and arm64 `To contain: /v8.30.1/gitleaks_8.30.1_linux_arm64.tar.gz` (curl was asked for linux_x64), s390x `Failed asserting that two strings are identical` (a curl call happened); AC36 `Expecting [] not to be empty 'no line names the path repository ../sibling-package and docs/profile.md'`; the 12 Python cases `no single paragraph or bullet states: ...`.
- Green by design (they keep existing behavior): AC34 x86_64 (the x64 archive and sum), AC36 the VCS case and the `ci: false` case (no line today). Each is paired with a case that must change.
- Passable: with backed-up copies of WorkflowPlanner.php, SetupCommand.php, docs/profile.md, README.md, environments.md and the git-ignored pitfall-sources.md, a throwaway implementation (variable host ports, a gate-step env, a `uname -m` case in the gitleaks step, a path-repository warning in the setup command, one line per docs rule, a source row citing 350) turned all 12 Pest and 12 Python cases green; under it the full Pest suite passed (822), the whole unittest suite passed (1068 run, 3 skipped) and `sh scripts/check.sh` passed. Files restored, each `cmp` clean, `git status` showing only the gate files.
- Format: none (no Pint or other formatter in this repo's vendor/bin or composer scripts). Static analysis: phpstan.neon.dist covers `src` only.
- Secret scan, one path per call: `ddev exec gitleaks dir --no-banner <file>` on each gate file, each `no leaks found` (8344, 3767, 5602 bytes, and this contract).

## 8. Suite on the gate tip

`sh scripts/check.sh` passes. `ddev exec vendor/bin/pest`: 813 passed, 9 failed, exactly the 9 red cases of sections 2 and 3 (AC33 four, AC34 three, AC36 two). `env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate`: 1068 run, 12 failures, 3 skipped: exactly the 12 new Python cases, nothing else.

## 9. Gate commits

One commit per file, subjects `test(gate): laravel-layer S12e <path>`: 96d44fb (tests/Profile/LocalCiWorkflowTest.php), 33870f8 (tests/Profile/PathRepositoryAdvisoryTest.php), 718e55a (tests/gate/test_local_ci_path_repos_and_stacked_merges.py), then this contract. The lock check may run as one loop over the union of these commits and paths (tests/S12c/CONTRACT.md section 3.1).
