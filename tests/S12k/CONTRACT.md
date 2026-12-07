# Gate contract: field learnings from a package's S9 to S11 rounds

Slice S12k of the laravel-layer spec. Gaps rows 399 to 412 (engine matrix, runner output, scratch worktrees, locale gating, route name claims, `route:list` in a package, Host-header links, mutation scripts, Livewire tests, 500 red reasons, wrong-type fields). New requirements R47 to R52 with AC83 to AC99 (PRD, decisions log 2026-11-29). Every choice below is the orchestrator's, pending Michael; where the gate writer chose, the contract says so.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes rows 399 to 412 in `skills-gaps.md` with the commit that fixed them (status cell edited in place, the file never rewritten).

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_engine_config_drift_and_racer_env.py'
python3 -m unittest discover -s tests/gate -p 'test_testing_notes_runner_output_locale_livewire_and_routes.py'
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_host_header_links.py'
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_worktree_runs_name_claims_status_and_wrong_types.py'
python3 -m unittest discover -s tests/gate -p 'test_planner_route_list_and_wrong_type_fields.py'
python3 -m unittest discover -s tests/gate -p 'test_builder_mutation_script_matches_and_test_lists.py'
python3 -m unittest discover -s tests/gate -p 'test_builder_startup_headroom.py'
sh scripts/check.sh
ddev exec vendor/bin/pest
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run (`test_benchmark` compares the checkout before and after), and with no scratch worktree inside the checkout. The Python files carry their R and AC ids in their class docstrings. No PHP changes, so no Pest gate; the Pest suite must stay green.

## 1. Triage: one decision per row

