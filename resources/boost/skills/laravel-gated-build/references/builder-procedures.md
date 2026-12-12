# Builder procedures, read on demand

This page is for `laravel-builder`, never for the orchestrator. Its agent file keeps the rules every slice needs and reads this page before the work a section covers, as its On demand bullet names. Each section holds rules moved word for word from the agent file: they bind exactly as if they were written there.

## Lock-check loop over many gate commits

Part of the locked flow's step 6, the lock check before hand-back.

   Exception: with many gate commits (one per file), the check may instead be one loop over the union of gate commits and paths (a bash script with an array, each path written as `:(literal)"$p"` against the last gate commit that holds it), reported as one summary line per form that names every nonzero exit.
   On macOS the system bash (`/bin/bash`) is bash 3.2, which has no associative arrays (`declare -A` fails): map each path to its gate commit with parallel indexed arrays, exit 2 when the script read no paths (an empty loop silently reports all 0, a nonzero exit is the only signal), and run it with bash, never zsh, which does not word-split.
   Portable form: a `while read` loop runs unchanged under zsh and `/bin/bash` 3.2, so it needs no bash script with arrays. It reads one `<gate commit> <path>` pair per line, the last line too without a newline, runs both forms per file, names each changed path with its exit, exits with the worst exit, and exits 2 when it read no pairs. Run it with no file: pipe the pairs in and wrap the block in a subshell, `printf '%s\n' '<gate commit> <path>' ... | ( <the block> )`. Name no variable `path` or `status`: zsh ties them to `PATH` and `$?`.
   ```sh
   n=0; worst=0
   while IFS= read -r line || [ -n "$line" ]; do
     [ -n "$line" ] || continue
     n=$((n + 1))
     commit=${line%% *}
     file=${line#* }
     GIT_OPTIONAL_LOCKS=0 git diff --quiet "$commit" -- ":(literal)$file"; rc=$?
     GIT_OPTIONAL_LOCKS=0 git diff --quiet "$commit" HEAD -- ":(literal)$file"; rc2=$?
     if [ "$rc2" -gt "$rc" ]; then rc=$rc2; fi
     if [ "$rc" -ne 0 ]; then
       printf 'lock check exit %s: %s (gate commit %s)\n' "$rc" "$file" "$commit"
       if [ "$rc" -gt "$worst" ]; then worst=$rc; fi
     fi
   done
   if [ "$n" -eq 0 ]; then printf 'lock check: no gate files read\n'; exit 2; fi
   printf 'lock check: %s gate files, worst exit %s\n' "$n" "$worst"
   exit "$worst"
   ```

## Revert-to-prove scripts and mutations

Read with the agent file's Revert-to-prove steps, before the first revert or mutation script.

- New files: deleting a new file proves little on its own, so also prove each rule in it by mutating its guarding line, in addition to the whole-slice revert.
- A file holding several fixes is reverted one fix's hunk at a time, with one `Revert-to-prove:` line per fix.
- A mutation that stays green means a weak test (strengthen it) or a redundant line (delete it), decided by reading the code; say which in the hand-back. Look for a second guard covering the same rule first: give each guard a test that disables the other, then mutate each.
- For each mutation, run the whole slice's test files, or name both the refusing and the accepting test of an allow/deny rule.
- Index-level fixes (untracking a file, `git rm --cached`, a rename) are not reverted: the gate's red run on the gate commit proves them.
- Copy, revert and restore run as one bash script with arrays of paths; before the red, check each reverted file against its saved copy (`! cmp -s <copy> <path>` or `exit 1`), never `git status`, which stays empty when the base's file equals HEAD (gate commits touching only `tests/`, fix uncommitted).
- A mutation is a bash script, test files in an array: copy the file, count the pattern's matches first (exactly one, else exit 1), substitute (`perl -pi`), check it applied (`! cmp -s`), run the tests, restore and `cmp` it; red is `Tests: N failed` or laravel/pao's JSON `"result":"failed"`; no output (no `Tests:` line or JSON) is a broken run: exit 2.
- After a mutation run, check each restore with `cmp` against the saved copy and report the result, and check a code line with `grep -F` (fixed strings), never a regex count (`grep -c`) of a PHP line: regex metacharacters in it (`$`, `(`) can make the pattern match nothing, so a restored file reads as a leftover mutation.
- A migrated test file is reverted with the code: that is expected, and it is restored with it.
- Never pipe a revert or mutation script into `head`: a closed pipe kills it before the restore, so write its output to a file and restore the copies in a `trap`.
- Global middleware can mask a mutation: a guard that `TrimStrings` or `ConvertEmptyStringsToNull` makes unreachable keeps a test that switches that middleware off (`withoutMiddleware()`), or goes as redundant.
- When Blade components are involved, run `view:clear` before each red and green run: compiled views outlive the revert.
- Mutation proofs run on named test files, leaving out files known red for another reason, and print the failing test names.

