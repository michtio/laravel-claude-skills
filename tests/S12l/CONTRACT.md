# Gate contract: field learnings from a package's S3 and S11 rounds and the S12k review

Slice S12l of the laravel-layer spec. Gaps rows 413 to 419 (Livewire sessions in tests, zsh colon modifiers, flashed session keys in form-post enumeration gates, path lists through `ddev exec`, decision phrases in gates on security rules, the gated-build skill read by a builder, decoy branches behind a throttle). New requirements R53 to R58 with AC100 to AC108 (PRD, decisions log 2026-11-29). Every choice below is the orchestrator's, pending Michael; where the gate writer chose, the contract says so.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes rows 413 to 419 in `skills-gaps.md` with the commit that fixed them (status cell edited in place, the file never rewritten).

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_livewire_sessions_and_decoy_throttles.py'
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_livewire_sessions_flashed_keys_and_security_phrases.py'
python3 -m unittest discover -s tests/gate -p 'test_zsh_colon_modifiers_in_builder_and_reviewers.py'
python3 -m unittest discover -s tests/gate -p 'test_gated_build_running_as_the_builder.py'
python3 -m unittest discover -s tests/gate -p 'test_builder_startup_headroom.py'
python3 -m unittest discover -s tests/gate -p 'test_testing_notes_runner_output_locale_livewire_and_routes.py'
ddev exec vendor/bin/pest tests/Profile/RunnerPathListTest.php tests/Profile/RunnerQuotingTest.php
sh scripts/check.sh
ddev exec vendor/bin/pest
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run (`test_benchmark` compares the checkout before and after), and with no scratch worktree inside the checkout. The Python files carry their R and AC ids in their class docstrings; the Pest file in its docblock and `->group('R57')`.

## 1. Triage: one decision per row

