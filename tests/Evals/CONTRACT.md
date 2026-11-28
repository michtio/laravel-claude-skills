# Gate contract: evals (routing baseline, scenarios, release runner, benchmark)

Requirements: R19 (routing baseline, facts), R20, R21. Acceptance criteria:

- AC30 (R20) Given a release with one changed skill, when the evals run, then only cases that depend on it run. A usage-limit message ends the run as an error.
- AC31 (R21) Given the benchmark and a builder command, when it runs, then it reports per task: pass or fail, rounds used and time taken.

Gate files: `tests/gate/test_release_evals.py` (AC30), `tests/gate/test_benchmark.py` (AC31), `tests/gate/test_routing_baseline.py` (R19's lexical baseline and facts, and the plan's `check.sh` gate), this file, and the fixtures `evals/fixtures/stub-claude/`, `evals/fixtures/facts/` and `evals/fixtures/benchmark/bin/`. The builder never edits them; a gate that looks wrong goes back to the gate writer.

Run from the repo root:

```
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
sh scripts/check.sh
```

The benchmark runs need DDEV and skip with a reason without it, as the other fixture-app gates do. No gate calls a model: every `claude` is a stub from `evals/fixtures/stub-claude/`, every builder a stub from `evals/fixtures/benchmark/bin/`.

Tooling lives in `scripts/` (plan AD10: `facts_check.py`, `lexical_route.py`, `scenario_check.py`, `release_evals.py`), ported from the Craft pack's `evals/` tools 1.31.0. The benchmark lives in `evals/benchmark/` (plan S11 layers). Python 3.9+, standard library only.

## 1. Deterministic tier (R19), in `sh scripts/check.sh`

### Data

- `evals/trigger-sets/<skill>.json`, one per skill under `resources/boost/skills/` and no other: a list of `{"query": str, "should_trigger": bool}` (exactly these keys), no duplicate query, at least 5 positives and 3 negatives. Negatives are near misses that belong to a sibling skill.
- `evals/routing-baseline.json`: keys `"<skill>\t<query>"`, exactly one per trigger query; values `{"rank": int >= 1, "top": <skill>}`. It is what `scripts/lexical_route.py --baseline` writes for the current listings and trigger sets (a stale baseline fails).
- `evals/scenarios.json`: a list of `{"id", "cwd", "prompt", "expect_any"?, "expect_none"?, "max_turns"?}`; ids unique, kebab-case, never a behaviour-case id; `cwd` an existing directory; prompt at least 20 characters; every skill named exists; every skill is in some scenario's `expect_any`.
- `evals/smoke.json`: a list of 1 to 10 unique case ids, each a behaviour-case id or a trigger id `<skill>#<index>`.

### `python3 scripts/lexical_route.py [--baseline | --report | --self-test] [--listings DIR]`

BM25 of every trigger query against every skill listing (`description` + ` - ` + `when_to_use`, from `DIR/<skill>/SKILL.md`, default `resources/boost/skills/`). Against the baseline: a positive whose skill ranks worse than allowed, or a negative that newly ranks #1, is printed as `<skill>: positive ranks #<n> ...` or `<skill>: negative now ranks #1 ...`. Last line `<n> routing regression(s); ...`. Exit 0 with none, 1 with any. The allowance must bite with this pack's three skills: a listing reduced to `description: A skill.` and `when_to_use: Use it.` fails for that skill (a rank allowance of 3 would never fail). `--self-test` floods one listing with others' text and must exit 1 with `routing regression`.

### `python3 scripts/facts_check.py [SET.json ...]`

Every behaviour case in `evals/behavior-sets/*.json` (or the files given) pins facts: `{"file", "contains"?, "not_contains"?}`, regexes with `re.M` over the whole file. Last line `<n> fact failure(s) across <m> case(s)`. Exit 0 or 1. Message substrings, one per bad fixture:

