# Changelog

All notable changes to this package are documented here, and the package uses [Semantic Versioning](https://semver.org/).

## 1.2.0 - 2026-12-12

### Highlights

- Improved: A setup rerun keeps the files you changed or deleted, and can restore them on request.
- Improved: The builder checks its skills copies against the installed pack before it starts.
- Improved: Reviewers check that a class named by config can actually be built before any write.

### Agents

- Changed the gate writer to probe passability only in the checkout itself, never in a git worktree or a copy of the repository.
- Changed the builder to compare the project's `.claude/skills/` copies with the installed pack before the first layer and stop on a difference, naming `boost:update`.
- Changed the reviewers and the checker's security lens to check that a class named by a caller or by config can be built at its call site before any write.

### Skills

- Changed `laravel-gated-build` to run a workflow with host-bound services one `act --matrix` leg at a time.
- Added a `laravel-pitfalls` testing note on reading `$argv[1] ?? ''` once in a CLI script under `tests/` and running static analysis on every matrix PHP version.

### Setup

- Changed a `claude-skills:setup` rerun to leave a setup-owned file the project changed or deleted, with `--yes` or after a yes at the prompt, and to report it as the project's.
- Changed `--replace` of `claude-skills:setup` to write nothing on a rerun for a file the project changed, and to point to `--restore` instead.
- Added `--restore=<path>` and `--restore-all` to `claude-skills:setup`, which put the setup's version of a changed or deleted file back.
- Added `laravel.setup_skip`, a list of paths the setup never writes, `--pack-learnings` included; `--check` fails when it keeps a PHPUnit pin on the development database.

### Installation and updates

- Changed the README's update steps to say `boost:update` alone refreshes the skills and a setup rerun is only needed for new setup-owned files.

## 1.1.0 - 2026-12-09

### Highlights

- New: Setup can clone sibling packages a path repository needs before CI installs.
- New: A suite budget calls for a consolidation and speed pass when tests grow too large.
- Improved: Agents wait for every run they start and flag stale skills copies.
- Improved: Reviewers flag review-round test files and costly per-test setup.

### Agents

- Changed the builder, the deep reviewer and the gated build to run every subagent and test run in the foreground, poll one that outlives the Bash time cap, and never end the turn while one is live.
- Changed the builder to stop and name the update steps when its procedures page or a section of it is missing, a sign of a stale skills copy.
- Changed the builder to put the test for a review fix in the feature file it belongs to, never in a file named after the review round.
- Changed the builder to report a full suite run over `laravel.suite_budget` under Open, so a consolidation-and-speed slice gets planned.
- Changed the builder to write its own tests red first in fix rounds too, build key-shaped fixtures from pieces and confirm each push landed.
- Changed the gate writer to run `php -l` only inside DDEV, name the type check and linter for non-PHP gate files, and list locked tests a move supersedes.
- Changed the reviewers to flag review-round test files and per-test setup cost: a database wipe in files that never touch it, and fixed sleeps in racer tests.
- Changed the reviewers to never pass a path list through a shell variable and to rerun a failing check on the base commit before blaming the branch.

### Skills

- Changed `laravel-gated-build` to call for a consolidation-and-speed slice at each release branch and when the suite passes its budget.

### Setup

- Added `laravel.ci_siblings`, which makes the CI workflow clone a Composer path repository's sibling before `composer install`.
- Added `laravel.suite_budget`, the test count and duration past which the gated build calls for a consolidation-and-speed slice.

## 1.0.0 - 2026-12-07

### Highlights

- New: Seven agents build, review and debug Laravel slices against locked gate tests.
- New: A pitfalls skill gives tested fixes, and one setup command gives an isolated gate suite.
- New: Outside builders can build a gated slice under the same lock, gate rerun and review.
- New: Sessions show what is new in each release, and agent learnings can be reported to the pack.

### Agents

- Added the agents as a Claude Code plugin: planner, gate writer, builder, review checker, reviewer, deep reviewer and debugger.
- The builder works against locked gate tests a separate gate writer commits first, with lock checks, revert-to-prove and an independent checker.
- Every agent fixes a defect it finds in the slice or raises it with the owner, never deferring it, and ends its hand-back with one `Learnings:` line or `none`.
- The reviewers give a `Merge:` result line, blocked on any Critical or Important finding or an unmet MUST, and put `Learnings:` last.
- Every agent declares a `tools:` line with Boost's read-only tools named one by one; only the builder and debugger add `tinker` and the browser server.
- Every agent treats a forced `<env>` pin alone as not isolated, since a `DB_DATABASE` in the shell or DDEV's `web_environment` beats it.
- The read-only agents forbid the same file writes and the same git commands that change the working tree or the index.
- The debugger asks or stops rather than guess a host command, and counts `LazilyRefreshDatabase` among the database-wiping traits.
- The debugger writes one `Regression test:` line per test and marks each hypothesis exactly `kept` or `rejected`.
- The builder's hand-back opens with its `Gate flow:` line, with any summary below it.
- The planner fixes each slice's public names and states what an endpoint does with a field of the wrong type.
- The planner pairs a development service with a slice that installs it, and adds a `Not here` line for rulings built in another slice.
- The planner runs a package's route gate with `route:list --json` and scopes a grep that must find nothing to the code.
- The planner lists the locked callers and their amendment when a slice adds a precondition to an earlier slice's call.
- The planner, gate writer and builder run a gate on several Pest groups with one `--group=` flag per id, never a comma list.
- The gate writer works only from the pasted brief and stops on unstated values.
- The gate writer reports `Values chosen:`, `Green by design:`, `Passability:`, `Constraints:`, `Breaks later:` and `Suite:` in its hand-back.
- The gate writer runs PHPStan and Pint on every gate file before it commits it, and never commits a gate file that fails either.
- The gate writer reports every public name it chose under Open and on a `Names chosen:` line, and writes an API sketch for a greenfield slice.
- The gate writer probes passability in a throwaway copy at a git-ignored path inside the project, never under `/tmp` or in the shared working tree.
- The gate writer greps the locked gate tests for each needle before it pins one, and pins structure or intent, never a literal needle.
- The gate writer reads a dependency's write path before a whole-table comparison and scopes the comparison to rows that carry data.
- The gate writer races every write path, interleaves single-use gates and adds a race test for every row lock the plan demands.
- The gate writer pins a row-lock fix by structure, from a query and transaction-event log, and names it under Open.
- The gate writer pins CSRF per state-changing route that gets it only from a middleware group, as a 419 for a request without a token.
- The gate writer words a gate that must pass with several values of a setting `phpunit.xml` forces as a config dataset, never as env vars.
- The gate writer writes Vitest gates for a slice with `resources/js/**`, with Pest and Vitest tests in one gate commit for a full-stack slice.
- The gate writer amends earlier locked gates in the same round when the brief rules a change breaking, and otherwise stops and asks.
- The gate writer gives a criterion the dependency's public contract cannot deliver no test, lists it under Open and still gates the rest.
- The gate writer tags a test for every AC the plan's gate line claims and lists the plan's literal gate command with `--list-tests`.
- The gate writer uses a lagging-replica recipe for read-after-write criteria and amends the doubles of an interface in the same round.
- The gate writer prepares a Testbench scratch worktree with the checkout's `composer.lock` and an app key, and never shares a test database with a running suite.
- The gate writer compares flashed session keys in form-post enumeration checks and pins a security rule's default, condition and refusal as phrases.
- The gate writer gives each post-commit side effect a throwing listener and races a throttle with one correct code in a held burst.
- The gate writer proves a dependency-only slice red against the dependency's previous sha and gives listener-fed state an Octane-clone sandbox test.
- The gate writer has a non-Pest branch and a `## Consolidation` section that accounts for every removed test name.
- The gate writer runs the secret scan as `ddev exec gitleaks` when the host has none, with one path per `gitleaks dir` call.
- The gate writer checks Redis on DDEV before using it and orders the assertions for new content first.
- The gate writer finds an unnamed new column beyond a pinned column list and greps the locked tests for `->up()` when a slice adds a migration.
- The gate writer never counts a queued notification job under `Notification::fake()` and never uses a mail helper for an address that gets no mail.
- The builder runs the gate inside DDEV as `ddev exec "composer test > <file> 2>&1"` and reads the file, since `ddev composer test` can hide the output.
- The builder defers an event or side effect that follows a database write to the commit with `afterCommit`, proven by a rollback test.
- The builder requires a test of its own for each throw or refusal branch added in a fix round, and for each branch a catch block serves.
- The builder greps the locked gate tests for reflection pins before it changes a public signature, and anchors each text insert on a unique line.
- The builder counts a mutation run as red only when its `Tests:` line shows failures, and pastes test counts from the last gate run.
- The builder mutates each guard it adds in revert-to-prove and looks for a second guard when a mutation stays green.
- The builder rechecks a Larastan cache miss or `LARAVEL_VERSION` bootstrap error with one more run before it reports the error.
- The builder keeps host shell scripts to POSIX sh or bash 3.2, and braces a zsh variable before a colon.
- The builder checks for a leftover gate-writer probe at hand-back.
- The builder has a consolidation mode with no behavior change and `tests/` unchanged, reporting duplicates merged, dead code removed and files split.
- The builder checks that every CI workflow reaches the real test database after a setup change pins one, before the first push.
- The builder updates the README and CHANGELOG for its slice, commits without attribution and watches CI after a push the brief asked for.
- The builder pushes and opens a PR only when the brief asks, and a gated PR merges with a merge commit, never a squash.
- The builder uses general-purpose stand-ins for a missing checker or gate writer type, and reads vendor source when Boost's tools are missing.
- The builder builds contradicting locked gate tests to the spec and reports them, never detecting a test fake in production code.
- The builder refuses a brief that points at a draft plan block, and stages deletes and renames only at commit time.
- The builder reports `Checker: not run (caller forbids agents)` when the brief forbids agents, and names the diff range for the caller's review.
- The builder reads the `testing` reference of `laravel-pitfalls` before it writes or runs tests.
- The builder's longer procedures moved word for word into a `laravel-gated-build` reference it reads on demand.
- The builder runs a suite that compares the checkout last, on a frozen tree, after revert-to-prove has restored every file.
- The builder's mutation script counts the pattern's matches before substituting and reads a red run from the `Tests:` line or laravel/pao's JSON.
- The builder checks each reverted file against its saved copy with `cmp` in revert-to-prove, never with `git status`.
- The builder lists locked tests that describe a removed mechanism under Open for a gate writer amendment.
- The builder and the gate writer never start a sub-builder, and the brief format has a "Work alone" rule.
- The builder, gate writer and reviewers run `view:clear` before each Blade proof run.
- A Vitest run that finds no test files is a failure for the builder and both reviewers.
- The reviewers flag an event that fires before the commit, and a row lock the plan demands that no race test pins.
- The reviewers flag a state-changing route whose CSRF comes only from a middleware group and has no 419 test.
- The reviewers rate a gate commit that amends a locked test to settle a gate conflict as Important, unless the decisions log records a ruling.
- The reviewers name each gate path literally in the lock check, and loop over many gate commits in a form zsh and macOS bash 3.2 run.
- The reviewers count a revert-to-prove or mutation red only when its `Tests:` line shows failures.
- The reviewers require an authorization test for every restricted route and check auth flows.
- The reviewers report an AC the plan's gate line claims with no tagged test, and an untested MUST, as findings.
- The reviewers flag a read after a write on a connection with a `read` config unless it reaches the write connection.
- The reviewers rerun a full-suite gate unfiltered on an isolated suite, and report a gate they do not rerun as `claimed, not rerun (<reason>)`.
- The reviewers check PR body gate and lock claims against git, and README enumerations against class constants.
- The reviewers count a widened `->throws()` substring as test weakening, and have an audit mode for a whole package.
- The review checker and both reviewers trace what the called code already guarantees before a `Fix:` that adds a guard.
- The review checker greps `register()` for `config(` reads and flags a view test that asserts text built from the view's own translation key.
- The deep reviewer accepts a constant `SELECT` and the database manual as evidence, and returns learnings as rows ready to paste.
- The deep reviewer finds architecture tests with a word-boundary grep for `arch(`, so `array_search(` no longer matches.
- Added `docs/agents.md` with the agent table and how to define an MCP server inline in a project or user agent.
- `scripts/agent_budget.py` fails an agent whose `tools:` list keeps no tool Claude Code registers, since such an agent has no tools at all.

### Skills

- Added `scripts/learnings.py`, which scrubs hand-back learnings into a local queue and posts them as issues only after your yes, with the digest of the text you were shown.
- The `laravel-gated-build` skill now queues each hand-back's learnings and asks once, at the end of a build, whether to report them.
- Added the `laravel-pitfalls` skill: pitfalls from real reviews, each with its fix, its test and a note on what Boost already covers.
- Added PHPStan rules for those pitfalls, shipped as `extension.neon`.
- Added the `laravel-package-verdicts` skill, a register of use, avoid or depends verdicts on common Laravel packages that a profile can override.
- Added verdicts for `laravel/passkeys` (depends, pre-1.0), `orchestra/testbench`, `spatie/laravel-package-tools`, `spatie/guidelines-skills` and `bacon/bacon-qr-code`.
- The `bacon/bacon-qr-code` verdict notes that `Writer::writeString()` defaults to error correction level L unless `ErrorCorrectionLevel::M()` is passed.
- The verdicts skill says a package built on `Illuminate\Foundation` requires `laravel/framework`, not `illuminate/*`.
- Added a house PHP style guideline (strict types, PHPDocs on every class and method, `@author`, section headers), on by default.
- The house style is switched off with `"laravel": {"house_style": false}` in the profile.
- The house style never mixes single-line and multi-line chaining, and names events by tense and listeners by their action.
- The house style's naming rules apply to new names; a name the project's spec or a past release fixes is renamed only through that spec.
- Added a project files guideline: README, docs, CHANGELOG and LICENSE ship where they apply and are updated in every slice that changes behavior.
- The project files guideline wins over Boost's "only create documentation files if explicitly requested" line.
- The project files guideline puts a CHANGELOG entry under the changelog's unreleased section, in the project's own register.
- The pitfall references describe behavior and no longer cite the pack's own test files.
- `laravel-pitfalls` covers single use, counters and throttles on cache stores: atomic `add` by driver, failover stores, eviction and write-once keys.
- `laravel-pitfalls` covers `RateLimiter` under concurrency, the burn-then-insert deadlock, insert-first single use, claims and give-backs.
- `laravel-pitfalls` covers sign-in and sessions: remember me and `Login`, `password.confirm`, revoking one device and opt-in middleware.
- `laravel-pitfalls` covers lookups by address under a collation, secrets derived from `APP_KEY` and `laravel/passkeys`.
- `laravel-pitfalls` covers queued payloads (users, secrets and locales in the queue).
- `laravel-pitfalls` covers environments: DDEV and CI engines, DDL and connections on MySQL, and Redis on DDEV's shared network.
- `laravel-pitfalls` covers package authoring: dependencies, providers, tagged services, framework internals, Testbench scripts and pruning.
- `laravel-pitfalls` covers package singletons and aliases, and a guarded write through `toBase()->update()` that keeps `updated_at` as it is.
- `laravel-pitfalls` edge validation covers booleans passing an integer check, the trailing-newline regex, raw string ids and a portable LIKE alternative.
- `laravel-pitfalls` adds content tripwires for personal data in logs.
- `laravel-pitfalls` says a catch block inside a transaction rethrows on the failing connection's level, after every fail-closed step.
- `laravel-pitfalls` says a package's styles in a cascade layer lose to unlayered app CSS but beat a layered app unless the app declares the layer order first.
- `laravel-pitfalls` names which deletes fire Eloquent model events, so the docs of a listener-driven feature name the deletes the listener does not see.
- `laravel-pitfalls` says a test asserts the literal text a view shows, and every translation key a view uses exists in the language file.
- `laravel-pitfalls` says a package middleware alias that refuses revoked sessions protects only the routes that carry it.
- `laravel-pitfalls` says a random value in a cache entry gets a letter prefix, since `DynamoDbStore` returns a numeric string as a number.
- `laravel-pitfalls` describes a lockout kept in its own key, stored with `add` so one winner escalates, with escalation measured from the lockout's end.
- `laravel-pitfalls` says `DB::afterCommit()` attaches to the last pending transaction of any connection, so a package defers only on its own connection.
- `laravel-pitfalls` says `#[\SensitiveParameter]` covers only your own frames, so a secret passed to framework or vendor code can leak in a trace.
- `laravel-pitfalls` says moving provider registration into the base TestCase turns unforced registrations into no-ops.
- `laravel-pitfalls` says supersede-by-newest reads `MAX(id)` over all the subject's rows after its own insert commits, never the newest live id.
- `laravel-pitfalls` describes a throttle window kept in two keys, and one cache-store fixed-window recipe.
- `laravel-pitfalls` says `Auth::extend()` binds its closure to the `AuthManager`, so the guard class is named explicitly.
- `laravel-pitfalls` says `testbench.yaml` `env:` misses the framework config in a package with its own `config/` directory.
- `laravel-pitfalls` says a dependency that validates its config at boot gets its config keys from `testbench.yaml` `env:` in a consumer package.
- `laravel-pitfalls` says config handed to another package is forwarded and validated in `booting()`, and tested with reversed provider order.
- `laravel-pitfalls` says a class component takes only its own props in the constructor and uses `Factory::exists()` for a `view-string`.
- `laravel-pitfalls` covers check-then-act across a package boundary, and says `RateLimiter::hit()` is not atomic across processes.
- `laravel-pitfalls` says package routes on a booted app refresh their name and action lookups.
- `laravel-pitfalls` covers a sibling package through a Composer path repository: `options.versions`, the DDEV read-only mount and CI paths.
- `laravel-pitfalls` says never to run a consumer's suite while its path-repository sibling is being built.
- `laravel-pitfalls` says `Notification::fake()` never queues a `ShouldQueue` notification, so each fake is used alone.
- `laravel-pitfalls` says two tokens sharing the deciding key each win their own burn.
- `laravel-pitfalls` says Larastan types `make()` of a binding as its bound concrete class, so an `instanceof` guard is widened with `@var`.
- `laravel-pitfalls` covers a read after a write on a read replica, and says `useWritePdo()` is redundant inside a transaction.
- `laravel-pitfalls` says an InnoDB locking read without a leading index takes gap locks over the scanned range, unlike PostgreSQL.
- `laravel-pitfalls` replaces a locking read through a secondary index the same write changes with an unlocked read and a lock by primary key.
- `laravel-pitfalls` says a per-IP throttle that buckets IPv6 by /64 unwraps IPv4-mapped and NAT64 addresses first.
- `laravel-pitfalls` keys a counter on the database cache store per subject, since the statements it writes tell which subjects exist.
- `laravel-pitfalls` says a PHPUnit `<server>` pin beats the process env while a forced `<env>` pin loses to it, and how a per-engine run handles both.
- `laravel-pitfalls` says per-engine PHPUnit configurations drift from `phpunit.xml.dist`, so a drift test requires every dist pin in each copy.
- `laravel-pitfalls` says a racer child process never inherits a `<server>` pin, so the parent passes it the resolved connection.
- `laravel-pitfalls` builds magic, reset and verification links on the `APP_URL` root by default, since `route()` in a request follows a forged `Host`.
- `laravel-pitfalls` says a decoy branch that stands in for an issuance answers as the issuing branch does, with the same limiter key and Retry-After.
- `laravel-pitfalls` says a store that burns a link by replacing its token hash reports a second consume as `unknown`, never `already_used`.
- `laravel-pitfalls` says to check `instanceof Illuminate\Contracts\Auth\MustVerifyEmail`, and that `markEmailAsVerified()` dispatches no `Verified` event.
- `laravel-pitfalls` says a multi-row burn locks its rows by primary key first in one order, since PostgreSQL's heap order deadlocks it.
- `laravel-pitfalls` runs a hot path's closure directly inside a caller's transaction and writes hot predicates as a `UNION ALL` of index equalities.
- `laravel-pitfalls` says a package without per-engine scripts runs throwaway engine containers on the DDEV network.
- `laravel-pitfalls` keeps a per-request cache on `$request->attributes`, never in a controller property, since the route keeps its controller instance.
- `laravel-pitfalls` says a lookup that decides an outcome after a write elsewhere uses `useWritePdo()` on that one query.
- `laravel-pitfalls` says a route parameter name is grepped against the installed providers' `Route::bind(` and `Route::model(` first.
- `laravel-pitfalls` says a consumer of `laravel/passkeys` registers its provider and `passkeys.user_handle_secret` in its own test setup.
- `laravel-pitfalls` injects actions into controller methods, never the constructor, so a fake or swap made mid-test reaches them.
- `laravel-pitfalls` says a package's member-only route redirects to its own sign-in route only when that route exists, never to `route('login')`.
- `laravel-pitfalls` covers races on issued credentials, security facts reported only on events, locked re-reads and listener-fed state under Octane.
- `laravel-pitfalls` says a throttle that guards a check reserves its slot atomically before the check and gives it back on a pass.
- `laravel-pitfalls` keeps side effects after a commit that removed the old state inside the all-or-nothing unit, or completes them with a record.
- `laravel-pitfalls` says a per-engine composer script passes extra arguments to Pest only after one `--`.
- `laravel-pitfalls` covers `run:` steps under `bash -e`, a mounted DDEV approot, resetting a reused copy and Laravel 13's `PreventRequestForgery`.
- `laravel-pitfalls` covers cache-store numbers that come back as strings, every `Login` listener's strict remember test and `password.confirm` scoping.
- `laravel-pitfalls` explains `composer update --with` for a framework matrix.
- Added a `command-trust` reference to `laravel-pitfalls` for command consent, git identity and containment by file identity.
- Added testing notes to `laravel-pitfalls`: tests named by feature with R and AC ids in Pest groups, Testbench suites and parallel-process gates.
- The testing notes cover several devices in one test, time travel with file sessions, `queue:work` in the suite and rendering a Boost guideline.
- The testing notes say `Event::fake()` honors `ShouldDispatchAfterCommit` while the Queue, Bus, Mail and Notification fakes ignore `afterCommit`.
- The testing notes cover a fresh app with its restore list, an app key for `web` gates and inline `@var` in invalid-input tests.
- The testing notes say Pest's variadic `toContain()` takes no failure message, and a comma list in one `--group=` flag is a single group name.
- The testing notes say `ddev exec composer <script>` keeps a failing script's test output that `ddev composer` drops without a tty.
- The testing notes cover gating a locale before its translations ship, and `route:list --json` in a Testbench package with no App namespace.
- The testing notes say the first route of a name wins, so a does-not-claim test registers the competing route after the package.
- The testing notes say `Livewire::test()` runs without middleware or session, a test artifact that gets no fallback in production code.
- The testing notes say code that reads `$request->session()` is tested through the real route or `$request->setLaravelSession()`.
- The testing notes say TrustHosts is opt-in and a no-op in `local` and under `runningUnitTests()`, so a host test switches it on and resets it.
- The testing notes cover a commit-delay race held open from the model's `creating` and `created` hooks, proven red per engine.
- The testing notes cover a lagging replica faked through `setReadPdo()`, an `ArrayStore` subclass for the counter-expired race and counting hash checks.
- The testing notes cover bind-to-throw, PHP facts that break tests, fake tools on PATH, `pao` output, late racers and ids in string literals.
- The testing notes say a Testbench test publishes an app translation through the namespace override path.
- The testing notes say a test that carries cookies freezes the clock near real time.
- Added a `laravel-gated-build` reference for building from a static HTML prototype, with a marker helper that prints nothing in production.
- Added a front-end testing reference to `laravel-gated-build`: Vitest with `@vue/test-utils`, Storybook accessibility checks and a keyboard table per component.
- The front-end testing reference covers jsdom against Vitest browser mode, Playwright's Chromium on DDEV and axe checks in a real browser.
- Added a Boost guideline that names the front-end gate.
- `laravel-gated-build` runs Laravel work on the pack's agents or on an agent with an explicit `tools` list, never on an unscoped general-purpose agent.
- `laravel-gated-build` says a headless run ends at its process exit, not its first `result` event, and how to resume after the gate commit.
- Added an `as-builder` reference to `laravel-gated-build` for an agent that reads the skill while it is the builder.
- Added an `orchestrator` reference: it never changes the checkout of a builder that may resume, and builds path-repository siblings apart.
- `laravel-gated-build` says a brief names only a per-engine test command the repository has, and states the current return type for a compatible change.
- `laravel-gated-build` checks that the installed skills match the pack before each build, and commits only `composer.json` for a dependency step.
- `laravel-gated-build` runs a setup rerun that changes the workflow through the local CI runner before it is committed.
- The package runner guideline says package classes go in `src/`, `make:` generators write into the skeleton and tests run with `vendor/bin/pest`.
- The package runner guideline says publishing through `vendor/bin/testbench` with `laravel: ./` writes into the package itself.
- The package runner guideline gives a local full run a throwaway `APP_KEY` through the runner, never a key committed into the PHPUnit file.
- Every package runner form carries `env APP_DEBUG=true`, so Boost registers its commands in a package with its own `config/` directory.
- The DDEV runner guideline puts a `ddev exec` command with shell metacharacters in one double-quoted string.
- The DDEV runner guideline says zsh does not split a variable, so several paths are written out or passed inside one quoted `ddev exec` string.
- The DDEV runner guideline finds and kills orphaned Pest runs with `ddev exec "ps -eo pid,args"` and `docker top` before the next run.
- The DDEV tinker form passes its code raw with `ddev exec --raw`, so a `$` is no longer expanded, and points to Boost's `tinker` tool first.
- Every runner guideline says to clear a stale Larastan result cache once before calling PHPStan broken.
- Every runner guideline says to run one suite per test database at a time.

### Setup

> [!WARNING]
> A package whose profile sets no `laravel.branches` gets its setup-owned CI workflow re-planned to `develop` and `v<major>`. List the branches under `laravel.branches` to keep others.

- `laravel-project-setup` asks once per project, for a plugin install, whether to turn on auto-update for the pack's marketplace, and records the answer as `laravel.auto_update_asked` in the profile.
- Added the `--pack-learnings=report|off` option, which writes `laravel.pack_learnings` and adds `.ai/pack-learnings.jsonl` to `.gitignore`.
- The `laravel-project-setup` skill now asks once whether to report learnings to the pack, yes by default.
- Added the `claude-skills:setup` command for apps and Testbench packages: runner, isolated test suite, commit-msg hook, secret scan and `phpstan.neon`.
- The setup gives every project one gate command, `composer test`, and an isolated suite with forced PHPUnit pins and a `<slug>_test` database.
- Added the project profile `.ai/skills-profile.json` for runner, house style, PHPStan level, monitoring, CI workflow, extra steps, verdicts and builders.
- The profile refuses a value with a trailing newline, and `"laravel": []` counts as no options.
- Added `laravel.test_database: ddev`, so a Testbench package on DDEV tests on DDEV's db service with the engine and version of the installed DDEV.
- Added `laravel.test_pins` to override single PHPUnit pins (`SESSION_DRIVER`, `CACHE_STORE`, `QUEUE_CONNECTION`, `MAIL_MAILER`) with a value or `env`.
- Added `laravel.php_matrix`; a package's CI tests every PHP minor from its `require.php` floor to the latest by default.
- Added `laravel.ci_services`, where `["redis"]` adds a Redis service with its host and port to the CI gate job.
- Added `laravel.ci_composer_auth`, which lets the CI `composer install` step read the `COMPOSER_AUTH` repository secret.
- Added `laravel.ci_extensions`, the PHP extensions the setup writes into the CI workflow's `setup-php` step.
- Added `laravel.branches`, the branches a push runs CI on, validated against git's refusals and refusing `main` or `master`.
- The setup defaults `laravel.branches` to `develop`, `uat` and `production` for an application and to `develop` and `v<major>` for a package.
- The CI workflow runs on the long-lived environment branches only, never on `main` or the branch git calls default.
- A package without `laravel.branches` whose workflow pushes on `develop`, `uat` and `production` gets it re-planned to `develop` and `v<major>`.
- The setup creates an empty `CLAUDE.md` before Boost runs, and `tests/Pest.php` for a Pest package without one, never touching either once it exists.
- The setup creates `boost.json` when it is missing, for a non-interactive `boost:install`, and never changes an existing one.
- Every run prints suggested `.claude/settings.json` content with one exact rule for the gate command; the setup never writes that file.
- The PHPUnit pins force `BCRYPT_ROUNDS=4`, as Laravel's app skeleton does.
- On DDEV the setup writes `.ddev/web-build/Dockerfile.gitleaks`, so the local secret scan runs the checksum-verified gitleaks release CI pins.
- The CI database service follows the installed DDEV's engine and version when `.ddev/config.yaml` names none.
- The CI workflow runs unchanged on a local Docker runner such as act, with its hosts and ports read from `CI_*` variables.
- The CI gitleaks step installs the x64 or arm64 archive by `uname -m`, each checked against its pinned checksum.
- The setup detects a Vitest front end, adds `npm run test` to the gate command and Node steps to the workflow, and merges a missing `test` script.
- The setup installs Playwright's Chromium in CI when `package.json` lists Playwright, and adds no Node steps for a pnpm or yarn lockfile.
- The setup merges into a project's files and never replaces what the project has.
- The setup keeps an existing commit hook and `.gitleaks.toml`, and `--check` fails on a hook that accepts non-conventional messages or a narrower gitleaks config.
- The setup warns, without failing `--check`, when a kept commit hook accepts a message with an AI-attribution trailer.
- The setup keeps a PHPUnit file's own test database pin, creates that database on DDEV and in CI, and changes a pin that names the development database.
- `--yes` never replaces a file the project changed or the setup did not write, and the repeatable `--replace=<path>` replaces a named file.
- A run with changes to apply and no way to confirm them writes nothing and exits 2.
- The setup lists every effective option with its source and ends a plan with `<N> changes planned.`, counting the same changes it applies.
- The setup prints the two commands that install the agents plugin until it is enabled, and `ddev restart` after writing DDEV files.
- `claude-skills:setup --check` compares the pack skills Boost installed with the package's copy and fails on a missing or stale file.
- The setup plans Boost's `boost:update` as a consented action when an installed pack skill is stale, and prints the installed pack version.
- The setup warns when Boost's `CLAUDE.md` or `AGENTS.md` lacks the current runner guideline.
- The setup says when Boost's server is not named `laravel-boost` and how to rename it.
- The setup's `.mcp.json` Boost entry runs with `APP_DEBUG=true` in a package, and replaces its own earlier entries without a hand-edit prompt.
- In a Testbench package, `--check` fails when Boost registers no commands, and names workbench files with a doubled `use Workbench\Workbench\...` import.
- A package's `phpstan.neon` checks the existing `src`, `tests` and `workbench/app` directories, so a fresh package passes its own gate.
- The setup's `phpstan.neon` includes Pest's PHPStan plugin when a Pest 5 package requires it, and says when it is missing.
- `--check` exits 0 after the project takes PHPStan over with `phpstan.neon.dist`.
- The setup edits `testbench.yaml` as text, so its comments and blank lines stay.
- The setup warns about Boost output under the Testbench skeleton, a PHP version mismatch, a shadowed `phpstan.neon.dist` and workflows without a database.
- The setup names a Composer path repository the CI workflow cannot resolve.
- The setup suggests `laravel.ci_services: ["redis"]` when a hand-edited CI workflow holds a Redis service the profile does not list.
- The setup refuses an outside-builder name outside `^[A-Za-z0-9._-]{1,64}$` and an extra step holding a Unicode control or format character.
- The setup proposes unrelated personal skills and plugins to hide and asks which MCP servers and connectors to deny, in `.claude/settings.local.json` only.
- A setup rerun lists what was added since the last run and lifts one hiding or denial at a time.
- The setup offers a `chrome-devtools` entry in `.mcp.json` for the browser server you pick, and offers to install `gh`.
- `docs/profile.md` covers the secret scan's scope, `.gitleaksignore`, a local CI run, extra engine jobs and the package release flow.

### Installation and updates

- Added an update notice at session start that names a newer release, its highlights and the update command, at most once a day.
- The update notice also names `composer update michtio/laravel-claude-skills` and `boost:update`, in the profile's runner form, when the project's installed package is behind.
- The update notice and the just-updated message compare prerelease versions such as `1.0.0-beta.1` below their release.
- After an update, the first session start shows the new version's highlights once.
- The update check is off when `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`, `DISABLE_UPDATES` or `DISABLE_AUTOUPDATER` is set.
- The plugin manifests now carry the pack version, so Claude Code can tell when the plugin is behind.
- The README's Upgrading section names each update route, the plugin and the Composer package, and what each one lacks.
- Added `PRIVACY.md`, which names everything the pack sends off your machine and how to have a posted report removed.
- Added GitHub issue forms for learning reports, bugs, skill improvements and feature requests.
- The README's Install section starts with the two `/plugin` commands, then the Composer and Boost steps that deliver the skills.
- The README install blocks run as written from an agent shell and require `"michtio/laravel-claude-skills:dev-develop"` until the first tag.
- The README gives the install order per project kind, the non-interactive Boost recipe and `boost:update` after a DDEV PHP change.
- The README covers installing the skills through skills.sh with `npx skills add michtio/laravel-claude-skills`.
- The README explains using the pack next to `spatie/guidelines-skills` with `"house_style": false`.
- Added an Upgrading section to the README: `composer update`, the setup, `boost:update`, then `--check`.
- The README explains merging a stack of pull requests, and `boost.enforce_tests` for a package.
- Added `scripts/skills_inventory.py`, a read-only inventory of skills, plugins, agents, MCP servers and connectors with their estimated listing cost.
- The inventory flags shadowed skills and agents and an installed pack plugin older than the latest release, and never prints server secrets.

### Outside builders

- Added the `laravel-gated-build` skill, which runs a gated slice through the outside builders the profile names and falls back to `laravel-builder`.
- An outside builder is called as `<command> <brief-file> <handback-file>` on a reset tree, and checked by both lock checks, a gate rerun and the review checker.
- An outside builder exits 0 when done and 3 when unavailable; any other exit, or a passed `timeout_minutes`, counts as failed.
- `docs/brief-format.md` and `docs/outside-builders.md` define the brief, the hand-back and the protocol for any builder.
- `scripts/handback_check.py` checks a hand-back's required lines, the last one `Learnings:`, and refuses a brief with no usable `Gate commit:`.
- `scripts/builders_check.py` skips a builder with an unsafe name, command or timeout, and `scripts/run_builder.py` runs the checked list.
- `scripts/suite_guard.py` disqualifies a builder that changes the files deciding test isolation, or adds a wiping test to a suite that is not isolated.
- `scripts/suite_guard.py wipers` also finds `migrate:fresh`, `migrate:refresh`, `migrate:reset` and `db:wipe` called through the artisan helpers.
- The gated build prints the builder commands and runs none without your yes, and `scripts/builder_trust.py` remembers confirmed builders per machine.
- A trusted builder runs without asking, unattended runs included, until its name, command, timeout or the repository file it runs changes.
- The trust file lives outside the repository with mode 0600, keyed on the repository, its origin and the builder's exact name, command and timeout.
- The trust file moves with `XDG_CONFIG_HOME` or `LARAVEL_CLAUDE_SKILLS_TRUST_FILE`.
- A trusted command that runs a repository file is keyed on that file's sha256, and a task runner is marked `(runs repo code)`.
- A command with shell syntax, `$` variables, inline code or `env -C` is never trusted and never runs through the gated build.
- `builder_trust.py list` and `builder_trust.py remove` show and revoke trusted builders.
- A partial yes to the builder commands runs none of them and records none as trusted.
- The gated build's report lists each builder allowed to run, with its trust mark, on a `Confirmed:` line.
- The gated build's report treats a failed reset as a harness error, never as the builder's failure.
- `docs/outside-builders.md` says the builder command runs through `sh -c` and is shell source.
- Added a benchmark, `evals/benchmark/run --builder <command>`, that runs six Laravel 13 tasks with any outside builder and reports each task's result.
