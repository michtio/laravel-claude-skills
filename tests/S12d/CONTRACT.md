# Gate contract: a package's second gate, build and review (pack side)

Slice S12d of the laravel-layer spec, pack side: the findings a package's S2 gate, build and review logged as rows 332 to 348 of the git-ignored `internal-docs/skills-gaps.md`. No new requirement: the rows are field findings against R1 and R2 (the pitfall references and testing notes) and R15 and R16 (agent rules). The rulings below are the orchestrator's, pending the owner; where the gate writer had to choose, the contract says so.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes each row in `skills-gaps.md` with the commit that fixed it, or with this contract's section for a row that needs no pack change.

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_dependency_gaps_and_filters.py'
python3 -m unittest discover -s tests/gate -p 'test_builder_reviewer_middleware_and_ac_coverage.py'
python3 -m unittest discover -s tests/gate -p 'test_cache_windows_routes_and_hash_notes.py'
sh scripts/check.sh
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
ddev exec vendor/bin/pest
```

## 1. Triage

Seventeen rows: 14 need a pack change (b), 2 are already fixed (a), 1 is not a pack issue (c), none is Craft pack only (d).

| Row | Class | Where it is gated, or why not |
|---|---|---|
| 332 | a | Fixed in b090749 (S12c, row 314): the gate writer's Test design has "Run PHPStan on your test files (`ddev exec vendor/bin/phpstan analyze <your test files>`) with the passability stub in place: only missing-symbol errors may remain" and "Write tests without `$this` (use `app()` and the `test()` helpers) unless the project requires `pestphp/pest-plugin-phpstan`", pinned by `test_gate_writer_env_traits_and_names.py` (`PhpstanOnOwnFiles`). The package's S2 gate ran on the pack before that commit. The row's extra wording (list the `class.notFound` names on `Constraints:`, a typed accessor) adds nothing the hand-back's `Names chosen:` line and the `test()` helper do not already carry |
| 333 | b | Section 2.1 (one ruling with 341) |
| 334 | b | Section 4.2 (one ruling with 348) |
| 335 | b | Section 2.2 (gate writer), section 3.1 (builder, one ruling with 346) |
| 336 | b | Section 2.3. The fa1e31c rule (gate writer step 5 and the planner: `--group=<id>` or the file path, "not a word filter"; testing.md: "a plain `--filter` is a case-insensitive match") covers the default; the ruling adds the exception, a word filter only when the plan's filter crosses files, which no line states |
| 337 | b | Section 2.4 |
| 338 | b | Section 2.5 |
| 339 | c | A learning: a support helper typed against `Illuminate\Foundation\Testing\TestCase` rejects Testbench's `TestCase`, which does not extend it. The first call fails with a `TypeError` naming both classes, so the fix costs a minute; a note would not save real time. Closed, no pack change |
| 340 | b | Section 2.6 (gate writer) and section 3.2 (builder), one note with 344. Row 327 was closed in S12c as a one-off with no reproduction; rows 340 and 344 reproduce it three times (twice with probe classes in `src/`, once after `ddev composer update`), each time cleared by one `phpstan analyze --debug` run. That workaround saves real time, so it gets one line where PHPStan is run |
| 341 | b | Section 4.1 (concurrency half), section 2.1 (gate writer half, ruled with 333) |
| 342 | a | Fixed in fa1e31c (row 144): testing.md has "Mark a helper `@phpstan-impure` when it wraps a repeated call whose result changes (a cache add, a lock, a clock) and PHPStan reports a later call \"always false\"; never suppress the report with an ignore or an assert", pinned by `test_testing_notes.py` (`test_repeated_impure_calls_are_marked_not_suppressed`) |
| 343 | b | Section 4.3 |
| 344 | b | Section 3.2 (ruled with 340) |
| 345 | b | Section 4.4 |
| 346 | b | Section 3.1 |
| 347 | b | Section 2.7 (gate writer), section 3.3 (reviewer) |
| 348 | b | Section 4.2 (ruled with 334) |

Counts: (b) 14 rows (333 to 338, 340, 341, 343 to 348), (a) 2 rows (332, 342), (c) 1 row (339, a learning), (d) 0.

## 2. Gate writer rules (`tests/gate/test_gate_writer_dependency_gaps_and_filters.py`)

A rule counts only when one line of `agents/laravel-gate-writer.md` carries all its operative words (tests/SkillContent/CONTRACT.md section 1).

1. Rows 333 and 341 (ruling): a line with `dependenc...`, `contract`, `stop` or `stops`, `work around` (or `workaround`), a negation (`never`, `not` or `no`) and `raise`, `report`, `Open` or `ask`: a criterion the dependency's public contract cannot deliver stops the gate writer, who raises it and never works around it in the tests. This replaces the row's own proposal (gate the behavior and raise it under Open).
2. Row 335 (ruling): a line with `trailing-newline` (any separator) and `TrimStrings`: the trailing-newline row breaks under the global `TrimStrings` middleware for a value that reaches the check through HTTP.
3. Row 336 (ruling): a line with `word filter`, `cross`, `crosses`, `across`, `span` or `spans`, `--list-tests --filter`, and `--group` or `file path`: a word filter only when the plan's filter crosses files, checked with `--list-tests --filter=<word>`; otherwise the gate runs by `--group` or the file path.
4. Row 337 (ruling): a line with `throwaway implementation`, `HTTP`, `passab...` and `expected`: for an HTTP slice a throwaway implementation (under a backup, restored and checked with `cmp`) is the allowed and expected passability probe, said plainly.
5. Row 338 (ruling): a line with `API sketch`, `status code(s)` and `response key(s)` or `JSON key(s)`.
6. Row 340: a line with `LARAVEL_VERSION` and `--debug` (the Larastan bootstrap error is rechecked with one single-process run).
7. Row 347 (ruling): a line with `gate line`, `AC` or `ACs`, `every` or `each`, and `tagged` or `group`: before the hand-back, every AC the plan's gate line claims has a test tagged with that AC.

## 3. Builder and reviewer rules (`tests/gate/test_builder_reviewer_middleware_and_ac_coverage.py`)

1. Rows 346 and 335 (ruling): the builder's `## Revert-to-prove` section has a line with `global middleware`, `TrimStrings`, `ConvertEmptyStringsToNull` and `mutation`: global middleware can mask a mutation (a guard it makes unreachable keeps a test that switches it off).
2. Rows 340 and 344: `agents/laravel-builder.md` has a line with `LARAVEL_VERSION` and `--debug`.
3. Row 347 (ruling): `agents/laravel-reviewer.md` has a line with `gate line`, `AC` or `ACs`, `every` or `each`, `tagged` or `group`, and `finding`: the reviewer checks that every AC the plan's gate line claims has a test tagged with that AC, and an AC with none is a finding.