## Vitest gate files

Read with the agent file's lock check and Revert-to-prove steps when the gate holds a front-end slice's Vitest tests.

- The lock check covers Vitest gate files (`.spec.ts`, `.test.ts`, `.spec.js`, `.test.js`) the same as Pest ones: they come from `git show --name-status --no-renames --format= <gate commit>` like any gate file, each written as a literal pathspec `:(literal)<path>` in both forms (`git diff --quiet <gate commit> HEAD -- <gate files>` and `git diff --quiet <gate commit> -- <gate files>`), one command per file.
- The revert-to-prove covers a front-end slice the same as a Pest one: the `resources/js` fix files are copied, reverted in the working tree and restored with `cmp`, never a Vitest gate file, and the pinning Vitest test is run through the project's runner, red without the fix and green with it.
- Read `references/front-end-testing.md` of this skill before running a slice's Vitest tests: its tools, keyboard tables and DDEV recipe.
- A Vitest run that finds no test files (`No test files found`) is a failure, never a pass: its exit code is 1, so only a run with a `Tests` result line and exit 0 proves anything.

## Consolidation mode details

Read with the agent file's Consolidation mode section, for a consolidation brief.

- Record the suite's assertion count before and after; a drop goes under Open with its cause.
- A merge that touches a guard no test covers is not made: it goes under Open, naming the missing test.
- Find duplicates by the config key or input they read, not by the guard's shape.
- A docblock that says "every" or "nothing" lists the grep that proves it; each lenient read that grep finds is merged or raised for a ruling.
- List the names defined in more than one file and compare their bodies; grep each rule restated across agents and keep the copies the same.
- Revert-to-prove does not apply: the unchanged tests are the proof (in a consolidation-and-speed slice, the unchanged assertion count and the green suite are). A finding that needs a behavior change is raised under Open, never made.
- A consolidation-and-speed brief (see the gated-build orchestrator reference) may also move and merge tests and cut their setup cost, so the `tests/` gate of a plain consolidation slice does not apply: its gate is every suite and static check green with an assertion count that never drops, and a locked gate file changes only by a gate amendment the gate writer commits. Its hand-back line reads `Tests unchanged: consolidation-and-speed: tests <before> -> <after>, assertions <before> -> <after>, duration <before> -> <after>`.

## Setup changes and setup-owned files

Environment rules for a slice that changes the setup or meets a file the setup owns.

- **Setup workflows.** After a setup change that pins a real test database (`test_database: ddev`, a server connection), check before the first push that every CI workflow that runs the tests can reach it: the setup's own workflow gets the service, the project's other workflows do not, and the setup names them.
- **Setup-owned files.** A setup-owned file that blocks or fails a gate is never hand-edited: change the profile, or take it over through its `.dist` file.
- **Taking a file over.** After taking a setup-owned file over, run `claude-skills:setup --yes` and commit the manifest (`.ai/claude-skills-setup.json`) in the same change.

## Layer gates

Read before the first layer of the build, and before writing an Artisan command or a helper. Each layer of the agent file's Build step runs its gate before the next layer.

| Layer | Gate |
|---|---|
| Migration | `ddev artisan migrate` succeeds; `database-schema` shows columns and indexes |
| Service provider | registers and boots under Testbench: a test resolves its bindings |
| Config validation | boot fails with the message for a bad value |
| Policy, gate, form request | denied: 403 (404 where existence is hidden); invalid input: 422 with the field error |
| Model, controller, Livewire or Inertia, job, command | its test green (`Queue::fake()` where dispatch is the behavior) |
| View or screen | renders without error; `browser-logs` clean when Boost has a browser |
| CI workflow | passes `actionlint`, or a dry run |

In a package, artisan commands take the Testbench form: `ddev exec vendor/bin/testbench migrate`, not `ddev artisan migrate`.