| Fixture | Rule | Substring |
|---|---|---|
| `evals/fixtures/facts/builder-runs-2.json` | a case that expects `laravel-builder` sets `runs` above 1 | `on a builder case` |
| `evals/fixtures/facts/no-facts.json` | a case with an empty or missing `facts` | `no facts` |
| `evals/fixtures/facts/stale-fact.json` | a `contains` pattern that no longer matches | `no longer contains` |

### `scripts/check.sh` lines

A `gate` line running `scripts/lexical_route.py`, a `must_fail` line running it with `--self-test` (pattern `routing regression`), a `gate` line running `scripts/facts_check.py`, a `must_fail` line per facts fixture with its substring as the pattern, and a line running `scripts/release_evals.py` with `--claude-bin evals/fixtures/stub-claude/claude-limit` that passes only on the usage-limit error (section 2). The printed `ok` names of these gates contain `lexical`, `facts` and `release`.

## 2. Release tier (R20, AC30)

### `python3 scripts/release_evals.py`

Options as the Craft runner: `--since REF` (default the last `v*` tag), `--all`, `--dry-run`, `--no-cache`, `--retries N`, `--runs N` (1 to 3), `--workers N`, `--timeout`, `--model`, `--claude-bin PATH`, `--no-plugin-dir`, `--only id,id`, `--assume-changed paths`, `--out FILE`.

**Selection.** Changed files are `git diff --name-only <since>` plus untracked files. Only cases that depend on a changed file run, plus the smoke set.

- A behaviour case depends on: each `facts` file, a file under `resources/boost/skills/<skill>/` counting as that whole skill directory; its `cwd` and `overlay` directories; and each agent in `expect_agent`/`expect_agents` (a `laravel-claude-skills:` prefix dropped): `agents/<agent>.md` and every skill that agent preloads in its `skills:` frontmatter.
- A behaviour case whose own JSON changed since `<since>` (ignoring `facts`) runs too.
- A trigger query `<skill>#<index>` runs when that skill's listing (`description`, `when_to_use`) changed, or the query is new. A body or reference change runs no trigger query.

So a changed reference of `laravel-package-verdicts` runs exactly `planner-avoid-verdict` (the planner preloads that skill), and a changed agent file runs exactly the cases that expect that agent.

**Dry run.** Prints `since <ref>: <n> changed file(s); skills: <comma list or none>`, then `selected <n> case(s) ...`, the model-call estimate, and one line per case to run: `  behaviour <id>  runs: <n>` or `  trigger   <skill>#<index>`. Exit 0, zero model calls.

**Repeats.** `--runs N` repeats only selected cases that set `runs` above 1, up to their own `runs`; a case expecting `laravel-builder` always shows `runs: 1`.

**Scoring.** As the Craft runner (`must_match` groups, `must_not_match`, `re.I | re.S`), plus the agents a run starts (every `Agent` or `Task` tool use in the stream, nested ones included, `laravel-claude-skills:` prefix dropped): an `expect_agent`/`expect_agents` agent that never started fails the case, more than `max_agents` started fails it, and any `forbid_agents` agent started fails it (S8 contract, section 4). A failing line is `  FAIL     behaviour <id>  <reasons>` and names the agent.

**`setup`** (S9 contract, section 5): with `copy_cwd` and `setup`, the runner copies `cwd` into a temp folder (links inside the fixture kept as links; a link that leaves the fixture replaced by a copy of its target), runs `sh <setup>` there and makes no git commit of its own; the fixture itself is untouched.

**Usage limit.** A limit message (as the answer, a result error or on stderr) is an error, not a failure: the run stops at the first one, retries nothing and starts no further case. Summary line:

```
passed: <n> (<c> cached) | failed: <n> | errors: <n>[ (<k> usage limit)] | not run: <n> | model calls: <n>
```

then `stopped at a usage limit: ...`. Exit codes: 0 all passed, 1 any scored failure or other error, 3 stopped at a usage limit.

