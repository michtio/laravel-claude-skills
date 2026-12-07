# Environments: the local engine, CI and DDEV services

Gap: not covered by Boost

A suite that is green on one machine proves the code against that machine's engine and services. Boost's skills do not cover where DDEV's defaults, a CI workflow and a test database differ, or what a DDEV project actually reaches on its network. Each item here made a suite pass locally against something other than what CI or production runs.

## Pitfall 1: local and CI test different engines

- DDEV picks MariaDB when `.ddev/config.yaml` has no database block (10.11 before DDEV 1.25, 11.8 since), while CI templates often start a mysql:8 service: local and CI then test different engines, with different JSON, collation and locking behavior. Set `database:` in `.ddev/config.yaml` to the engine and version CI and production run, and start the same image in CI.
- `web_environment` in a `config.*.yaml` override is merged key by key with `config.yaml`, and a variable with the same name replaces the person's own value silently. A team override that sets `DB_HOST` or `REDIS_HOST` wins over what a developer wrote; name such keys in the override's comment, or keep them out of the shared file.

## Pitfall 2: moving a suite from sqlite to MySQL

- DDL in a test on MySQL is not rolled back: `CREATE TABLE` and `ALTER TABLE` commit implicitly, so tables a test creates survive a `RefreshDatabase` transaction, and the next test fails with `1050 Table ... already exists`. In-memory sqlite forgot them for free. Drop what the test created in `setUp`, or create test tables once in a migration.
- A Testbench package builds a fresh application for each test, and the old PDO connections stay open: an app built per test leaks connections until MySQL refuses with `1040 Too many connections`. Disconnect every connection in `beforeApplicationDestroyed()` (`DB::disconnect()` for each name in `config('database.connections')`).
- Refuse any database whose name does not end in `_test` (or `:memory:`) in the base TestCase, so a wrong environment cannot drop real tables.

## Pitfall 3: Redis on DDEV's shared network

Every DDEV project's containers join the shared `ddev_default` network, where the hostname `redis` resolves to other projects' Redis containers (round-robin between them) when your project has none. A suite or a build that sets `REDIS_HOST=redis` then reads and writes another project's Redis, a different one on each lookup.

