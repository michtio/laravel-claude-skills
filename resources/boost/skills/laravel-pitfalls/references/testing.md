# Testing notes: names, package suites, concurrency gates and HTTP tests

Gap: covered partly by Boost (testing-best-practices, rules/naming.blade.php: "Naming tests"; rules/isolation.blade.php: "Framework fakes")

Boost's testing skill covers how to name, structure and isolate a test. These notes cover what it leaves out: naming tests so they stay readable and runnable as gates, package suites under Testbench, tests that need real parallel processes, HTTP tests that simulate several devices, and framework behaviors that make a correct test fail or a wrong one pass.

## Names and groups

- Test files are named by feature (`TokenRulesTest.php`, `SignInThrottleTest.php`), never by the slice, round or ticket that wrote them.
- Test descriptions read as sentences about behavior (`it('refuses a code that was already used')`), so a failure line explains itself.
- R and AC ids go in Pest groups: `->group('R8', 'AC8')`, so traceability survives a rename and `--group=AC8` runs exactly that criterion.
- Never put a slice or round id in a file, helper, class, constant or comment name, nor in string literals (routes, cache store names, container keys, temp file prefixes): those ids mean nothing a month later.
- Run gates as `--group=<id>` (or a file path), not a word filter that depends on description prefixes: a plain `--filter` is a case-insensitive match on the generated test name, so it only works while every description happens to hold the word.
- `vendor/bin/pest --list-tests --group=AC8` lists exactly the tests in that group: check the selector before you rely on it.
- A gate on several groups repeats the flag, one `--group=` per id (`--group=R3 --group=R4` selects the union): Pest 4 and 5 (PHPUnit 12 and 13) read a comma list (`--group=R3,R4`) as a single group named `R3,R4` and answer `No tests found`.
- `->group()` chains anywhere on a test, before `->with()` or `->throws()` as well as after.
- A rename script changes only the description line (the `it(` or `test(` line) and the closing `})` line of each test, so the diff is two lines per test and `git diff -M` still shows each renamed file as a move.
- A rename also greps `src/` and the docs for the old test names and file names and updates every citation (a "Proven by" docblock, a README line) in the same change, or the citations point at tests that no longer exist.
- Gate files named by feature replace Boost's file-layout rule (`{ClassName}Test.php` at the class's path, in testing-best-practices): a gate file covers one behavior across classes, so that Boost review item does not apply to gate files.
- Split a gate file only together with its helpers: Pest loads every test file, so a global helper defined in two files is a fatal redeclare.
- Global helper functions in a test file carry a prefix unique to their file (`tokenRulesMakeCode()`), so two files never define the same name.

## Helper scope

- A single-file run (`vendor/bin/pest tests/Feature/OneTest.php`) loads only that file, so a helper function defined in another test file is an undefined function there, while a `--filter` run over the directory passes.
- Shared helpers are autoloaded, namespaced classes under `tests/Support` (`Tests\Support\Devices`), never functions in another test file.

## Assertions

- Assert on the specific address (`someone@example.test`), never on a bare `@`: an anonymous class name contains `@anonymous`, so "no `@` in the log" fails as soon as a class name is logged.
- A "writes only in services" architecture rule must cover every way to write: `save(`, `update(`, `create(`, `increment(`, `delete(` and fluent `DB::table(...)` writes, not only `insert(`.
- Or check writes by behavior: run the code against a query-log listener (`DB::listen`) and assert which classes the writes come from (their call stack).
- A grep architecture test is advisory: it checks spelling, not behavior, and a new write style passes it.
- Assert the literal text a view shows (`assertSee('Sign out everywhere')`), never text built from the same translation key the view uses (`__('auth.sign_out_all')`): a missing key renders the key itself on both sides, so the test stays green. Check that every key a view uses exists in the language file (`lang/<locale>/*.php` or `lang/<locale>.json`) for each locale the app ships.
- Mark a helper `@phpstan-impure` when it wraps a repeated call whose result changes (a cache add, a lock, a clock) and PHPStan reports a later call "always false"; never suppress the report with an ignore or an assert.
- `Notification::fake()` swaps the notification channel manager, and the fake's `send()` only records through `sendNow()`, so a `ShouldQueue` notification never reaches the queue: under `Queue::fake()` the count of `SendQueuedNotifications` jobs stays at zero for every implementation. For that pair use each fake alone: `Queue::fake()` alone to count queued notification jobs, `Notification::fake()` alone to read what was sent.