| Row | Decision | Where the rule lives | Builder bytes |
|---|---|---|---|
| 399 | Pack change, docs only: a Pitfall 8 bullet on per-engine `-c` configurations drifting from the setup-owned dist, with a drift test (every dist pin present, same suites and source). No setup feature (section 8, Open 1) | `laravel-pitfalls/references/environments.md` (R47, AC83) | 0 |
| 400 | Pack change: a testing note, verified (below) | `testing.md`, Scripts and runner output (R48, AC85) | 0 |
| 401 | Pack change: a testing note beside the racer recipe (the recipe already passes the parent's config; the note says why a `<server>` pin never reaches a racer) | `testing.md`, Concurrency gates (R47, AC84; any pitfall reference passes) | 0 |
| 402 | Pack change: a gate writer line beside the worktree lines. The builder makes no worktrees (no `worktree` in agents/laravel-builder.md) | `agents/laravel-gate-writer.md` step 6 (R50, AC92) | 0 |
| 403 | Pack change: a testing note, the "locale before translations" recipe | `testing.md` (R48, AC86) | 0 |
| 404, 406 | Pack change: a gate writer Test design line and a testing note (the builder reads the note for its own tests) | gate writer (R50, AC93); `testing.md` (R48, AC87) | 0 |
| 405 | Pack change: a testing note and a planner line (the planner writes plan gates) | `testing.md` (R48, AC89); `agents/laravel-planner.md` (R51, AC96) | 0 |
| 407 | Pack change: a pitfall item plus a testing note on TrustHosts in unit tests | a laravel-pitfalls reference, suggested `single-use-and-counters.md` (R49, AC90); `testing.md` (R49, AC91) | 0, unless the builder adds an Index trigger to SKILL.md (counted, section 7) |
| 408, 411 | Pack change: the builder's mutation-script bullet rewritten in place (count the pattern's matches first, exactly one; test files in an array; no `Tests:` line exits 1), offset by merging the `Tests: N failed` line into it | `agents/laravel-builder.md` Revert-to-prove (R52, AC98, AC99) | the probe nets -0 (46051 to 46060 of 46080, section 7) |
| 409 | Pack change: a testing note, verified against Livewire's source | `testing.md`, HTTP tests (R48, AC88) | 0 |
| 410 | Pack change: a gate writer Test design line (the response's own `assertStatus()`, or the exception message as the failure message) | gate writer (R50, AC94) | 0 |
| 412 | Pack change: a planner line (the API sketch states what the endpoint does with a wrong-type field) and a gate writer line (one wrong-type case per field, ask when the criteria are silent) | planner (R51, AC97); gate writer (R50, AC95) | 0 |

No row is closed as a learning only: each found a reader that missed it (an agent or a reference it loads). Every new builder-facing rule lives in a reference the builder loads on demand (`testing.md`, which the builder reads before writing or running tests, line 14; the pitfall references by their Index triggers), except rows 408 and 411, which sit in the bullet they correct.

### Stack evidence

Pinned versions (composer.lock): laravel/framework v13.44.1, orchestra/testbench-core v11.6.1. Livewire and Pint are not in this repo's vendor; their source was read on GitHub at the tags named.

- Row 400: DDEV v1.25.6. A scratch composer.json (git-ignored path, removed after) with a script `f` = `echo visible-line && exit 1`: `ddev composer -d <dir> f > log` printed only `Composer [-d <dir> f] failed, composer command failed: exit status 1. stderr=Script ... returned with error code 1`, without `visible-line`; `ddev exec composer -d <dir> f` printed `visible-line` and the same failure; both exit 1. A passing script printed its full Pest output under both forms (34 lines, `Tests: 28 passed`). So the loss is on failure, which is when the red reason matters.
- Row 401: PHPUnit writes `<server>` pins only into `$_SERVER` of its own process (tests/S12j/CONTRACT.md section 1, PhpHandler lines 132 to 137); a forced `<env>` pin calls `putenv()` (lines 166 to 168), which a child process inherits. testing.md's racer bullet already takes the parent's database connection from a JSON file.
- Row 402: Pint v1.32.3 `app/Factories/ConfigurationFactory.php` lines 35 to 40 (exclude `bootstrap/cache`, `build`, `node_modules`, `storage`) and 89 to 94 (`PhpCsFixer\Finder`, `ignoreDotFiles(true)`, `ignoreVCS(true)`); PHP-CS-Fixer's `Finder` adds `exclude('vendor')`. `ignoreVCS` skips VCS directories, not git-ignored paths (that is Symfony's `ignoreVCSIgnored()`, which Pint does not call), so a worktree under `internal-docs/` is scanned. PHPStan scans only its configured `paths`; the rule covers both by removing the worktree.
- Row 403: `Translator::addLines(array $lines, $locale, $namespace = '*')`, keys `group.item` (Translation/Translator.php lines 350 to 357); a loaded group is not reloaded from files. `ArrayTransport::messages()` (Mail/Transport/ArrayTransport.php line 42). `NotificationSender` sends under the preferred locale (Notifications/NotificationSender.php lines 116 and 137).
- Rows 404, 406: `RouteCollection::addLookups()` (Routing/RouteCollection.php lines 100 to 107) and `refreshNameLookups()` (lines 160 to 168) both skip a name already in the lookup, so the first route of a name wins; `Route::name()` only sets the action's `as` (Routing/Route.php lines 903 to 911), so a name set after `add()` reaches the lookup on refresh (RouteServiceProvider line 62).
- Row 405: `Application::getNamespace()` throws `Unable to detect application namespace.` (Foundation/Application.php lines 1726 and 1742); `RouteListCommand::formatActionForCli()` calls it (Foundation/Console/RouteListCommand.php lines 493 and 494) only on the text path (line 216 picks `asJson()` for `--json`).
- Row 407: `UrlGenerator::formatRoot()` uses the forced root or `$this->request->root()` (Routing/UrlGenerator.php line 660); `forceRootUrl()` is deprecated for `useOrigin()` (lines 776 to 792; the URL facade documents only `useOrigin`, and `sh scripts/check.sh`'s symbol check refuses `URL::forceRootUrl()`). TrustProxies' default headers include `HEADER_X_FORWARDED_HOST` (Http/Middleware/TrustProxies.php lines 23 and 145). TrustHosts is opt-in: `Middleware::$trustHosts = false` (Foundation/Configuration/Middleware.php line 105), added only when `trustHosts()` is called (lines 518 and 740 to 745); `handle()` calls `Request::setTrustedHosts()` only when `shouldSpecifyTrustedHosts()` (Http/Middleware/TrustHosts.php lines 72 to 75), which is false in `local` and under `runningUnitTests()` (lines 99 to 103). After each test Laravel calls `TrustHosts::flushState()` and `TrustProxies::flushState()` (Foundation/Testing/Concerns/InteractsWithTestCaseLifecycle.php lines 224 and 225), which reset the middleware's own statics (TrustHosts.php lines 122 to 126), not Symfony's `Request::$trustedHostPatterns` (symfony/http-foundation Request.php lines 247 and 698).
- Row 409: livewire/livewire v4.4.10 `src/Features/SupportTesting/RequestBroker.php`: `temporarilyDisableExceptionHandlingAndMiddleware()` (lines 24 to 43) calls `withoutExceptionHandling([...])->withoutMiddleware()` (line 30); `InitialRender.php` and `SubsequentRender.php` both go through it, so mount and `call()` run without the web group.
- Row 410: `TestResponse::assertStatus()` (Testing/TestResponse.php line 179) asserts through `TestResponseAssert::withResponse()`, whose `injectResponseContext()` appends the last exception the request logged (Testing/TestResponseAssert.php lines 44 to 50 and 70 to 73), recorded by `createTestResponse()` (Foundation/Testing/Concerns/MakesHttpRequests.php lines 787 to 795). `expect($response->status())->toBe(200)` loses it. `$response->exception` is `ResponseTrait::$exception` (Http/ResponseTrait.php line 23), read through `TestResponse::__get()` (line 2009).

## 2. Engine matrix (`tests/gate/test_pitfalls_engine_config_drift_and_racer_env.py`, R47)

1. AC83 (row 399): the first pitfall line with `drift`, an engine word (`per-engine`, `each engine`, `engine`) and `-c` or `phpunit.<name>.xml`, which also says `.dist`, `setup`, `test`, `pin` and `suite`/`source`.
2. AC84 (row 401): the first pitfall line with `racer`/`child process`/`children`, `<server` and `inherit...`, which also says `putenv` or forced `<env`, `connection` (or `database config`), and a `pass`/`hand`/`give`/`write` within 80 characters before `child`, `racer` or `JSON`.

Red on the gate tip: `no laravel-pitfalls reference has a paragraph or bullet that states: ...` for both.

## 3. Testing notes (`tests/gate/test_testing_notes_runner_output_locale_livewire_and_routes.py`, R48)

Each is the first line of `testing.md` with the leading patterns:

1. AC85 (row 400): `ddev composer`, `ddev exec composer`, `tty`/`terminal`; also `fail...`, `output` or `Tests:`, and `exit code`/`exit status`.
2. AC86 (row 403): `addLines(`, `locale`, `` `array` mail``; also `mark...`, `subject`, `job`/`queue...`, and `never` within 40 characters before `Notification::fake()` (or `never`/`not` within 60 after it).
3. AC87 (rows 404, 406): `name`/`names`, `refreshNameLookups` or `first route`, `after`; also `route:list --json` or `count`, and `getByName(`.
4. AC88 (row 409): `Livewire::test(`, `withoutMiddleware`, `session`; also `hasSession()`.
5. AC89 (row 405): `route:list`, `--json`, `namespace`; also `Testbench`.

Red: `laravel-pitfalls/references/testing.md has no paragraph or bullet that states: ...` for all five.

## 4. Host header (`tests/gate/test_pitfalls_host_header_links.py`, R49)

1. AC90 (row 407): the first pitfall line with `Host`, `route()` and `APP_URL` (or `app.url`, `forceRootUrl`), which also says `X-Forwarded-Host`, `trustProxies`, a magic link, reset or verification link, `mail...`, and `getTrustedHosts()` or `trusted host`. Write the fix with `URL::useOrigin()`, never `URL::forceRootUrl()` (deprecated; the symbol check refuses it).
2. AC91 (row 407): the first `testing.md` line with `TrustHosts`, `runningUnitTests()` and `setTrustedHosts`, which also says `trustHosts()` (the opt-in), `subclass`/`override`/`shouldSpecifyTrustedHosts`, `reset`/`afterEach`/`after each`/`finally`, and `proxy`/`proxies` as a word (`setTrustedProxies` alone does not count).

Red: `no laravel-pitfalls reference has a paragraph or bullet that states: ...` (AC90) and `laravel-pitfalls/references/testing.md has no paragraph or bullet that states: ...` (AC91).

## 5. Gate writer (`tests/gate/test_gate_writer_worktree_runs_name_claims_status_and_wrong_types.py`, R50)

Each is the first line of agents/laravel-gate-writer.md with the leading patterns:

1. AC92 (row 402): `worktree`, `remov...`, `project-wide`; also `Pint`, `PHPStan`, `before`, `link`/`sibling`.
2. AC93 (rows 404, 406): `name`, `getByName(`, `claim`/`claims`/`take`/`takes`; also `after`, `count` or `route:list`, `null`.
3. AC94 (row 410): `500`, `exception...`, `status`; also `assertStatus(` or `assertOk(`, `message`, `missing class`.
4. AC95 (row 412): `wrong type`/`wrong-type`, `field`/`fields`, `typed`; also `array`, `string`, `ask`/`question`/`stop`.

Red: `no single paragraph or bullet states: ...` for all four.

## 6. Planner (`tests/gate/test_planner_route_list_and_wrong_type_fields.py`, R51)

1. AC96 (row 405): the first planner line with `route:list` and `--json`; also `package`/`Testbench` and `namespace`.
2. AC97 (row 412): the first planner line with `API sketch`, `typed` and `wrong type`/`wrong-type`; also `field`, `endpoint`/`route`, and `refus...`, `422`, `drop...` or `missing`. The planner has no `API sketch` wording today (its names line is `Public names`); the line names both.

Red: `no single paragraph or bullet states: ...` for both.

## 7. Builder (`tests/gate/test_builder_mutation_script_matches_and_test_lists.py`, R52; AC68 of R43)

1. AC98 (row 411): the first line of the Revert-to-prove section with `mutat...`, `count...` and `exactly once`/`exactly one`/`one match`; also `before` or `first`, and `exit`/`stop`/`fail`.
2. AC99 (row 408): the first line of that section with `mutat...`, `array` and `Tests:`; also `test file(s)`, `no` or `without` within 40 characters before `Tests:`, and `exit`/`fail`.
3. AC68 (R43, locked since S12j, `test_builder_startup_headroom.py`) stays green: the builder's startup is at most 46080 bytes. On the gate tip it is 46051 (29 free).

Red: `no single paragraph or bullet states: ...` for AC98 and AC99; AC68 green.

### Budget

`python3 scripts/agent_budget.py` on the gate tip: builder 46051 (39639 + 6412 SKILL.md), checker 13.7 KB of 16 KB, gate writer 30.0 KB, planner 14.6 KB, reviewer 31.3 KB, debugger 18.9 KB. The gate writer, planner, reviewers and debugger have room. Any byte added to `laravel-pitfalls/SKILL.md` (an Index trigger for row 407, say) counts for the builder and the checker.

The probe's builder change: the `- The red run must show `Tests: N failed`...` line deleted and the mutation bullet rewritten as "- A mutation is a bash script, test files in an array: copy the file to the temp folder, count the pattern's matches first (exactly one, else exit 1), substitute (`perl -pi`), check it applied (`! cmp -s`), run the tests, restore and `cmp` it; the red run must show `Tests: N failed`; no `Tests:` line (no output) is a broken run: exit 1." Startup 46060 (20 free). Locked pins it keeps: tests/gate/test_s9c_builder.py row 68 (`Tests: .{0,6}failed`, `no output`, `broken` in the Revert-to-prove section) and tests/gate/test_agent_field_learnings.py row 173 (`mutat`, `copy`, `appl`, `restore`, `cmp` on one line of that section). An unpinned shorter rewrite is the builder's; unpinned candidates for more room, from the S12j probe and still present (recheck each with the full gate suite before cutting): "Versions first" (Environment), "Output density", "Shared state" (the database caution is also in the Spec and Git lines), and the opening sentence.

## 8. Constraints

- Every existing locked pin stays green with no amendment. First-match pins near the new lines:
  - `testing.md`: row 235 takes the first line with `locale`, `render` and `differ` (the two-locale bullet in PHP facts): the AC86 line must not carry all three, or it must come after that bullet. Row 130 takes the first line with `racer` and `Application::create`, and the first with `barrier`/`start time` and `racer`/`process`; row 290 `racer`, `late`, `RESULT:`: the AC84 line carries none of those pairs (the probe line has no `Application::create`, `barrier`, `start time`, `late`).
  - Pitfall references in file order: row 398's AC79 (`<server`, `$_SERVER`, `<env`) and AC80 (`DB_HOST`, `DDEV`, `sidecar`/`service`, `engine...`) take the first match over every reference, testing.md included: the AC83 and AC84 lines carry neither set. Row 134 (`NotificationFake` or `the fake`, `locale`, `record`/`read`) is first-match in queued-payloads.md, before testing.md: keep `the fake` out of the AC86 line. single-use-and-counters.md's row 300 gate (`test_pitfalls_counter_windows_and_custom_guards.py`) is first-match within that file on window-step patterns the AC90 line does not use.
  - Builder: row 94 (`bash`, `array`, `! cmp -s`, `saved copy`) is the copy-revert-restore line; the rewritten mutation line holds no `saved copy`, so that pin still reads its own line.
- Sources: each new item's reference section in the git-ignored `internal-docs/pitfall-sources.md` cites its row (`## environments` row 399; `## testing` rows 400, 401, 403, 405, 406, 407 and 409; the reference holding AC90, row 407). The source cells may name the field project; the shipped lines may not.
- Shipped text: no private project or package name, generic examples only (`phpunit.pgsql.xml`, `mail.subject`, `login`), no em dashes, no Index change to SKILL.md unless the builder trims SKILL.md or the builder by at least as much (AC68).
- R1: every reference touched keeps its `Gap:` line.
- US spelling: `tests/gate/test_s9b_project_files.py` (`test_us_spelling`) refuses `analyse` in the agent files: write `phpstan analyze` (PHPStan takes both), as the probe had to.

## 9. Open (orchestrator defaults, pending Michael)

1. Row 399, a setup feature: let `laravel.test_pins` relax `DB_CONNECTION` (env mode, no `<server>` twin), or have the setup write per-engine configurations from a profile list of engines. Cost: profile schema and validator, `PhpunitPlanner`, docs/profile.md and tests; the setup would also need each engine's `DB_HOST` (the sidecar's service name, which it does not know), and dropping the `DB_CONNECTION` twin lets a process-env `DB_CONNECTION` choose the engine for every run. Default in this slice: the documented `-c` recipe plus a drift test (the smallest change; S12j decision 7 already names `-c` as the fix on a setup-owned file). Whether a setup feature follows is Michael's call.
2. Row 407, placement: suggested `single-use-and-counters.md` (its Index trigger names tokens, so magic and reset links reach it with no SKILL.md bytes); edge-validation.md fits the class better ("input the framework accepts") but its trigger does not name links. Default: the builder's choice within AC68.
3. Row 412: the gate writer adds a wrong-type case only when the criteria say what happens; when they are silent it asks (it never chooses a behavior). Default as written.