- Before using Redis, check `.ddev/` for the Redis add-on (`docker-compose.redis.yaml` from `ddev add-on get ddev/ddev-redis`) and `ddev describe` for a redis service.
- Address the project's own Redis as `ddev-<project>-redis`, the container name the add-on creates, and give the suite its own Redis database index.
- A resolving hostname (`getent hosts redis`) or a successful connect is never proof that the project has Redis: both succeed against another project's container.
- When CI needs Redis too, start it there (the setup's `laravel.ci_services` option adds a Redis service to its workflow) instead of skipping the tests. A suite that needs a PHP extension the runner lacks (`redis`, `gd`) gets it from `laravel.ci_extensions`, which the setup writes into the workflow's `setup-php` step.

## Pitfall 4: replacing a directory DDEV has mounted

- Deleting and recopying a directory a running DDEV container mounts (an approot a script refreshes) leaves the container on the deleted inode: the next `ddev exec` fails with `OCI runtime exec failed: ... chdir to cwd ("/var/www/html") ... no such file or directory` (exit 127), which a runner then reports as a failing test. Run `ddev stop` before replacing the copy, or sync it in place (`rsync -a --delete` into the existing directory).

## Pitfall 5: resetting a reused working copy

`git reset --hard` plus `git clean -fd` keeps every ignored file the last run left behind (`.env` edits, caches, a sqlite file, compiled views), and a `composer require` changes `vendor/` beyond the reach of any clean.

- A reused copy needs `git clean -fdx` (ignored files too) with vendor/ and .ddev/ excluded, the ignored base files such as `.env` restored from the source, its own dev database emptied, and a fresh `composer install` when `vendor/composer/installed.json` differs from the source's.
- Anchor top-level exclusions: `git clean -fdx -e /vendor -e /.ddev`. An unanchored `-e vendor` excludes every path named vendor at any depth, so published views in `resources/views/vendor/` survive the reset.
- This is a recipe for a person or a tool that owns the copy. Never run it on a project whose ignored files you did not create: they are someone's local setup.

## Pitfall 6: check lines in a CI step

- A GitHub Actions `run:` step runs under `bash -e {0}` by default (`shell: bash` adds `--noprofile --norc -eo pipefail`), so each bare check line (`jq -e '.require' composer.json`, `test -z "$(git ls-files composer.lock)"`) fails the step on its own when it exits non-zero. No `|| exit 1` is needed, and a line that must not stop the step needs `|| true`.

## Pitfall 7: a sibling package through a path repository

Developing two packages side by side, one installs the other from its checkout (`"repositories": [{"type": "path", "url": "../sibling-package", "options": {"symlink": true}}]`).

- A symlinked path repository takes the sibling's version from the branch its checkout is on, so a feature branch there no longer satisfies `dev-develop`: set `options.versions` (`{"vendor/sibling-package": "dev-develop"}`) so the constraint resolves whatever branch is checked out.
- DDEV mounts only the project, so the symlink dangles in the container: add `.ddev/docker-compose.<name>.yaml` that mounts the sibling read-only (`../../sibling-package:/var/www/sibling-package:ro` under `services.web.volumes`), at the same relative path the url names from `/var/www/html`, and run `ddev restart`.
- The symlink tests whatever the sibling checkout holds, uncommitted changes and an unpushed branch included: a green suite proves the pair on this machine, not a released version; check the sibling's state before calling the pair done. Never run the consumer's suite while the sibling is being built (a builder on its working tree): the run tests whatever that tree holds mid-build and fails by it; run it after the build, or against a pinned sibling ref, a `git worktree add` of the sibling at that ref reached at the same relative path.
- A CI workflow checks out only the project, so it cannot resolve the path repository: mount or check the sibling out at the same relative path before `composer install` (the setup's `laravel.ci_siblings` option clones it in its own workflow), or install it from a VCS or Composer repository in CI. A Composer auth secret does not help: a path repository has no host to log in to.

## Pitfall 8: PHPUnit pins and a per-engine run

- PHPUnit writes each `<server>` pin into `$_SERVER` unconditionally, and Laravel's env repository reads `$_SERVER` first, so a `<server name="DB_CONNECTION">` pin beats the process env; a forced `<env>` pin only sets `putenv()` and `$_ENV`, so it loses to a variable the process env already carries. A per-engine run that sets `DB_CONNECTION=pgsql` in the shell is then tested on the pinned engine: drop the `<server>` pin for the variables a run moves (`DB_CONNECTION`, `DB_HOST`) and keep an unforced `<env>` pin as the default, while `DB_DATABASE` keeps its `<server>` twin so the suite stays isolated, or give each engine its own PHPUnit configuration (`-c phpunit.pgsql.xml`). This holds where PHP's `variables_order` includes `E` (DDEV's is `EGPCS`), so the CLI fills `$_SERVER` from the process env. On a setup-owned `phpunit.xml`, the per-engine `-c` configuration is the fix.
- On DDEV the web container carries `DB_HOST=db` (a `web_environment` entry), so a run that names only another engine reaches DDEV's own database and passes: set a `DB_HOST` the engine's service answers to (the sidecar's service name), and add a test that the connection's driver matches what `select version()` reports.
- Per-engine configurations copied from a setup-owned `phpunit.xml.dist` (`-c phpunit.pgsql.xml`, the connection swapped) drift when the setup adds or changes a pin: add a drift test that reads the dist and each copy and requires every dist pin present with the same value except the connection pins, the same test suites and the same source, so a setup update fails the matrix instead of passing on stale pins.
- A package with no per-engine composer scripts and no DDEV sidecars still runs each engine: start throwaway engine containers (`mariadb:11.4`, `postgres:17`) on the DDEV project network, write per-engine PHPUnit configurations into a git-ignored directory (relative paths rewritten for that location, the connection's `DB_HOST`, port, user and password pinned as forced `<env>` plus `<server>`), run each with `-c`, check the engine by reading the sidecar's tables after the run, and remove the containers afterwards.
- A per-engine run counts only after it proves it reached its engine. In a per-engine config copy, forced `<env>` pins alone lose on DDEV: the setup's `web_environment` entries (`.ddev/config.claude-skills.yaml`, written for a package on the DDEV test database) export `DB_HOST`, `DB_PORT`, `DB_USERNAME` and `DB_PASSWORD` into the web container, and Laravel's env repository reads `$_SERVER` first, so such a copy ran green against DDEV's own MySQL. Pin all four as `<server>` entries too, then prove the run: a copy pointing at a nonexistent host fails, or a server-side counter on the engine moves (`Com_insert` from `SHOW GLOBAL STATUS` on MySQL and MariaDB, `tup_inserted` in `pg_stat_database` on PostgreSQL). A green run before that proof counts for nothing.
- A per-engine composer script (`test:<engine>`) passes extra arguments to Pest only after one `--`: with the script written as `@php vendor/bin/pest -c phpunit.mariadb.xml`, `ddev composer test:mariadb -- --filter=Name` appends `--filter=Name` to the script's command (the plain, `@php` and `@additional_args` forms alike), the same call with no `--` drops the argument and runs the whole suite, and a second `--` reaches Pest as a literal `--` and fails. Probe the form once with a filtered run whose `Tests:` count narrows before trusting it; where it does not narrow, run `vendor/bin/pest -c phpunit.<engine>.xml` through the runner and say so, never a silent fallback.

## How to test it

- Engine parity: compare the image in `.ddev/config.yaml` with the CI service image; a test that depends on engine behavior (a collation, a lock) runs on the production engine in both.
- Redis: assert in the suite's bootstrap that `REDIS_HOST` is not the bare `redis` on DDEV.
- Reset: write an ignored file at the root and an untracked file under `resources/views/vendor/` into the copy, reset it, and assert both are gone while `vendor/` and `.ddev/` are untouched.
- CI checks: break the checked file locally and run the step's lines under `bash -e`; the step must exit non-zero at the first broken check.

## Check

Review only.