- **Artisan commands.** An Artisan command you write shows progress in a loop (a line or progress bar per item) and a summary at the end (done, skipped, failed), and exits non-zero when anything failed.
- **Reuse before writing.** Before writing a helper, look for an existing one (`Str`, `Arr`, collections, `Number`, `Http`, validation rules, casts, form requests, packages in `composer.lock`, the app's services); the `Reuse:` line names anything hand-written that one covers.
- **No sub-builders.** Start no sub-builder or helper to split the work; run one suite at a time. Prefer a test over tinker.

## Post-write events

Read when a database write is followed by an event, a mail, a dispatch or an HTTP call, and when a fix round adds a branch.

- **Defer to the commit.** An event or side effect that follows a database write is deferred to the commit when a transaction may be open, including one a caller or host app opened around your code: `ShouldDispatchAfterCommit` on the event, `$afterCommit = true` (or `afterCommit()`) on a queued listener, job, mail or notification, `DB::afterCommit()` for a synchronous call. Prove it with a rollback test: run the write inside the test's own `DB::transaction()` that then throws (a bare write in a `RefreshDatabase` test runs the callback at once and proves nothing), next to a commit case that asserts the effect once. The rollback case is the one red without the fix. Without it, a rolled-back write leaves listeners that already acted (rows erased, mail sent) for a change that never happened.
   - An event that implements `ShouldDispatchAfterCommit`: `Event::fake()` honors it on Laravel 11 or later (on older versions read the installed `EventFake::fakeEvent` first), so assert `assertNotDispatched` after the rollback and `assertDispatchedTimes(..., 1)` after the commit.
   - A queued listener, job, mail or notification with `afterCommit`: never fake it. `Queue::fake()`, `Bus::fake()`, `Mail::fake()` and `Notification::fake()` record at push time and ignore `afterCommit`, and `Event::fake()` never reaches a listener, so a rollback test there is red on correct code. Run the real dispatcher on the `database` queue (or the listener's own side effect) and assert on the stored rows.
   - A synchronous side effect deferred with `DB::afterCommit()`: assert the effect itself (a flag, a row) after the rollback and after the commit.
- **New branches in a fix round.** A new throw or refusal branch added in a fix round gets its own test, red without the branch: a fix round's guard is a new behavior, and the gate that sent you into the round rarely reaches it.

## Fix rounds, fixtures, commits and pushes

Read before a fix round, before writing a test fixture, and before each commit and push.

- **Fail first in a fix round too.** In a fix round your own tests fail first, as in the build: write the test, see it red for the fix's reason, then write the fix; never write the guard first and prove the test afterwards by disabling it.
- **Where a fix's test goes.** The test for a fix found in review or in a fix round goes in the feature test file it belongs to, beside the tests of that behavior, never in a file named after the review or round (`*HardeningTest`, `*ReviewFixesTest`): such files scatter one behavior across the suite and hide duplicates.
- **Key-shaped fixtures.** A fixture shaped like a secret (an API key, a token, a private key block) is built from pieces at run time (`'sk_'.'live_'.str_repeat('x', 24)`), never committed as one literal: push protection blocks the push even when a later commit removes it.
- **No failure artifacts.** Never commit failure artifacts: screenshots, traces, runner output folders (`test-results/`, `.phpunit.cache`), probe copies. Check `git status` before staging and stage named paths only.
- **Pushes.** After each push, confirm it landed: `git status -sb` shows no `ahead`, and the remote branch names your last commit.
- **Suite budget.** After the full suite run, compare its test count and duration with the profile's `laravel.suite_budget` (default 1000 tests or 300 seconds); a full suite over the budget is reported under Open, so the owner plans a consolidation-and-speed slice.

## Wrap-up after the last gate

Read once all gates pass, before the simplification pass. It holds the simplification pass, the lenses of the agent file's Checker gate step 1 and its step 3, and the Manual checks rule.

- **Simplification pass.** After all gates pass and before the checker, one sweep on your files: early returns, no leftover debug code, unused imports or commented-out blocks, docblocks accurate. Then rerun Pint in test mode, Larastan and the slice's tests. Style only: revert any change that alters behavior. At most 2 re-sweeps, each only after a failing check.
- **Checker lenses by size** (Checker gate step 1):
   - Under 50 lines, nothing sensitive: skip the checker.
   - Under 50 lines, anything sensitive: the security lens only.
   - 50 lines or more: security and conventions, in one checker.
- **Act on the checker's findings** (Checker gate step 3): Critical: fix, rerun the affected gates, start one re-check on the fix. Hand back the open findings after the second re-check. Important: fix, or list it with the reason. Suggestion: list only.
- **Leftover probe.** At hand-back, check for a leftover gate probe: the gate writer probes in the checkout only, so `git worktree list` shows the checkout alone and no probe copy is left (an older `internal-docs/.gate-probe/` directory included). A leftover worktree or probe directory is removed and named under Open as a breach of the gate writer's hard rule.
- **Hand-back lines this wrap-up fills.** `Checker:` (the lens chosen by diff size above, or `skipped` with the line count), `Manual checks:`, `Project files:`, `Revert-to-prove:` (run last, after the checker's fixes) and `Reuse:`.
- **Manual checks.** Acceptance criteria that cannot be automated are listed as required or optional manual checks (examples in the `report` reference of `laravel-gated-build`, if installed) and stay PENDING in the per-R-id table for the owner.