## Package suites under Testbench

- Register the package provider in the base TestCase's `getPackageProviders()`, once for the whole suite; register per test only when a test is about registration, and say so in the file's header.
- A probe without the provider registered gives a false result: `app(Auditor::class)` resolved twice returns two objects, which looks like "not a singleton" when the provider simply never ran.
- `uses(TestCase::class)` in test files plus a folder-level `pest()->extend(TestCase::class)` in `tests/Pest.php` throws `TestCaseAlreadyInUse` on every such file: pick one place for the base case.
- `mergeConfigFrom` merges only the first level of a package config (an `array_merge`). Setting `config(['pkg.tokens.limit' => 5])` before the provider registers makes `pkg.tokens` a one-key array and drops its other defaults.
- Set nested package config after the provider is registered; when config must precede registration (a boot-refusal test), set whole sub-arrays (`config(['pkg.tokens' => ['limit' => 5, 'ttl' => 600]])`) with every key.
- When the provider backfills missing nested keys from code constants, one test asserts the config file's nested defaults equal those code constants: a suite that always sets config before registration never runs on the published file's nested defaults, and the backfill hides any drift.
- `app()['env'] = 'production'` makes `app()->environment('testing')` false for the rest of the test, so an outside-testing branch runs in-process; restore it in `afterEach` if later code needs it.
- Moving registration into the base TestCase makes every unforced `app()->register(Provider::class)` that follows a config change a silent no-op (the provider is already registered, so nothing boots on the new value): convert each one to `force: true`, including tests that assert a boot succeeds, put `$this->createApplication()` inside the try of a boot-refusal test, and pin the move with a scan that no unforced registration is left in those files.
- `app()->register(Provider::class, true)` (force) registers a fresh provider and, on a booted app, runs its boot again, so a boot-time refusal can be asserted per config value in one test.
- A "cannot be resolved" branch is observable: bind the class to a closure that throws (`app()->bind(TokenThrottle::class, fn () => throw new RuntimeException('unresolvable'))`), force-register the provider, and assert the boot check's error for a resolution that failed. Try a throwing binding or a fake before calling a branch untestable.
- A criterion about an env value read at boot runs in a fresh app beside the test's own: `Application::create(null, null, ['extra' => ['providers' => [...], 'env' => ['KEY=value'], 'dont-discover' => ['*']]])` (testbench-core 11) leaves the keys in `$_ENV` and `$_SERVER`, disables putenv until terminate, and makes the fresh app the container and facade root, so the helper restores in a `finally`: unset each key it set from `$_ENV` and `$_SERVER`, then `Env::enablePutenv()`, `Container::setInstance($testApp)`, `Facade::clearResolvedInstances()` and `Facade::setFacadeApplication($testApp)`, with `$testApp` the test's own application.
- A Testbench gate that sends a request through the `web` middleware group needs an app key: set `config(['app.key' => 'base64:...'])` in the test, never in `phpunit.xml`: the setup owns the PHPUnit pins and a gate writer may not edit them (and only CI exports an `APP_KEY`, so the gate would pass there and fail locally).
- An invalid-input test may narrow the value it feeds a typed double with an inline `/** @var class-string $class */`, against Larastan's "no inline @var" guidance, because the test exists to probe the runtime guard; say why in the test name.
- Laravel's route collection keeps the first route of a name (`addLookups()` and `refreshNameLookups()` skip a name already in the lookup), so a test that a package does not claim name X registers the competing app route after the package, as an app's routes load after package providers boot, and counts the routes named X (`route:list --json`, or the collection's routes); `getByName(X)` alone answers the first route and stays green when the package claims X too.
- In a Testbench package with `laravel: ./` and no App namespace in composer.json, `route:list` in text form fails with `Unable to detect application namespace.` (it shortens controller names with `getNamespace()`); `route:list --json` works and lists every route.
- Counting hash checks needs a counting `HashManager` subclass bound before the class is first resolved (`app()->instance('hash', new CountingHashManager(app()))`), with the class injecting `HashManager`: `Hash::partialMock()` gives a manager mock with no config (500), and a class that injects the `Hasher` contract gets `hash.driver`, not the `hash` manager the facade fakes.
- A service typed on the `Hasher` contract resolves `hash.driver`, not the `hash` manager, so swapping `hash` is never seen through it: bind a counting decorator as `hash.driver` (`app()->instance('hash.driver', new CountingHasher(app('hash')->driver()))`) and `forgetInstance()` every singleton that already captured the old hasher, before the act.
- Pest's `toContain()` is variadic (`mixed ...$needles`), so a failure message passed as its second argument is checked as a second needle and fails the test: pass messages only to single-value expectations (`toBe`, `toBeTrue`).
- `Auth::extend()` binds its closure to the `AuthManager` (`bindCallbackToSelf()`, also for a `static fn`), so `self` and `static` (and `$this` in a non-static closure) inside it build the manager, not your guard: `new self(...)` in a guard's own static method fails later in `getDefaultDriver()`. `Auth::provider()` stores its closure as given.
- Inside an `Auth::extend()` closure, name the guard class explicitly (`new OtherSessionGuard(...)`), never `self`, `static` or `$this`.
- `Mockery::mock('Vendor\\Missing\\Contract')` declares a type of that name for the rest of the process when none exists, so a swap test for an interface the slice adds would define it for every later test: check `interface_exists()` (or `class_exists()`) first, fail with a clear message, then mock.
- A reflection test over source (every secret parameter carries `#[\SensitiveParameter]`) enumerates classes by namespace or directory, never a fixed class list: a method moved into a new class drops out of a list by name, and the test still passes with fewer assertions.
- A trace-leak test renders the trace with `getTraceAsString()` and runs the report while its `zend.exception_ignore_args` and `zend.exception_string_param_max_len` settings are in force, and restores them in `afterEach`, never before rendering: PHP reads `exception_ignore_args` when the exception is created but applies `exception_string_param_max_len` only when the trace is rendered, so a test that restores first renders under the old settings and can pass with `#[\SensitiveParameter]` removed. Prove each such test red with a mutation that leaks (remove the attribute, or pass the secret on to an unmarked call).

## Concurrency gates in a package

When a criterion needs real parallel requests (an exact limit, a single use), run separate processes against the real database:

- A racer script under `tests/Support` boots Testbench's `Application::create()` (with `['extra' => ['dont-discover' => ['*']]]`), takes the parent's config (app key, database connection, package config) from a JSON file the parent writes, and warms the connection before it races.
- A racer is a child process: it inherits the process environment, which a forced `<env>` pin's `putenv()` changes and a `<server>` pin never reaches, so a configuration that pins the connection as `<server>` only leaves the racers on the container's default engine; pass each child the parent's resolved database connection in the JSON config file, never let it read the connection from its own env.
- The racers wait for a shared start time a few seconds ahead (a barrier), then work through the same items in the same order.
- Shared state lives where every process sees it: the database or Redis cache store, not the array cache the PHPUnit pins set, which lives in one process.
- Exact expected counts (5 sends for a limit of 5, one success per code), so a sequential run passes only when the rule holds, and a broken rule fails by a countable margin.
- Each racer reports whether it arrived late (the clock already past `start_at` before it waited) in its `RESULT:` line, and the parent asserts no racer was late: a racer that boots after the barrier runs alone, and the exact counts still pass with no race.
- Counter and window tests run on every store the package allows (database, Redis, file): stores return their own types (Redis gives numbers back as strings, see [single use and counters](single-use-and-counters.md)), so a window proved on one store can slide on another.
- `ArrayStore` has no `add()` (`Repository::add()` falls back to `get` then `put`), and its `increment()` on a missing key creates the key with no expiry, as Redis `INCRBY` does: a subclass with an atomic `add()` that drops the key once after a failed add stages a counter that expired between the add and the increment in-process, pinning the fixed window's `touch` step without Redis; `travelTo()` an earlier time to stage a window start in the future.
- Each racer prints a `RESULT:` line last, and the parent requires it: a Testbench script that throws still exits 0 (see [package authoring](package-authoring.md)).
- A race whose window is a commit delay (a lower id allocated but not yet committed while a later call inserts and burns) is milliseconds wide, so a free-running racer can stay green after the mutation: hold the row uncommitted from the model's hooks, a transaction opened in `creating` and committed after a sleep in `created`, start each item in a fixed per-item slot so the racers stay in step, and prove the mutation red per engine; never a transaction around the whole call, since REPEATABLE READ on MySQL and MariaDB takes the snapshot at the call's first read, so even a correct implementation cannot see the later row.
- A race on issued credentials (which mailed link or code still works after two sends race) has the racer report what it mailed: on the sync queue the mail jobs run inside the racer process, so a `NotificationSending` listener registered in the racer reads each token or code from the notification and prints it in the racer's `RESULT:` line. The parent consumes the reported credentials oldest first: consuming the newest first burns the older live tokens and hides a double-live bug.
- A throttle racer mixes one correct code into a burst held past the limit (the limit's worth of wrong codes, plus the correct code while they are still in flight) and asserts the correct code answers throttled: a burst of wrong codes only stays green on the broken order, since every attempt is checked before any failure is counted (see [single use and counters](single-use-and-counters.md), Pitfall 13).
- A guarded single-use update also gets an interleaving test (see [single use and counters](single-use-and-counters.md)): under MySQL's changed-rows count a racer can pass by accident.

## A lagging read replica

A lagging replica needs no second database: open a second connection to the test database, start a REPEATABLE READ transaction on it, read once to fix its snapshot, set its PDO as the read PDO with `DB::connection()->setReadPdo($pdo)`, and roll the snapshot back and restore the read PDO in a `finally`; this works on MySQL and MariaDB (REPEATABLE READ is their default) as on PostgreSQL (run `SET TRANSACTION ISOLATION LEVEL REPEATABLE READ` right after the begin), not on sqlite. Plain SELECTs then read the snapshot, a transaction reads the write PDO, and a `lockForUpdate()` on the write PDO does not wait on the snapshot, which takes no locks.

```php
use Illuminate\Support\Facades\DB;

$name = config('database.default');
config(["database.connections.{$name}.sticky" => false]);
DB::purge($name); // a resolved connection keeps the config it was built with

config(['database.connections.lagging' => config('database.connections.'.config('database.default'))]);
$pdo = DB::connection('lagging')->getPdo();
$pdo->beginTransaction();
// PostgreSQL only: $pdo->exec('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ');
$pdo->query('select count(*) from codes')->fetchAll(); // fixes the snapshot

$original = DB::connection()->getRawReadPdo();

try {
    DB::connection()->setReadPdo($pdo);
    // act: a write, then the readback under test
} finally {
    DB::connection()->setReadPdo($original);
    $pdo->rollBack();
}
```

- The connection under test has `sticky` off: once it has written in the request a sticky connection reads its write PDO and the snapshot is never read. Set it before the connection resolves, or `DB::purge()` the connection after setting it; `config()` on an already-resolved connection changes nothing.
- The recipe needs a suite that commits: under `RefreshDatabase`, `LazilyRefreshDatabase` or `DatabaseTransactions` the connection sits inside the test's own transaction, so `getReadPdo()` returns the write PDO for every read and the snapshot is never read. Use `DatabaseMigrations` or `DatabaseTruncation`, a suite that resets its own tables, or leave that connection out of `$connectionsToTransact`.
- The rollback belongs in the `finally`: until the snapshot ends it blocks the next test's `DROP TABLE` or `TRUNCATE`, through a metadata lock on MySQL and MariaDB and an ACCESS SHARE lock on PostgreSQL. Rolling it back is also how a test lets the replica catch up.

## HTTP tests

- JSON test helpers (`getJson()`, `postJson()`, `json()`) send no cookies unless the test calls `withCredentials()`: a remember-me test that sets the recaller cookie and calls `getJson()` gets 401, which looks like a broken recaller.
- `Livewire::test()` renders and calls a component through `RequestBroker::temporarilyDisableExceptionHandlingAndMiddleware()`, which calls `withoutMiddleware()`, so `request()` in a component action carries no session in the test (`$request->session()` throws `Session store not set on request.`) while the real update route (`/livewire/update`) always runs the `web` group: the missing session is a test artefact, so never add a production fallback for it (no `hasSession()` check that falls back to the `session()` store). Starting the store in the test (`app('session.store')->start()`) fixes only code that uses the `session()` helper or the `Session` facade: it does not attach the store to the request, so `$request->session()` still throws and `$request->hasSession()` stays false. For code that reads `$request->session()`, go through the real update route, or attach the store with `$request->setLaravelSession($store)` on the request object the component reads (it sets only that object).
- Laravel's `TrustHosts` middleware is opt-in (`$middleware->trustHosts()`) and sets no trusted hosts in `local` or while unit tests run (`shouldSpecifyTrustedHosts()` is false in the `local` environment and under `runningUnitTests()`), so a test of a host check uses a subclass that overrides `shouldSpecifyTrustedHosts()` and resets Symfony's static trusted hosts and proxies afterwards (`Request::setTrustedHosts([])` and `Request::setTrustedProxies([], ...)` in `afterEach`): the framework's own `TrustHosts::flushState()` resets only the middleware's settings.
- Fixtures for case-sensitive identifiers need a `_bin` collation on MySQL (`->collation('utf8mb4_bin')`): under the default `_ci` collation the fixture table refuses `aBc` after `abc` as a duplicate before the code under test runs.
- `travel()` moves Carbon, not file mtimes: the file session handler compares the session file's mtime with now minus the lifetime, so after a time travel every session written in the test reads back empty while its cookie stays.
- Prove a fail-closed sign-out under a rolled-back consumer transaction on the file session driver, never the database one: the database driver's session row sits in the same database as the rolled-back work, so the follow-up request does not read what production would; on the file driver it reads the real stored session.
- A test that carries cookies between requests freezes the clock near real time (the current time step, for a TOTP test), never at a fixed past date: the response cookies expire relative to the frozen clock, while the test client's `Cookie::isCleared()` compares the expiry with the real `time()`, so every cookie reads as cleared and every request after sign-in reads guest.
- Prefer the database session driver for time-travel tests (it stores the timestamp in the row, which moves with Carbon), or design the code so a missing session value is handled.

## PHP facts that break a test

- Never call `forward_static_call()` outside a class: from a plain function (a file-level Pest helper) PHP throws `Cannot call forward_static_call() when no class scope is active`; use `call_user_func()`.
- PHP refuses argument unpacking after named arguments (`new AuthEvent(name: 'login', ...[$field => $value])` does not compile), so a dataset that varies which named argument is set unpacks the whole set: `new AuthEvent(...['name' => 'login', $field => $value])`.
- A locale test that does not pin copy renders the message in two locales (`App::setLocale('nl')`, build it, then the same for `en`) and requires every subject, action and line except the secret to differ: a missing key falls back to the default locale and fails it.
- To gate a locale before its translations ship, register a marked copy of the package's English lines under the target locale (`app('translator')->addLines(['mail.subject' => '[nl] ...'], 'nl', 'package')`, one call per group), send the notification for real into the `array` mailer (run the queued job, not `Notification::fake()`, which never renders), and assert the marker on the subject and on the line that holds the new phrase: that proves the locale and that the phrase is a translated line, whatever the later translation files say.
- To prove locale behavior without shipping a second language, a Testbench test publishes an app translation of the package at `lang_path('vendor/<namespace>/<locale>/<group>.php')` (Laravel's namespace override path), then calls `app('translator')->setLoaded([])` so lines already loaded are read again; its cleanup deletes `lang_path('vendor/<namespace>')` and the then empty `lang/vendor` as well, or the skeleton keeps it. A missing locale falls back to `app.fallback_locale`, so a test that only checks a line renders is green by design on any build: assert a published line that must differ from the fallback.

## Scripts and runner output

- Gate a shell setup script that talks to one external tool: copy the script into a temp checkout first, then put a fake tool first on PATH (a `ddev` script that logs `$*` and exits 0). The script runs to the end in the temp tree, the log pins the arguments it passes, and the real directory is never touched, which matters when the script's `--force` runs `rm -rf`.
- Before a push, a test that reads an earlier commit (`git show <sha>:<path>`) needs the CI checkout's history: check the workflow's `actions/checkout` `fetch-depth` (`0` is full history) and raise a shallow one under Open.
- A check that parses runner output for test names accepts laravel/pao's form: under an agent environment PHPUnit with laravel/pao prints one JSON object instead of the usual table, failing tests as `Tests\\Feature\\FooTest::test_name`, so parse that JSON.
- Capture a composer script's test output with `ddev exec composer <script>`: `ddev composer <script>` run without a tty (an agent's shell, output redirected) prints only Composer's own failure line when the script fails, so Pest's red reason and its `Tests:` line are lost; both forms return the same exit code.
- A CLI script under `tests/` that static analysis covers (a helper in `tests/Support/` run as `php tests/Support/<script>.php <arg>`) reads `$argv[1] ?? ''` once into a variable at its top and uses that variable: Larastan on PHP 8.5 reports a bare `$argv` as possibly undefined ("Variable $argv might not be defined") where 8.3 and 8.4 passed.
- Run static analysis on every PHP version of the CI matrix before a merge, not only the local one: a rule can pass on one version and fail on the next.

## Several devices in one test

The test client shares one application, so simulating several browsers leaks state between them: the guard keeps the last user, the session store merges the previous attributes, and the cookie jar keeps queued cookies.

- Before each device's request run the four resets: `auth()->forgetGuards()`, `app('session')->forgetDrivers()`, `app()->forgetInstance('session.store')` and `app('cookie')->flushQueuedCookies()`.
- Each device holds its own cookie jar (decrypted values), encrypts its cookies per request with `CookieValuePrefix::create()` like `prepareCookiesForRequest()`, and calls `$this->call()` with them, its own `REMOTE_ADDR` and user agent; read response cookies back with `decrypt($value, false)` and `CookieValuePrefix::remove()`.

## Fakes and afterCommit

- `Event::fake()` honors `ShouldDispatchAfterCommit` (Laravel 11 or later: the fake holds the event until the transaction commits and drops it on a rollback), but the Queue, Bus, Mail and Notification fakes record at push time and ignore `afterCommit`, so a rollback test written with them is red on correct code: never prove an `afterCommit` job, mail or notification through those fakes; assert its effect (a row, a message on a real driver) after the rollback and after the commit. The rollback case runs the write inside the test's own `DB::transaction()` that then throws: a bare write in a `RefreshDatabase` test runs the deferred callback at once and proves nothing.

## Queue workers in the suite

- An in-suite `queue:work` passes `--memory` with a large value: the worker's memory check reads `memory_get_usage(true)` of the whole Pest process, so it exits 12 (`Worker::EXIT_MEMORY_LIMIT`) once the suite grows, and CI (where PHP starts higher) fails first.
- An in-suite `queue:work` also passes `--stop-when-empty`; or process jobs with `Queue::fake()` or the sync connection instead.
- A harness that serves real requests (a browser runner on `php -S`) against a package whose dependency refuses the `sync` queue uses the `deferred` queue connection (when the installed framework has `Illuminate/Queue/DeferredQueue.php`): the job (a mail) runs after the response, in the same process, with no worker.

## Rendering a Boost guideline

- To render a Boost guideline (`resources/boost/guidelines/*.blade.php`) in a test, hide backticks and `<?php` behind placeholders before `Blade::render()` and restore them after, as Boost's renderer does: otherwise a PHP example in the guideline is executed and fails with a syntax error.
- Point `app()->setBasePath()` at a temporary project root holding the profile the guideline reads (`.ai/skills-profile.json`).
