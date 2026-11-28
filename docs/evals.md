# Evals and the benchmark

The package checks itself in three tiers. This page is for maintainers and contributors working in a checkout of this repository; nothing here runs in a project that installed the package.

| Tier | Command | Model calls | When |
|---|---|---|---|
| Deterministic | `sh scripts/check.sh` | none | every push (CI runs it) |
| Release evals | `python3 scripts/release_evals.py` and `python3 scripts/scenario_check.py` | yes, on your Claude Code seat | before a release, scoped to what changed |
| Benchmark | `evals/benchmark/run --builder <builder>` | only what your builder makes | before and after a change to a builder or agent |

Everything needs Python 3.9 or later and nothing else, except the benchmark, which needs DDEV. PHP never runs on the host.

## Deterministic tier

`sh scripts/check.sh` runs every gate and prints one `ok` or `FAIL` line each. The eval gates are:

- **lexical routing**: `scripts/lexical_route.py` ranks every trigger query in `evals/trigger-sets/<skill>.json` against every skill listing (`description` and `when_to_use`) with BM25 and compares the ranks with `evals/routing-baseline.json`. A positive query whose skill falls below its recorded rank, or a negative query (a near miss that belongs to a sibling skill) whose skill newly ranks first, fails the gate.
- **facts**: `scripts/facts_check.py` checks that every behavior case in `evals/behavior-sets/` pins the text its answer depends on (`facts`: a file plus patterns it must or must not contain), and that a case starting `laravel-builder` runs once.
- **release**: `scripts/release_evals.py` runs once with a stub `claude` that answers with a usage-limit message, and must stop with exit 3.

After you change a skill's `description` or `when_to_use`, or a trigger set, rerun the baseline and review the diff before you commit it:

```sh
python3 scripts/lexical_route.py --report      # recall per skill, no check
python3 scripts/lexical_route.py --baseline    # rewrite evals/routing-baseline.json
git diff evals/routing-baseline.json
```

A rank that got worse in that diff is a routing regression you are choosing to accept, so say why in the commit.

The PHP side of the package has its own checks beside `check.sh`, run inside this repository's DDEV, as CI runs them:

```sh
ddev exec vendor/bin/pest                                             # the rule, setup and agent tests
ddev exec vendor/bin/phpstan analyse                                  # Larastan at level 8 on src/ (phpstan.neon.dist, no baseline)
ddev exec vendor/bin/phpstan analyse -c phpstan-dead-code.neon        # unused public code in src/
python3 -m unittest discover -s tests/gate                            # the gate unit tests
```

## Release evals

The release evals run `claude -p` against the behavior cases in `evals/behavior-sets/*.json` and the trigger queries, with this working tree loaded as the plugin (`--plugin-dir`). They spend your seat's usage, so they run only at release time and only for what changed since the last `v*` tag.

```sh
python3 scripts/release_evals.py --dry-run     # what would run and the call count; no model call
python3 scripts/release_evals.py               # run it
python3 scripts/release_evals.py --since v1.0.0-beta.1
python3 scripts/release_evals.py --only review-weakened-tests,debugger-hypotheses --runs 3
python3 scripts/scenario_check.py --changed    # routing scenarios for changed listings
```