| Row | Decision | Where the rule lives | Builder bytes |
|---|---|---|---|
| 413 | Pack change, a correction: the S12k Livewire note (AC88) told component code to check `hasSession()` and fall back to the `session()` store, which works around a test artefact. The note now says the real update route runs the `web` group, never to add a production fallback, and to start the session in the test or use the real update route. Plus a gate writer line: a Livewire fixture that touches the session starts it | `testing.md`, the line AC88 reads (R53, AC100); `agents/laravel-gate-writer.md` (R55, AC102) | 0 |
| 414 | Pack change: brace a zsh variable before a colon, in the builder's Shell rule and in both reviewers' zsh notes (the row names the deep reviewer; the plain reviewer has the same lock-check note) | `agents/laravel-builder.md` Shell (R56, AC105); `laravel-reviewer.md`, `laravel-reviewer-deep.md` (R56, AC106) | paid for by a cut, section 7 |
| 415 | Pack change: a gate writer Test design line | gate writer (R55, AC103) | 0 |
| 416 | Pack change in the setup: one runner guideline line from `RunnerGuidelinePlanner` (DDEV only, beside the metacharacter line), so a Pest gate. The builder's own Shell rule already says never to put a path list in a variable | `src/Setup/Planners/RunnerGuidelinePlanner.php` (R57, AC107) | 0 |
| 417 | Pack change: a gate writer Test design line. The S12k AC90 gate is not amended: its rule text was fixed in review (a8c8c7e: the request host only when trusted, else `APP_URL`, refused with no `APP_URL`), so a stricter pin would be green on develop | gate writer (R55, AC104) | 0 |
| 418 | Pack change: a "running as the builder" section in the gated-build skill. SKILL.md's body is at 12266 of 12288 bytes (section 8 below), so the section may live in a reference that SKILL.md names | `laravel-gated-build/SKILL.md` or a reference it names (R58, AC108) | 0 (no agent preloads the skill) |
| 419 | Pack change: a pitfall item, pinned by its decision phrases (row 417's lesson): the default answer (200 under the limit), the refusal (429 with the same Retry-After), and "never 200 where the issuing branch answers 429" | a laravel-pitfalls reference, suggested `single-use-and-counters.md` Pitfall 5 beside the database-store enumeration bullet (R54, AC101) | 0 |

No row is closed as a learning only. Every new builder-facing rule lives outside the builder file (testing.md, the pitfall references, the gated-build skill), except row 414, which corrects the Shell bullet it extends.

### Stack evidence

- Row 413: livewire/livewire v4.4.10 (read on GitHub at the tag; Livewire is not in this repo's vendor): `src/Features/SupportTesting/RequestBroker.php` line 30, `withoutExceptionHandling([...])->withoutMiddleware()`; `src/Mechanisms/HandleRequests/HandleRequests.php` line 30 registers the update route with `->middleware(['web', RequireLivewireHeaders::class])`, and lines 97 to 103 add `web` to a custom update route. laravel/framework v13.44.1: `session.store` is a singleton (Session/SessionServiceProvider.php line 48); `Store::start()` (Session/Store.php line 98); `Store::save()` sets `started = false` (lines 181 and 191), so a store an earlier request saved is not started when a `Livewire::test()` call reaches it.
- Row 414: zsh 5.9, `H=abc123; echo "[$H:src/Foo.php]"` fails with `bad substitution` (exit 1); `echo "[${H}:src/Foo.php]"` prints `[abc123:src/Foo.php]`; `echo $H:h` prints `.` (the head modifier applied, a silent wrong value).
- Row 416: zsh 5.9 with DDEV v1.25.6, `F="src/A.php src/B.php"`: `printf "[%s]\n" $F` and `ddev exec printf "[%s]\\n" $F` print one argument, `[src/A.php src/B.php]`; `ddev exec "printf \"[%s]\\n\" $F"` prints `[src/A.php]` and `[src/B.php]`.
- Row 419: `RateLimiter::availableIn()` and `attempts()` only read the cache (Cache/RateLimiter.php lines 203 to 208 and 272 to 277); `tooManyAttempts()` reads, but calls `resetAttempts()` (a delete) when the count is at the limit and the timer is gone (lines 128 to 139).

## 2. Testing note and pitfall (`tests/gate/test_pitfalls_livewire_sessions_and_decoy_throttles.py`, R53, R54)

1. AC100 (row 413): the first `testing.md` line with `Livewire::test(`, `withoutMiddleware` and `session` (the line S12k's AC88 reads, which must keep `hasSession()`), which also says `web` within 20 characters before `group`/`middleware`; `never` within 80 characters before `fallback` (or `no` within 30); `production`; `->start()`; `real`/`actual` `update route` or `/livewire/update`; and no longer says `checks $request->hasSession() and falls back`. Then the Gap line and a `## testing` source line citing row 413.
2. AC101 (row 419): the first pitfall line, over the references in file order, with `decoy` and `429`, which also says `issu...`; `per-address` or `per-subject`; a read with no hit (`read-only`, `no hit`, `no second hit`, `without another hit`, `never hits`, `no hit()`); `after`; `availableIn(` or `Retry-After`; `200`; `same`, `as the issuing` or `mirror`; and `never` within 80 characters before `200`. Then the reference's Gap line and a source line citing row 419.

Red on the gate tip: AC100 `Regex didn't match: '(?i)\bnever\b.{0,80}\bfallback\b|...'` (the line exists, says "falls back to the `session()` store"; its `web group` assertion already passes); AC101 `no laravel-pitfalls reference has a paragraph or bullet that states: ...`.

## 3. Gate writer (`tests/gate/test_gate_writer_livewire_sessions_flashed_keys_and_security_phrases.py`, R55)

Each is the first line of agents/laravel-gate-writer.md with the leading patterns:

1. AC102 (row 413): `Livewire`, `session`, `->start()`; also `withoutMiddleware` or `without (the) middleware`/`without the web group`, and `fixture`/`test`.
2. AC103 (row 415): `form`, `enumerat...`, `flash...`; also `session`, `errors`, `status`, and `302` or `redirect`.
3. AC104 (row 417): `security`, `phrase(s)`, `default`; also `refus...`, `condition`, `symbol(s)`, and `never only`/`not only`.

Red: `no single paragraph or bullet states: ...` for all three.

## 4. zsh colon modifiers (`tests/gate/test_zsh_colon_modifiers_in_builder_and_reviewers.py`, R56)

The first line of each agent file with `zsh`, a braced variable followed by a colon written out (`${H}:`, any name) and `colon`, which also says `modifier`:

1. AC105 (row 414): agents/laravel-builder.md.
2. AC106 (row 414): agents/laravel-reviewer.md and agents/laravel-reviewer-deep.md (two cases).

Red: `no single paragraph or bullet states: <agent>: under zsh a variable followed by a colon is braced ...` for all three.

## 5. Runner guideline (`tests/Profile/RunnerPathListTest.php`, R57)

1. AC107 (row 416): for the `app` and `package` fixtures on DDEV, after `claude-skills:setup --yes`, exactly one line of `.ai/guidelines/claude-skills-runner.md` matches `several paths`/`multiple paths`/`path list`/`list of paths` and `variable`; it contains `zsh`, `one argument`, `ddev exec "vendor/bin/pint $F"`, and `does not`/`never`/`not` before `split`/`word-split`.

Red on the gate tip: `Failed asserting that actual size 0 matches expected size 1.` for both fixtures.

## 6. Gated-build skill (`tests/gate/test_gated_build_running_as_the_builder.py`, R58)

1. AC108 (row 418): the first level-2 heading naming `running as`/`run as`/`read by`/`inside` (`the`/`a`) `builder`, in SKILL.md, else in the skill's `references/*.md` in name order. When it is in a reference, a SKILL.md line names `references/<file>.md` and `running as the builder` (or `run as a builder`). The section's body says `skip` (or `does not apply`, `start no`, `never start`); names builder selection (`builder selection`, `builders_check`, `outside builder(s)`, `section 4` or `step 1.2`), the `gate writer` and the `checker`; and says `lock check(s)`, `every gate commit`/`each gate commit`, a rerun (`rerun`, `run the gate`, `own gate`) and `report`/`hand-back`.

Red: `laravel-gated-build has no level-2 section about running as the builder ...`.

## 7. Builder budget (AC68 of R43, `test_builder_startup_headroom.py`, locked since S12j)

The builder's startup on the gate tip is 46076 of 46080 (39664 + 6412 SKILL.md, 4 bytes free), so AC105's line is paid for by a cut. Suggested (the probe's): delete the unpinned `- **Output density.** Gate results one line each: ...` bullet (no gate, Pest test or eval reads it; `grep -rn 'Output density\|PASS\] migration' tests evals` finds only contracts and a docstring) and extend the Shell bullet in place with "brace one before a colon (`${H}:path`; `$H:s` is a modifier)". Probe startup: 46046 (34 free). The Shell bullet's locked pin (tests/gate/test_s9c_builder.py rows 66, 94 and 117: `zsh`, `variable`, `function`/`bash script`/`array`, `command` on one line) keeps reading the same line. Another unpinned cut is the builder's choice; recheck it with the full gate suite.

Other agents: `python3 scripts/agent_budget.py` on the gate tip: gate writer 31.2 KB, reviewer 31.3 KB, deep reviewer 31.3 KB of 48 KB; AC69 (1 KB free) holds with room.

## 8. Constraints

- Every existing locked pin stays green with no amendment. First-match pins near the new lines:
  - `testing.md`: AC88 (S12k) reads the same first line as AC100 and requires `hasSession()` on it: the corrected line keeps `hasSession()` (the probe names it inside the "never add a production fallback" clause). R48's clause "component code checks `hasSession()`" is replaced by R53 (decisions log).
  - `tests/Profile/RunnerQuotingTest.php` (S11d) expects exactly one guideline line matching `metacharacter|pipe` and `double[- ]quoted|one quoted string`: the AC107 line must not carry both (the probe says "in one string in double quotes" and names no pipe).
  - single-use-and-counters.md: row 300's gate (`test_pitfalls_counter_windows_and_custom_guards.py`) and row 392's (`test_pitfalls_database_store_statements.py`) are first-match within that file on patterns the AC101 line does not use (the probe line has no `window`, `INSERT` or `DatabaseStore`).
  - Gate writer: AC93 to AC95 (S12k) are first-match on `name`/`getByName(`, `500`, `wrong type`; the AC102 to AC104 lines carry none of those sets.
- The gated-build SKILL.md body is capped at 12 KB by `scripts/validate-skills.sh` (`sh scripts/check.sh`, frontmatter gate): 12266 of 12288 bytes on the gate tip. The probe moved the section into `references/as-builder.md`, pointed at it from section 8 ("Running as the builder yourself: [references/as-builder.md](references/as-builder.md).") and cut section 9's sentence "Builder-written flow: `Gate flow: builder-written (<reason>)`, no lock lines.", which references/report.md line 25 already carries: body 12275. A first probe with the section in SKILL.md failed the cap (12723). The skill's frontmatter keeps "Main session only (laravel-builder never runs it)"; the section covers an agent that reads it anyway.
- Sources: each new item's reference section in the git-ignored `internal-docs/pitfall-sources.md` cites its row (`## testing` row 413; the reference holding AC101, row 419). The source cells may name the field project; the shipped lines may not.
- Shipped text: no private project or package name, generic examples only (`$H`, `$F`, `RateLimiter::availableIn()`; never a package's own token or decoy class), no em dashes; the symbol check (`sh scripts/check.sh`) must resolve every Illuminate symbol named.
- R1: every reference touched keeps its `Gap:` line.
- US spelling: `tests/gate/test_s9b_project_files.py` (`test_us_spelling`) refuses British spellings in the agent files.

## 9. Open (orchestrator defaults, pending Michael)

1. Row 414: the plain reviewer gets the line too (the row names the deep reviewer; both carry the same lock-check zsh note). Default: both.
2. Row 416: the guideline line pins the example `ddev exec "vendor/bin/pint $F"` (the row's own form), as RunnerQuotingTest pins its example; DDEV runner only, no host-runner line.
3. Row 417: the S12k AC90 pin is not tightened (green on develop since a8c8c7e; an amendment would need Amendment mode and gains no red).
4. Row 418: the section may live in a reference; the gated-build frontmatter is not changed.
5. Row 419: suggested placement Pitfall 5 of single-use-and-counters.md (its Index trigger names throttles); the shipped example uses `RateLimiter::availableIn()` rather than `tooManyAttempts()`, which can delete an expired counter.

## 10. Proofs

- Red on the gate tip (6eeece6), every case on its own leading assertion, never an import or a missing file: 9 Python cases and 2 Pest cases (AC100 to AC108), messages as in sections 2 to 6. AC68 green (46076 of 46080); AC88 green.
- Passable, proven in a scratch worktree of the gate tip inside the project mount (`git worktree add --detach internal-docs/s12l-wt`, git-ignored; the checkout untouched) with the git-ignored `pitfall-sources.md`, `deny-list.txt` and `spikes/` copied in, `vendor/` cloned (`cp -Rc`, so Composer's autoload maps the worktree's `src/`), and the probe lines: testing.md line rewritten in place (AC100); single-use-and-counters.md Pitfall 5 bullet after the database-store bullet (AC101); three gate writer lines after the wrong-type line (AC102 to AC104); the builder change of section 7 (AC105); a sentence appended to each reviewer's bash 3.2 lock-loop line (AC106); one `RunnerGuidelinePlanner` line after the metacharacter line (AC107); `references/as-builder.md` plus the SKILL.md change of section 8 (AC108); a source row per section. Results: the four Python gate files, AC68 and the S12k testing-notes file green; `ddev exec --dir /var/www/html/internal-docs/s12l-wt vendor/bin/pest tests/Profile/RunnerPathListTest.php tests/Profile/RunnerQuotingTest.php` 4 passed; `sh scripts/check.sh` all gates passed (after the first probe, with the section in SKILL.md, failed the 12 KB body cap); the full gate suite in the worktree (`env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate`, no edit during the run) 1164 run, 4 failures, 3 skipped, all four from the worktree itself, as in S12j and S12k (test_runnable_install_blocks, test_s6b, test_s7_round2, test_s9b_ddev: a worktree path DDEV does not map as the project root); the full Pest suite in the worktree 867 passed. The worktree was removed before the checkout's project-wide runs.
- Format: none for Python (no Python formatter in this repo); no Pint in vendor/bin, and PHPStan's `paths` cover `src` only.
- Secret scan: none of the gate files holds a key, token or credential (plain regex patterns and fixture names).

## 11. Gate commits

One commit per file, subjects `test(gate): S12l <path>`: 42cc1f1 (tests/gate/test_pitfalls_livewire_sessions_and_decoy_throttles.py), 2ae3bf8 (tests/gate/test_gate_writer_livewire_sessions_flashed_keys_and_security_phrases.py), aff6469 (tests/gate/test_zsh_colon_modifiers_in_builder_and_reviewers.py), abb4215 (tests/Profile/RunnerPathListTest.php), 6eeece6 (tests/gate/test_gated_build_running_as_the_builder.py), then this contract. The lock check may run as one loop over these commits and paths (tests/S12c/CONTRACT.md section 3.1).