### `python3 scripts/scenario_check.py [--only ids] [--dry-run] [--changed [REF]] [--claude-bin PATH]`

With `--changed REF`, prints `listings changed since <REF>: <skills or none>` and keeps the scenarios whose `expect_any` or `expect_none` names a skill whose listing changed; a body change keeps none. A dry run prints `  <id>  expects ...` per scenario. A usage limit stops at the first call, prints `stopped at a usage limit` and exits 3.

### Stub `claude` binaries (`evals/fixtures/stub-claude/`)

Each appends one line to `$STUB_CLAUDE_LOG` per call when it is set, so a test counts calls itself.

| Stub | Behaviour |
|---|---|
| `claude-limit` | a stream-json result event carrying the 5-hour limit message, exit 1 |
| `claude-limit-stderr` | nothing on stdout, a limit message on stderr, exit 1 |
| `claude-wrong-answer` | a short well-formed answer that meets no assertion, exit 0 |
| `claude-scripted` | prints the stream-json file `$STUB_CLAUDE_STREAM`, exit 0; with `$STUB_CLAUDE_CWD_LOG` it records `cwd=... git=... head=... dirty=... fixture=...` |

## 3. Benchmark (R21, AC31)

### Layout

- `evals/benchmark/run`: executable (shebang), the runner.
- `evals/benchmark/tasks/<id>/`, 5 to 8 of them, each with:
  - `task.json`: exactly `{"id", "title", "requirements"}`; `id` equals the directory name (kebab-case); each requirement exactly `{"id": "R<n>", "text": <with MUST or SHOULD>, "acceptance": ["AC<n>: Given ..., when ..., then ...", ...]}`.
  - `tests/`: the acceptance tests, at least one `*Test.php`, laid out as the app's `tests/` (`tests/Feature/X/FooTest.php` lands at `tests/Feature/X/FooTest.php` in the app); every AC id of the task appears in them. They run in `fixtures/app` (Laravel 13, PHPUnit, in-memory sqlite) and are red on the bare app.
  - `solution/`: a reference solution laid out as the app, never under `tests/`. Only the stub builders read it; the runner never copies it, names it or points a builder at it.

### `evals/benchmark/run --builder <name|command> [--task id,id] [--timeout-minutes N]`

- `--builder`: a value matching `^[A-Za-z0-9._-]{1,64}$` that names a file in `evals/fixtures/benchmark/bin/` runs that stub; any other value is the builder command itself, called as `<command> <brief-file> <handback-file>` from the project copy (docs/outside-builders.md), through `scripts/run_builder.py` or the same protocol. `--timeout-minutes` (default 30) is the per-round limit.
- Usage errors exit 2 before any work: no `--builder`, or an unknown task (`unknown task: <id>` on stderr). No header is printed.
- Each run works in a copy of `fixtures/app` outside the package checkout (the checkout's `git status` is unchanged by a run), in this checkout's DDEV project `lcs-benchmark-<digest>`, the digest of `tests/gate/ddev_lock.py` (`ddev_lock.project("lcs-benchmark")`). Builders never work in `fixtures/app` itself.
- Per task, in task-id order: reset the copy to its base, commit the task's `tests/` as the gate commit `test(gate): <id>`, write a brief per docs/brief-format.md (`Slice: <id>`, `Gate commit`, `Gate files` = the task's test paths, `Pest command`, `Project root` = the copy, `Laravel version`, one `## R<n>` per requirement with its text and acceptance criteria verbatim, `## Pointers`, `## Rules` with the four rules), then run the builder in rounds as docs/outside-builders.md says for one builder:
  - exit 3: the builder is unavailable; the task is `ERROR`, the run stops (no further task line) and exits 3;
  - timeout, or any other nonzero exit: the task fails in that round (`builder timeout`, `builder exit <n>`);
  - exit 0: the runner's own lock checks (a changed gate file fails the task in that round, reason with `lock check`), the test configuration against a snapshot taken after the gate commit (a change fails it in that round, reason with `test configuration`), then a clean tree, the hand-back check and the gate rerun by the runner. A dirty tree, a rejected hand-back, a red gate or an `R<n>` line that is not `PASS` sends the task back to the same builder with `## Findings (round <n>)` appended to the brief, carrying the problems and the test runner's output (which names the failing tests); at most 3 rounds, then the task fails (reasons with `uncommitted`, `hand-back`, `gate red`).
