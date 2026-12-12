# Gate contract: the S11d field fixes left open (pack side)

Slice S11e of the laravel-layer spec, pack side: a small follow-up that closes the three gaps-log rows still open after S11d, rows 300, 301 and 302 of the git-ignored `internal-docs/skills-gaps.md`. No new requirement: the rows are field findings against R1 and R2 (pitfalls) and R4 and R8 (the setup and Boost's runner forms).

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes each row in `skills-gaps.md` with the commit that fixed it.

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_counter_windows_and_custom_guards.py'
python3 -m unittest discover -s tests/gate -p 'test_testbench_runner_posix_docs.py'
ddev exec vendor/bin/pest tests/Profile/BoostCommandsInTestbenchTest.php
ddev exec vendor/bin/pest tests/Setup/SetupCommandTest.php tests/Profile/RunnerGuidelineAdvisoryTest.php tests/Profile/S9d1OutputTest.php tests/Profile/InstalledSkillsCheckTest.php
sh scripts/check.sh
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
ddev exec vendor/bin/pest
```

## 1. How content is read

As in tests/SkillContent/CONTRACT.md section 1: a rule counts only when one paragraph or bullet (one line of the file) carries all of its operative words. Patterns are case-insensitive except tokens wrapped in `(?-i:...)`. The file holding the rule keeps its `Gap:` line (R1), and its `## <stem>` section in `internal-docs/pitfall-sources.md` cites the row as `skills-gaps row 300` (R2; checked where `internal-docs/` exists). The exact patterns are in the test file.

## 2. Row 300: a counter kept in two keys (`test_pitfalls_counter_windows_and_custom_guards.py`, `CounterKeptInTwoKeys`)

In `resources/boost/skills/laravel-pitfalls/references/single-use-and-counters.md` only (the brief names the reference), each on one line:

1. A counter and its window start kept in two keys and written counter first are not atomic (or: the missing start is ambiguous): words `two keys`, `counter first` (or `count first`), `not atomic` or `ambiguous`.
2. The start-first layout: the window start is written first with `add`, and that add decides ownership of the window: `start`, `first`, `add`, and `owns`, `ownership`, `arbiter` or `decides`.
3. The counter's key is keyed by the window start: `counter` and `keyed by the start` (also `derives from`, `carries`, `includes`, with `the`, `its` or `that`, and `window` optional).
4. A stale start moves on by whole windows, with the step written out: `stale`, `whole window(s)`, and `old + W * floor((now - old) / W)` in any variable names (`$start + $window * floor(($now - $start) / $window)` matches).
5. Tests assert a throttle window by allowed and refused hits, not by key names: `allowed` (or `let through`, `accepted`), `refused`, `key name(s)`.

The row also suggests an interleaving store double for the gap between the two writes; the existing interleaving recipe (row 111, "How to test it") already covers every store step, so the gate does not pin a second line for it.

## 3. Row 301: custom guards inside `Auth::extend()` (`CustomGuardsInAuthExtend`)

In `references/testing.md` or `references/sessions.md` (the builder's choice), each on one line:

1. `Auth::extend()` binds its closure to the `AuthManager` (case-sensitive), so `self`, `static` and `$this` inside it build the manager: words `Auth::extend()`, `AuthManager`, `binds` or `bound`, `self`, `static`, `$this`.
2. Name the guard class explicitly inside the closure: `Auth::extend()`, `name(s|ing) the guard class`, `explicit`.

Evidence for the wording (laravel/framework in vendor): `Illuminate/Auth/AuthManager.php:277-288`, `extend()` passes the closure through `bindCallbackToSelf()`, and `Illuminate/Support/RebindsCallbacksToSelf.php:17-29` rebinds an anonymous closure to the manager (a `static fn` too: `bindTo(null, static::class)` keeps the manager as its scope, so `self` and `static` still resolve to `AuthManager`). `Auth::provider()` (`AuthManager.php:297-302`) stores the closure as given and does not rebind it, so the gate does not ask for `Auth::provider()`, and the pack must not say that `provider()` rebinds (the row's suggested fix says "(and `Auth::provider()`)"; that half is not supported by the source).

## 4. Row 302: what Testbench does with `env:` (the finding)

Reproduced in a scratch package inside this repo's DDEV project, run through this pack's vendor (orchestra/testbench-core v11.6.1, laravel/boost v2.10.4, laravel/framework 13.44.1), with the setup's `testbench.yaml` (`laravel: ./`, `env: {APP_DEBUG: true}`) and a package `config/` directory holding one file (as an auth package has `config/package.php`): `config:show app` prints env `production`, debug `false`, and `list boost` fails with `There are no commands defined in the "boost" namespace.` The scratch package was deleted afterwards.

The mechanism, testbench-core v11.6.1:

1. `vendor/bin/testbench` builds a `Commander` (`src/Console/Commander.php`). `laravel()` first calls `Testbench::createVendorSymlink($APP_BASE_PATH, ...)` (`Commander.php:150`), which boots a whole throwaway application with `static::create(basePath: $basePath, options: ['extra' => ['dont-discover' => ['*']]])` (`src/Foundation/Application.php:159-161`): no `env` from testbench.yaml.
2. Booting it runs `Orchestra\Testbench\Bootstrap\LoadConfiguration`, which caches the framework's default configuration files in a static, once per process: `static::$cachedFrameworkConfigurations ??= new Repository(... require $path ...)` (`src/Bootstrap/LoadConfiguration.php:72-76`), for any base path that is not the default skeleton. `vendor/laravel/framework/config/app.php:45` reads `'debug' => (bool) env('APP_DEBUG', false)` at that `require`, so the cache holds `app.debug` false and `app.env` production.
3. Only the second, real application gets testbench.yaml's `env` (`Commander.php:160-165`, `'extra' => $this->config->getExtraAttributes()`, whose `env` is `src/Foundation/Config.php:291`), applied by `LoadEnvironmentVariablesFromArray` (`src/Foundation/Application.php:394`). So `env('APP_DEBUG')` is true afterwards.
4. But its configuration takes each framework file it does not find in the base path's `config/` from the cached repository (`LoadConfiguration.php:88-101`). The base path's `config/` is used whenever it exists (`LoadConfiguration.php:175-179`); a package with its own `config/` and no `app.php` therefore gets the cached `app` section: debug false. Boost's `shouldRun()` then returns false (`vendor/laravel/boost/src/BoostServiceProvider.php:211`, not local and `config('app.debug')` not true), and it registers no commands.
5. A package with no `config/` directory loads Testbench's skeleton `config/app.php` fresh, after the env is applied, and works: verified (debug true, `boost:update` and `boost:mcp` listed). That is why the bug shows only in some packages.
6. Testbench's own fallback does not rescue it: `src/Foundation/Bootstrap/EnsuresDefaultConfiguration.php:29-38` skips `APP_DEBUG` when `Env::has('APP_DEBUG')` (line 35), and in 11.6.1 it passes a list of one-key maps to `$config->set([...])`, which writes them under the config key `0` instead of `app.debug` (runtime check: `config('0')` held `[['app.key' => ...], ['app.debug' => true]]`, `config('app.key')` was null). With no `env:` key at all, debug stays false too (verified).

What was tried, each in the scratch package with its own `config/`:

| Mechanism | `app.debug` | `boost:*` listed |
|---|---|---|
| testbench.yaml `env: {APP_DEBUG: true}` (the setup's) | false | no |
| no `env:` key; `env:` without APP_DEBUG; `env: {APP_ENV: local}` | false | no |
| `.env` in the package root with `APP_DEBUG=true` and `APP_ENV=local` | false | no |
| process environment: `APP_DEBUG=true php vendor/bin/testbench ...` | true | yes |
| `ddev exec APP_DEBUG=true php vendor/bin/testbench ...` (separate args), `ddev exec env APP_DEBUG=true php ...`, `ddev exec --raw -- env APP_DEBUG=true php ...` | true | yes |
| testbench.yaml `workbench: {discovers: {config: true}}` plus `workbench/config/app.php` returning `require` of the framework's `config/app.php` (`LoadConfigurationWithWorkbench.php:31` and `:50`, the workbench file is required fresh) | true | yes |

Two mechanisms work: a process-environment prefix in the runner form (it is set before the throwaway app caches the framework config), and Testbench's workbench config discovery with a workbench `config/app.php`. testbench.yaml `env:` alone and a `.env` file cannot work in a package that has a `config/` directory on 11.6.1.

## 5. The runner forms reach Boost's commands (`tests/Profile/BoostCommandsInTestbenchTest.php`, section 1)

The runnable package: the committed `tests/Fixtures/package`, plus `config/example.php`, set up with `--yes` (host and DDEV runner), then its `vendor` symlinked to this pack's vendor and `bootstrap/cache` and `storage/` created. Every child process runs in the package root with only `PATH` and `HOME`, never the suite's environment. A leading `ddev exec ` (or `ddev exec --raw -- `) is dropped, since the suite runs in the DDEV web container, and one pair of surrounding double quotes is removed; the trailing Boost command is replaced by `list boost`.

1. The runner guideline's form, from its `- Artisan:` line (`` run `<form> <command>` ``), followed by `boost:update`: the output lists `boost:update` and `boost:mcp`, never "There are no commands defined" (host and DDEV package).
2. The `.mcp.json` `laravel-boost` server with `boost:mcp` replaced by `list boost`: a `ddev exec` argv is joined into one `bash -c` line, as DDEV does; a `ddev exec --raw --` argv and a host argv run as given. A host entry's `env` map is applied to the child, as Claude Code applies it; a `ddev` entry's `env` map is not (it would reach the DDEV binary on the host, never the container). The output lists `boost:mcp` (host and DDEV package).

   Amended (orchestrator ruling on S11e, pending the owner): the host package entry must run on Windows, so it is `"command": "php"`, `"args": ["vendor/bin/testbench", "boost:mcp"]` and `"env": {"APP_DEBUG": "true"}`, never `"command": "env"`. The setup owns `env.APP_DEBUG` of that entry, besides `command` and `args`; other keys of `env` are the user's. The DDEV entry stays `ddev exec env APP_DEBUG=true php vendor/bin/testbench boost:mcp` (it runs inside Linux). Section 3 of the test file pins:
   - a set-up host package writes exactly that `command`, `args` and `env.APP_DEBUG` "true" (also `tests/Setup/SetupCommandTest.php`, "detects a Testbench package and points MCP at testbench on the host");
   - an earlier host entry, the unprefixed `php vendor/bin/testbench boost:mcp` or the `"command": "env"` one with `APP_DEBUG=true` in its args, is migrated to that entry by `--yes`, and neither `--check` nor `--yes` prints `edited by hand: .mcp.json`; `--check` exits non-zero (a change is planned). Each is run with the state file recording it as an earlier run did (the sha256 fingerprint of its `command` and `args`, the part that run owned) and with no record of it (the `.mcp.json` key removed from the state file's `files`);
   - a revert is a hand edit: when the state records the current run's entry (as `applied()` leaves it) and the file holds either earlier host form, both `--check` and `--yes` print `edited by hand: .mcp.json` (the user went back to the old entry on purpose, so the setup asks);
   - a key the user added to `env` (`BOOST_LOG`) is kept, by a rerun and through a migration, and is not a hand edit (`--check` exits 0 on a current entry with the extra key);
   - a hand-edited `command` (`php8.3`) still prints `edited by hand: .mcp.json`, and `--check` exits non-zero (green on 0c0e9b1 by design; turns red if the planner stops fingerprinting `command`).
3. Every backticked span or fenced-block line in README.md's `## Upgrading` section that holds `vendor/bin/testbench` and `boost:update` (at least one): run against the DDEV package, each lists `boost:update`.
4. README.md and docs/profile.md each carry one line saying the command-line form `env APP_DEBUG=true ...` needs a POSIX shell, so Windows hosts use WSL, Git Bash, or set APP_DEBUG in the shell (`tests/gate/test_testbench_runner_posix_docs.py`: words `env APP_DEBUG=true`, `POSIX shell`, `Windows`, `WSL`, `Git Bash`, and `set ... APP_DEBUG ... shell` within one sentence).

Either working mechanism from section 4 passes these tests; they do not read testbench.yaml. Proven with an env prefix (section 8).

## 6. `--check` fails when the boost namespace has no commands (section 2 of the same file)

Public name chosen by the gate writer (the brief gives none): `Michtio\LaravelClaudeSkills\Setup\BoostCommandsSource`, an interface with `read(string $root): ?array`, returning the names of the commands in the `boost` namespace (`boost:update`, `boost:mcp`, ...), an empty list when there are none, or null when the list cannot be read (no `vendor/bin/testbench`, the process did not start, unparsable output). The setup resolves it from the container, like `DdevDatabaseSource`, and the provider binds the default with `bindIf`, so a test can bind its own.

1. In a set-up package (host and DDEV), `--check` with a source that returns `[]` exits non-zero and prints exactly one line that names `boost` and says `no commands` (or `no boost commands`); the source was asked about the project root. This holds when the plan is otherwise empty.
2. A source that returns the commands: exit 0, `No changes`, no such line.
3. A source that returns null: no such line and exit 0 (the setup cannot tell, so it does not fail on this ground).
4. The default source, on the runnable DDEV package of section 5, returns a list holding `boost:update` and `boost:mcp`. It runs the command list in the project root the way the documented runner form does (the same mechanism, so an env prefix if the runner form carries one), inside the current environment, never through the `ddev` binary: the setup runs inside the container (`ddev exec vendor/bin/testbench claude-skills:setup`), where no `ddev` exists.
5. The default source, through `--check` on the runnable DDEV package with `BOOST_ENABLED: false` added to testbench.yaml's `env` map (an entry the setup does not own): exits non-zero with the one line of item 1.

Apps are not constrained here (no source behaviour is pinned for an app).

## 7. Amendments (pins that forbade the env-prefix route)

The brief allows either mechanism. Five locked assertions pinned the plain package forms exactly, so the env-prefix route could not pass without editing gates. Each was relaxed to accept an optional prefix of `env ` and `APP_DEBUG=true` or `APP_ENV=local` words before `php vendor/bin/testbench`, and nothing else:

- `tests/Setup/SetupCommandTest.php`: the host package `.mcp.json` server (since section 9: exactly `php`, `vendor/bin/testbench boost:mcp` and `env.APP_DEBUG` "true"), the DDEV package server (`ddev exec [env ][APP_DEBUG=true ]php vendor/bin/testbench boost:mcp`), and the DDEV runner guideline's form.
- `tests/Profile/RunnerGuidelineAdvisoryTest.php` ("names AGENTS.md too ..."), `tests/Profile/S9d1OutputTest.php` (the runner-form boost:update dataset, now regexes), `tests/Profile/InstalledSkillsCheckTest.php` (the runner-form dataset, now regexes; the app rows keep their forms).
- `tests/gate/test_s6b.py` (`PackageGateInDdev`, the composed CLAUDE.md form).

Grep for every remaining form (`exec php vendor/bin/testbench`, `'php', 'vendor/bin/testbench'`, `php vendor/bin/testbench boost`, `testbench', 'boost:mcp'`) over `tests/`: only docblocks and test descriptions (`SetupCommandTest.php:35`, `:111`, `InstalledSkillsCheckTest.php:20`), a setup invocation (`test_s9b_ddev.py:48`) and a command the s6b test runs itself (`test_s6b.py:323`) remain; none asserts the form. tests/S11d/CONTRACT.md section 9 still names the plain form as the DDEV package form; it now adds "or that form with the env prefix of tests/S11e/CONTRACT.md section 7".

## 8. Proofs

- Red on develop (a9826b1): the seven Python cases fail on their missing line; the Pest cases fail on `There are no commands defined in the "boost" namespace.` (sections 5.1, 5.2, 5.3), on the missing interface (6.1 to 6.4), and 6.5 on no line and exit 0.
- Passable: with backed-up copies of `src/Setup/Project.php`, `src/Console/SetupCommand.php`, `src/LaravelClaudeSkillsServiceProvider.php` and `README.md`, an env-prefix mutation (`APP_DEBUG=true` before `php vendor/bin/testbench` in `artisan()` and `boostMcpServer()`, `env` as the host MCP command, the README form prefixed, the interface plus a process-backed source bound with `bindIf`, and a `--check` line and failure) turned all eleven Pest cases green, and the five amended files stayed green (65 passed) with it and without it. The whole Pest suite under that mutation, before the amendments, failed exactly the five pins of section 7. Files restored, each `cmp` clean, the two new `src/` files removed, `git status` showing only the gate files. The Python cases went green with candidate lines appended to `single-use-and-counters.md` and `testing.md` and two source lines in `pitfall-sources.md`; all three restored, `cmp` clean.
- The workbench-config route was verified by hand (section 4 table), not through these gates; the S9d1 and S9b testbench.yaml pins (`TestbenchYamlTextEditTest.php`, `S9d1RunnerTest.php`, `SetupIsolationTest.php:842`, `:864`) assert exact `env` maps and kept lines, so check them before choosing it.

## 9. Amendment for the Windows-portable host entry (orchestrator ruling, at 0c0e9b1)

- Red at 0c0e9b1: the host entry is written as `"command": "env"` ("writes the host package entry ...", the two `env command` migration rows exit 0 because nothing is planned, the unprefixed rows and both `env` key tests fail on `command` `env` and a missing `env.APP_DEBUG`); `SetupCommandTest` host case fails on `command`; the POSIX docs gate fails for both files. Green by design: the hand-edited `command` case.
- `tests/Profile/EarlierPackageMcpEntryTest.php` is the builder's own G3 test and pins the host entry as `env` (its "writes the prefixed entry" host row, and the host note that names `Project::PACKAGE_ENV`); the builder updates it with the change.
- Passable: with backed-up copies of `src/Setup/Project.php`, `src/Setup/Planners/McpPlanner.php`, `README.md` and `docs/profile.md`, a mutation (host entry `php` with `env.APP_DEBUG`, the planner owning `env.APP_DEBUG` in its fingerprint and write, recognizing both earlier host entries and their recorded fingerprints, and the POSIX line in both docs) turned every case green; files restored, `cmp` clean.

## 10. Amendment: a real "no record" and the revert (coordinator, at 675e333)

The "no record" migration rows used to leave the record `applied()` wrote, so they accepted a recorded current fingerprint, which is the case of a user reverting to the old entry. They now delete `files[".mcp.json"]` from the state file. A new dataset, "reports an earlier host entry as edited by hand when the state records the current entry" (unprefixed and `env` command), pins the revert. Red at 675e333 (`Expected ... To contain: edited by hand: .mcp.json`, from `--check`), because `McpPlanner::isEarlierPackageEntry()` also accepts `$recorded === JsonFile::fingerprint($wanted)`. With that third clause removed (backed-up copy, restored, `cmp` clean), BoostCommandsInTestbenchTest and EarlierPackageMcpEntryTest pass (30 tests).