**What runs.** The changed files are `git diff --name-only --no-renames <since>` plus untracked files (a moved file counts at both paths). Before the first release there is no `v*` tag to diff against, so every case runs; a `--since` that names no commit is a usage error. A behavior case runs when one of these changed: a file its `facts` name (a file in a skill's folder counts as the whole skill), its `cwd` or `overlay` folder, the agent it expects (`agents/<agent>.md`) or a skill that agent preloads in its `skills:` frontmatter, or the case itself. A trigger query runs when its skill's listing changed, the query is new, or the project the queries run in (`evals/fixtures/routing/`) changed; a change to a skill's body or references runs no trigger query. The smoke set in `evals/smoke.json` (at most 10 ids) always runs too. A dry run prints the selection, then one line per case to run. With a changed reference of `laravel-package-verdicts`, the one case that depends on it (`planner-avoid-verdict`, whose agent preloads that skill) is also in the smoke set:

```
since v1.0.0-beta.1: 1 changed file(s); skills: laravel-package-verdicts
selected 4 case(s) (4 smoke), 0 cached pass(es), 4 to run: 1 behaviour, 3 trigger
model calls: 4 minimum, 8 at most (retries 1; repeated runs are not retried)
  behaviour planner-avoid-verdict  runs: 1
  trigger   laravel-gated-build#0
  trigger   laravel-package-verdicts#0
  trigger   laravel-pitfalls#0
```

**Scoring.** A behavior case passes when every `must_match` group matches one of its alternatives and no `must_not_match` pattern matches, and when the right agents ran: an agent named in `expect_agent` or `expect_agents` that never started, more agents than `max_agents`, or any agent in `forbid_agents` fails the case. A case with `copy_cwd` runs in a throwaway copy of its fixture; with `setup`, the runner runs that script in the copy and lets it build the git history. A link in the fixture that points outside it, such as `.claude/skills`, is replaced in the copy by a copy of its target, so nothing a run writes reaches your checkout. A failure is retried once (`--retries`). A passing result is cached in `evals/.cache/` (git-ignored) until the case or a file it depends on changes; `--no-cache` ignores the cache.

**Repeated runs.** `--runs N` (at most 3) repeats only the cases that set `runs` above 1; such a case passes only when every run passes. A case that starts `laravel-builder` always runs once: a builder run writes code and costs a full build.

**Usage limits.** A usage-limit message ("You've hit your 5-hour limit", "Claude usage limit reached", "You're out of extra usage") from a failed call is an error, never a failure. Only a failed call counts (a result marked as an error, or a nonzero exit), and only its error result and its stderr are read, never the assistant's own text, so an answer that discusses a rate limiter is scored as usual. An overloaded API is a harness error and is retried. The run stops at the first one, retries nothing and starts no further case:

```
passed: 0 (0 cached) | failed: 0 | errors: 1 (1 usage limit) | not run: 1 | model calls: 1
stopped at a usage limit: rerun after the reset; cached passes are kept
```

| Exit | Meaning |
|---|---|
| 0 | every selected case passed |
| 1 | a case failed, or another error (a timeout, no answer) |
| 2 | usage error (an unknown `--only` id, a `--since` that names no commit, `--runs` outside 1 to 3) |
| 3 | stopped at a usage limit |

**Scenarios.** `scripts/scenario_check.py` runs the realistic prompts in `evals/scenarios.json`, each inside a fixture project, and checks which skill loads (`expect_any`, `expect_none`). With `--changed [REF]` it keeps only the scenarios that name a skill whose listing changed. It reads the listing as the release evals do, stops at a usage limit with exit 3, and treats an unknown `--only` id as a usage error (exit 2).

## Benchmark

The benchmark is a fixed set of Laravel tasks on the fixture app, so you can compare builders, or one builder before and after a change to its agent, on the same work. Each task in `evals/benchmark/tasks/<id>/` has a `task.json` (requirements with Given/When/Then acceptance criteria), acceptance tests under `tests/` and a reference solution under `solution/` that only the stub builders read.

| Task | What the builder adds |
|---|---|
| `daily-signups-command` | an artisan command with a strict date argument |
| `payment-webhook-idempotency` | a webhook stored once per event id, excluded from request-forgery protection |
| `project-access-policy` | a policy-guarded JSON route (owner 200, others 403, guests 401) |
| `prune-stale-login-records` | a prunable model and its daily `model:prune` schedule |
| `signed-unsubscribe-link` | an expiring signed route |
| `throttled-export-route` | a named rate limiter per IP address |

### Run it

Create the fixture app once (a Laravel 13 app with Boost and this package, in its own DDEV project), then run the benchmark from the repository root:

```sh
bash scripts/make-fixture-app.sh
evals/benchmark/run --builder stub-ok                   # the reference solutions: every task passes
evals/benchmark/run --builder ./bin/my-builder          # your builder, from the repository root
evals/benchmark/run --builder "my-builder --quiet" --task throttled-export-route --timeout-minutes 20 --stop
```

`--builder` takes a builder command, written as in a project profile: the runner calls it as `<command> <brief-file> <handback-file>` from the project copy, exactly as a gated build calls an outside builder ([outside-builders.md](outside-builders.md)). Since it runs from the copy, a program written as a relative path (`./bin/my-builder`, `../tools/build`) is first resolved against the folder you started the benchmark from; a bare name is looked up on your PATH. Only a leading `./` or `../` program word is resolved: any other relative path (an argument, or a script after an interpreter, as in `sh tools/build`) would be read inside the copy, so give it as an absolute path. Any builder works: a local AI behind a wrapper script, a team tool or a person with an editor. It reads the brief ([brief-format.md](brief-format.md)), builds in the folder the brief names, commits, writes the hand-back and exits 0 (3 when it is unavailable). A name of a file in `evals/fixtures/benchmark/bin/` (such as `stub-ok`) runs that stub instead; the stubs call no model and exist to test the runner.

A wrapper around a tool that takes a prompt can be this small:

```sh
#!/bin/sh
# my-builder <brief-file> <handback-file>
brief=$1 handback=$2
your-ai-tool --prompt-file "$brief" || exit 1      # builds and commits in the brief's Project root
# then write the hand-back lines the brief format asks for into "$handback"
```

### What the runner does

The runner copies `fixtures/app` to a folder outside the checkout (your system temp folder, `lcs-benchmark-<digest>/app`) and runs it as the DDEV project `lcs-benchmark-<digest>`, the digest of your checkout path, so two checkouts never share a project. Builders never work in `fixtures/app`. For each task, in task-id order:

1. It resets the copy to its base: commits, edits, untracked and git-ignored files go (except `vendor/` and `.ddev/`), `.env` comes back from `fixtures/app`, the copy's own DDEV database is emptied, and a copy whose `vendor/` a builder changed (a `composer require`) is rebuilt from `fixtures/app`. Then it commits the task's tests as the gate commit `test(gate): <id>` and writes the brief.
2. It runs the builder, with `--timeout-minutes` (default 30) per round.
3. After an exit 0 it checks both lock checks (a changed gate file fails the task), the test configuration (a changed `phpunit.xml` or another file that decides isolation fails it), then a clean tree, the hand-back (`scripts/handback_check.py`), the acceptance tests, which it reruns itself, and every `R<n>` line `PASS`.
4. Uncommitted work, a rejected hand-back, a red gate or an open requirement sends the task back to the same builder with a `## Findings (round <n>)` section appended to the brief, naming the failing tests; after 3 rounds the task fails.

The fixture app tests with PHPUnit (Laravel's skeleton, no Pest), so the brief's `Pest command:` field holds a PHPUnit command, `ddev exec vendor/bin/phpunit <gate files>`; the field keeps its name from the brief format, which serves Pest projects too.

```
benchmark: 6 task(s) | builder: ./bin/my-builder | ddev project: lcs-benchmark-058cc653ec
daily-signups-command: PASS | rounds: 1 | time: 41.3s
payment-webhook-idempotency: FAIL | rounds: 3 | time: 312.8s | gate red
...
passed: 5/6 | failed: 1 | builder: ./bin/my-builder | time: 1022.4s
```

Each task line gives the result, the rounds used and the task's wall-clock time. A builder that exits 3 is an error, not a failure: the task line says `ERROR ... builder unavailable (exit 3)` and the run stops. A failure of the runner's own steps (preparing or resetting the copy, emptying its database, the gate commit) is an error too, never the builder's failure: the task line says `ERROR ... runner error: <what failed>`, it is not counted as failed, and the run stops.

| Exit | Meaning |
|---|---|
| 0 | every task passed |
| 1 | a task failed |
| 2 | usage error: no `--builder`, an unknown task, no fixture app, or no DDEV (nothing runs) |
| 3 | stopped at an unavailable builder |
| 4 | stopped at a runner error (the copy, its database or the gate commit could not be prepared) |

The briefs, hand-backs and builder logs of the last run stay in `<temp>/lcs-benchmark-<digest>/last-run/`. The project keeps running for the next run, unless you pass `--stop`, which stops it when the run ends; stop it later with `ddev stop lcs-benchmark-<digest>` (the header line names it). After `bash scripts/make-fixture-app.sh --force`, the next run makes a fresh copy.

### Comparing before and after

Run the same builder on the same tasks before and after your change, and compare the passed count, the rounds and the time per task. The tasks are small and fixed, so a change in rounds or a new failure points at the change, not at the task. To add a task, give it a kebab-case folder with `task.json`, acceptance tests named by their AC ids that fail as a whole on the bare fixture app (a guard test, such as one proving that other routes keep request-forgery protection, may pass on its own), and a `solution/` that passes them without touching `tests/`; `evals/benchmark/run --builder stub-ok --task <id>` must pass and `--builder stub-claims-pass --task <id>` must fail with `gate red`. Then mutate the reference solution once per requirement (break the one behavior its acceptance test pins, run the task with `stub-ok`, restore the file) and see that requirement's acceptance test go red against the wrong solution: a requirement no mutation turns red is not tested yet.