## 10. Proofs

- Red on the gate tip (2e72bae), every case on its own leading assertion, never an import or a missing file: 17 cases (AC83 to AC99), messages as in sections 2 to 7. AC68 green (46051 of 46080).
- Passable, proven in a scratch worktree of 2e72bae inside the project mount (`git worktree add --detach internal-docs/s12k-wt`, git-ignored; the checkout untouched) with the git-ignored `pitfall-sources.md`, `deny-list.txt` and `spikes/` copied in, and the probe lines: environments.md Pitfall 8 bullet (AC83); testing.md bullets after the racer bullet (AC84), the runner-output bullet (AC85), the locale bullet (AC86), two Package suites bullets (AC87, AC89), two HTTP tests bullets (AC88, AC91); single-use-and-counters.md `## Pitfall 11: a mailed link built on the request's host` (AC90); gate writer lines after the shared-database worktree line (AC92) and after "Assert ids on events" (AC93 to AC95); planner lines after the public-names line (AC97) and the `ddev exec` metacharacter line (AC96); the builder rewrite of section 7; a source row per section. Results: all 17 new cases and AC68 green; `sh scripts/check.sh` all gates passed (after replacing a first `URL::forceRootUrl()` with `URL::useOrigin()`, which the symbol check refused); the full gate suite in the worktree (`env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate`, no edit during the run) 1155 run, 5 failures, 3 skipped: four from the worktree itself, as in S12j (test_runnable_install_blocks, test_s6b, test_s7_round2, test_s9b_ddev: a worktree path DDEV does not map as the project root), and test_us_spelling on the probe's `phpstan analyse`, green after the probe wrote `analyze`. No other agent, skill or docs pin red. The worktree was removed before the checkout's project-wide runs (`git worktree list` shows the checkout only).
- Format: none (no formatter in this repo: no Pint in vendor/bin, no composer scripts, no Python formatter).
- Secret scan, one path per call: `ddev exec gitleaks dir --no-banner <file>` on each gate file and this contract: no leaks found.

## 11. Gate commits

One commit per file, subjects `test(gate): S12k <path>`: 9c95b86 (tests/gate/test_pitfalls_engine_config_drift_and_racer_env.py), e704e40 (tests/gate/test_testing_notes_runner_output_locale_livewire_and_routes.py), 5e9f6a1 (tests/gate/test_pitfalls_host_header_links.py), fc02e46 (tests/gate/test_gate_writer_worktree_runs_name_claims_status_and_wrong_types.py), a068485 (tests/gate/test_planner_route_list_and_wrong_type_fields.py), 2e72bae (tests/gate/test_builder_mutation_script_matches_and_test_lists.py), then this contract. The lock check may run as one loop over these commits and paths (tests/S12c/CONTRACT.md section 3.1).