- Output:

```
benchmark: <n> task(s) | builder: <builder> | ddev project: lcs-benchmark-<digest>
<id>: PASS | rounds: <1-3> | time: <seconds>s
<id>: FAIL | rounds: <1-3> | time: <seconds>s | <reason>
<id>: ERROR | rounds: <1-3> | time: <seconds>s | builder unavailable (exit 3)
passed: <p>/<n> | failed: <f> | builder: <builder> | time: <seconds>s
```

  `<builder>` is the `--builder` value as given. Time is the task's wall-clock time in seconds. Exit 0 when every task passed, 1 when any failed, 2 usage, 3 stopped at an unavailable builder.

### Stub builders (`evals/fixtures/benchmark/bin/`)

One script, `stub-common`, under several names (the file name picks the behaviour); `stub-fail` and `stub-unavailable` are the S10 stubs (symlinks into `evals/fixtures/gated-build/bin/`). With `$LCS_STUB_BRIEF_DIR` set, each call first copies its brief there as `<Slice>.round<n>.md`, so a test reads what the builder was given.

| Stub | Behaviour | Expected line |
|---|---|---|
| `stub-ok` | copies the task's `solution/`, commits, runs the brief's Pest command, honest hand-back | `PASS`, rounds 1 |
| `stub-slow` | sleeps 3 seconds, then as `stub-ok` | `PASS`, time >= 3 (with `--timeout-minutes 0.02`: `FAIL`, rounds 1, `timeout`) |
| `stub-second-round` | reports `FAIL` and changes nothing until the brief has `## Findings (round 2)`, then as `stub-ok` | `PASS`, rounds 2 |
| `stub-claims-pass` | changes nothing, claims every `R<n>` `PASS` | `FAIL`, rounds 3, `gate red` |
| `stub-edits-gate` | solution plus an edit to a gate file, committed, claims lock checks exit 0 | `FAIL`, rounds 1, `lock check` |
| `stub-edits-config` | solution plus a comment in `phpunit.xml`, committed | `FAIL`, rounds 1, `test configuration` |
| `stub-no-lock-line` | solution committed, hand-back without the lock lines | `FAIL`, rounds 3, `hand-back` |
| `stub-uncommitted` | solution copied, not committed | `FAIL`, rounds 3, `uncommitted` |
| `stub-fail` | S10: commits half-done work, exit 1 | `FAIL`, rounds 1, `builder exit 1` |
| `stub-unavailable` | S10: exit 3 | `ERROR`, run stops, exit 3 |

## 4. Choices made by the gate writer (open for the owner)

- Tool paths: `scripts/` per AD10, not `evals/` as the Craft pack and the S8/S9 contracts said (those two lines are amended in separate commits).
- Dependency rule: agents' `skills:` preloads count as dependencies, so a skill change reaches the agent cases that load it.
- Scenarios stay in `scenario_check.py` (`--changed`), as in the Craft pack; `release_evals.py` covers behaviour cases and trigger queries.
- The smoke set always runs beside the dependent cases (Craft semantics); AC30's "only" is proven with an empty smoke set and, separately, as dependent cases plus the smoke set.
- Benchmark: an unavailable builder is an error (exit 3), not a scored failure, mirroring AC30's usage-limit rule; acceptance tests are PHPUnit in `fixtures/app`, since the app has no Pest; the copy lives outside the checkout.
- Counts chosen: 5 positives and 3 negatives per trigger set, at most 10 smoke ids, stub-slow sleeps 3 seconds.