## 4. Pitfalls and testing notes (`tests/gate/test_cache_windows_routes_and_hash_notes.py`)

A pitfall counts when one line of the named `laravel-pitfalls` reference carries it, the reference keeps its Gap line, and its `## <stem>` section of the git-ignored `internal-docs/pitfall-sources.md` cites the row (`skills-gaps row N`, or `skills-gaps rows ..., N`), checked where `internal-docs/` exists. A testing note goes in `references/testing.md` under the same rules (`## testing`).

1. Rows 341 and 333 (ruling), in `concurrency.md`: a line with `check-then-act` (any separator), `package` or `dependenc...`, `atomic`, `lock`, `prefer...`, `per subject` (or `each subject`, `one lock per`) and `both steps` (or `across both`, `the check and the act`): a check-then-act across a package boundary needs one atomic call from the dependency, which is preferred, or one lock per subject held across both steps. The `## concurrency` source section cites row 341.
2. Rows 334 and 348 (ruling), in `concurrency.md`: a heading (`##` to `####`) naming a `fixed window` (any separator), and inside its section, up to the next heading of its level or above: a line with `add` and `start` (the window start is written with `add`); a line with `increment`, `counter`, `key` or `keyed`, and `start` (the counter is added or incremented under a key that holds the start); a line with `touch` and `remaining` (the counter is touched with the remaining TTL); a line with `future` and `start` (a start in the future is guarded against). Anywhere in `concurrency.md`: a line with `RateLimiter::hit()`, `not atomic` and `process`. The `## concurrency` source section cites rows 334 and 348.
3. Row 343, in `package-authoring.md`: a line with `refreshNameLookups()`, `refreshActionLookups()` and `booted`: package routes loaded on an already-booted app need both refreshes after loading. The `## package-authoring` source section cites row 343.
4. Row 345, a testing note: a line with `HashManager`, `subclass`, `Hash::partialMock` and `hash.driver`: counting hash checks needs a counting `HashManager` subclass, because `Hash::partialMock()` breaks and the `Hasher` contract resolves `hash.driver`. The `## testing` source section cites row 345.

Not pinned: row 348's "a port must be diffed line by line against its source" (not in the ruling; see Open), row 343's `routesAreCached()` skip, row 345's exact binding call.

## 5. Constraints

- First-match pins on the same words (a pitfall pin takes the first matching line over the pitfall references in file order, and `concurrency.md` sorts before `single-use-and-counters.md`): `test_pitfalls_cache_and_concurrency.py` row 131 takes the first line with `RateLimiter`, `not an exact`, `not exact`, `loses a hit` or `lost`, and `concurren` or `parallel`; row 111 the first with `interleav`, `test double` or `double`, `add` and `atomic`. A new `concurrency.md` line that matches either moves that pin to `concurrency.md`, whose source section then has to cite row 131 or 111 too. Write the RateLimiter line and the check-then-act line so they match neither (the passability probe's lines did not).
- First-match pin in the gate writer, found by the passability probe: `test_s9c_gate_writer.py` (`test_an_uncommitted_passability_probe_is_allowed_and_reverted`, rows 85 and 113) takes the first line with `passab`, `spike`, `throwaway` or `probe`, and `revert`, `git checkout` or `restore`, and then asks it for `never commit`, `not commit` or `uncommitted` and for `git status`. The row 337 line (section 2.4) carries `throwaway` and `passab...`: placed before the existing probe line (Reading the brief), it must also say never committed and `git status` clean, or leave out `revert` and `restore`. The probe's first version, in Method step 6, failed exactly there.
- Locked lines the new rules sit beside: the gate writer's "Every anchored-pattern gate carries a trailing-newline row" (`test_gate_writer_briefs_and_proofs.py`: `anchored` and `trailing newline` on one line), step 5's "The gate itself is run as `--group=<id>` (or the file path)" (`test_readable_test_names.py`), the passability probe line (`test_s9c_gate_writer.py`: `passab`, `spike|throwaway|probe` and `revert|git checkout|restore` on one line), and the API sketch line (`test_gate_writer_env_traits_and_names.py`: `API sketch`, `greenfield` or `public API`, `top|first|start`, `contract`). Keep each line and its words; add the new rules as their own lines or within them.
- US spelling: `test_s9b_project_files.py` scans the builder, checker and gate writer agents, README.md and docs/profile.md, so write `phpstan analyze`, never `analyse`.
- Every Illuminate class and method a skill or agent names must exist in the pinned framework (`laravel_source.py`): `RateLimiter::hit()`, `Cache::add()`, `Cache::touch()` (Repository, `@method` on the facade), `RouteCollection::refreshNameLookups()`, `refreshActionLookups()`, `HashManager` and `Hash::partialMock()` do; check any other name you add.
- The agent files stay under the 48 KB startup budget (`agent_budget.py`); the builder is at 39.5 KB.
- Behavior cases in `evals/behavior-sets` pin text (`facts_check.py`): an edit to a pinned line must keep the pinned text.

## 6. Open

- Rows 333 and 341: the ruling makes the gate writer stop, which replaces row 333's own proposal (gate the behavior and raise it under Open). Confirm.
- Row 347: the ruling names the reviewer; `agents/laravel-reviewer-deep.md` reruns gates the same way (its G5 section) and is not gated here. Confirm whether it gets the same check.
- Row 348: its proposal also asks for "a port must be diffed line by line against its source"; the ruling does not include it, so it is not gated. Confirm or cut.
- Rows 340 and 344: one line in both the gate writer and the builder is the gate writer's choice of where the note saves time (both run PHPStan); rows 327, 340 and 344 get closed by it together.
- Row 339: closed as (c) by the gate writer's judgment (the `TypeError` is immediate and self-explaining).

## 7. Proofs

- Red on develop (208e6a0), each for its missing line: the 18 Python cases (7, 3 and 8 per file) fail on their own assertion (`no single paragraph or bullet states: ...`, `concurrency.md has no heading naming a cache-store fixed window`, `testing.md has no paragraph or bullet that states: ...`), never on an import or a missing file.
- Passable: with backed-up copies of the gate writer, builder and reviewer agents, concurrency.md, package-authoring.md, testing.md and the git-ignored pitfall-sources.md, a mutation (one line per rule in the three agents; in concurrency.md a check-then-act paragraph and a `### Cache-store fixed window` section of five bullets; one line each in package-authoring.md and testing.md; source rows citing 334, 341 and 348, 343, and 345) turned all 18 cases green. Under it `sh scripts/check.sh` passed (symbols, agent budget, facts, lexical) and `ddev exec vendor/bin/pest` passed (810). The whole unittest suite (1056 run) failed only on `test_s9c_gate_writer.test_an_uncommitted_passability_probe_is_allowed_and_reverted`, the first-match pin of section 5; with the probe's row 337 line extended by "never committed, with `git status` clean before the commit", that file, this gate's writer file, `test_gate_writer_briefs_and_proofs.py`, `test_readable_test_names.py`, `test_gate_writer_env_traits_and_names.py` and `test_s9b_project_files.py` all passed. Files restored, each `cmp` clean, `git status` showing only the gate files.
- Static analysis (row 332's rule, S12c's `Run PHPStan on your test files`): this gate has no PHP file, so PHPStan has nothing to analyze; the three Python files import only the standard library and `skill_content`.
- Secret scan, one path per call: `ddev exec gitleaks dir --no-banner <file>` on each gate file, each `no leaks found` with the scanned size matching the file (4492, 2499, 5883 bytes, and this contract).
- Suite on the gate tip: see section 8.

## 8. Suite on the gate tip

`sh scripts/check.sh` passes. `ddev exec vendor/bin/pest`: 810 passed, 0 failed. `env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate`: 1056 run, 18 failures, 3 skipped: exactly the 18 new cases of sections 2 to 4, nothing else.

## 9. Gate commits

One commit per file, subjects `test(gate): laravel-layer S12d <path>`: 949005c (tests/gate/test_gate_writer_dependency_gaps_and_filters.py), d2081bf (tests/gate/test_builder_reviewer_middleware_and_ac_coverage.py), a70d7a3 (tests/gate/test_cache_windows_routes_and_hash_notes.py), then this contract. The lock check may run as one loop over the union of these commits and paths (tests/S12c/CONTRACT.md section 3.1).
