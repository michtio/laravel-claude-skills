# Gate contract: the second pass over the field-test gaps (pack side)

Slice S11d of the laravel-layer spec, pack side. No new requirement: the slice keeps every R id met (decisions log 2026-11-27, "second pass on Auth Kit"). The rows are the gaps-log rows opened after S9d-2 merged, row 186 onward (rows 186 to 294 when this gate was written; 282 to 294 are the Auth Kit pass's own findings), as the S11d block of `internal-docs/specs/2026-11-26-laravel-layer/plan.md` says, "including the setup writing the environment branches instead of `main`". The full triage of every open row (already fixed, pack change, not a pack issue, Craft pack only) is in the git-ignored `internal-docs/s11d-triage.md`; the builder works from it, including the pack changes listed there as "no gate, text change".

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; under G3 it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes each row in `skills-gaps.md` with the commit that fixed it.

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_briefs_and_proofs.py'
python3 -m unittest discover -s tests/gate -p 'test_builder_consolidation_and_proofs.py'
python3 -m unittest discover -s tests/gate -p 'test_reviewer_reruns_and_release_lens.py'
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_claims_bindings_and_ci.py'
python3 -m unittest discover -s tests/gate -p 'test_branches_docs_and_gated_build_reset.py'
python3 -m unittest discover -s tests/gate -p 'test_shared_agent_lists.py'
python3 -m unittest discover -s tests/gate -p 'test_stores_sessions_naming_and_audits.py'
ddev exec vendor/bin/pest tests/Profile/WorkflowBranchesTest.php tests/Profile/InstalledSkillsCheckTest.php tests/Profile/RunnerQuotingTest.php tests/Profile/WorkflowServiceHintTest.php
ddev exec vendor/bin/pest tests/Profile/ProfileDefaultBranchTest.php tests/Profile/ProfileRound2Test.php
sh scripts/check.sh
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
ddev exec vendor/bin/pest
```

## 1. How content is read

As in tests/SkillContent/CONTRACT.md section 1: a rule counts only when one paragraph or bullet (one line of the file) carries all of its operative words. Patterns are case-insensitive except tokens wrapped in `(?-i:...)` (`G1`, `DDEV`, `artisan`). The exact patterns are in the test files. Pitfalls go through `pitfall()` (any `laravel-pitfalls` reference with a `Gap:` line, and its `## <stem>` section in `internal-docs/pitfall-sources.md` citing the row), testing notes through `note()` (`references/testing.md`, cited under `## testing`); which reference holds a pitfall is the builder's choice.

## 2. Gate writer (`test_gate_writer_briefs_and_proofs.py`)

Rows 192, 215, 268 (the decisions rows and the slice block may be read when the brief names them, quoted in the hand-back; the caller's brief wins; fixture and stub paths the brief names may be written, on the `Rules` line that says "only under `tests/`"), 199 (an earlier slice's criterion is extended in a new feature-named file with the same AC group), 190 (a final provider pinned from the first slice), 192 (a non-Pest branch: ids in class docstrings, one command per id or file, the formatter or none), 220 (the red line is the criterion's expectation, never an earlier guard), 220 and 237 (passability in a scratch worktree or a `tests/` stub, never by editing `src/` in the checkout; the checkout fallback uses a backup, `cmp` and `git status`), 198 (a forbidden stub: framework-only probes, `Passability:` says uniform and untested past the binding, the caller asks for each test's first own-assertion failure), 216 (a type exists before it is mocked by name, in the `Test design` section), 207 (ids on events with `toBe` on the natural type, never a string cast), 224 (a trailing-newline row on every anchored pattern), 217 (git-behaviour tests build their env from scratch), 242 (per-user state: a temp home per subprocess), 250 (a test reading an earlier commit names the history it needs), 255 (a fixture that runs the secret scan is its own repository), 258 (an agent-behaviour ruling is pinned in the file the agent loads), 262 (a consent or command key from the runner's grammar, refusing what it cannot parse), 214 (a `ddev exec` command with metacharacters is one double-quoted string), 227 (an amendment greps every form of a moved pin, in the `Amendments` section, with the hits on the hand-back), 233 (every removed test name accounted for), 234 (a `## Consolidation ...` section: surviving test, dataset values kept, requirement map and per-file counts, a mutation line for green gap tests), 238 (a merge never widens a `->throws()` substring), 216 and 254 (`ddev exec gitleaks` when the host has none; no 40-hex literal without `# gitleaks:allow`).

## 3. Builder and planner (`test_builder_consolidation_and_proofs.py`)

Builder, in its `Consolidation mode` section: rows 189 (assertion count before and after, a drop under Open), 191 (no merge over a guard no test covers), 194 (duplicates by the config key or input they read; an every/nothing docblock lists its grep; lenient reads merged or raised), 279 (names defined in more than one file, bodies compared; rules restated across agents grepped). In `Revert-to-prove`: rows 247 (never piped into `head`; output to a file; restore in a trap), 222 (named test files, known-red files left out). Anywhere: rows 222 (literal `git cat-file -e <sha>:<path>` lines), 197 (a throwing binding before "unobservable"), 209 (a catch-block fix tests every branch), 203 (doubles extending slice classes in `tests/Support`), 221 (`<test>: double extended with <method>`), 232 (isolation also reads `testbench.yaml` and the PHPUnit bootstrap, not one under `vendor/`). Planner: rows 195 (a consolidation block says whether message text may change), 214 (metacharacter gate commands as one double-quoted string), 262 (consent keys from the runner's grammar).

## 4. Reviewers and review checker (`test_reviewer_reruns_and_release_lens.py`)

Both reviewers: rows 193 (a full-suite gate on an isolated suite is rerun unfiltered, then the project's test script, one at a time), 218 (the brief's explicit gate command wins, rerun as written), 217 (`GIT_OPTIONAL_LOCKS=0` per command, never exported, and gate commands under `env -u GIT_OPTIONAL_LOCKS`; the phrase "export it at the start" is gone), 196 (gate commit order from `git log --reverse`, a G1 breach, red on the commit before), 195 and 196 (the PR body's gate and lock claims checked against git), 207 (README enumerations against class constants; one type for a shared property across events), 229 (container swaps of each public name, a test per documented swap), 238 (a `->throws()` or `toThrow()` substring widened is test weakening), 204 (a reference the brief names that is not installed in `.claude/skills` is reported). Review checker and reviewer: row 225 (internal callers of a concrete class resolve the interface). Deep reviewer: row 208 (learnings as rows ready to paste, appended by the caller).

The new rerun rules sit beside the S9 pins, which stay: "never an unfiltered run" on the allowance line and `claimed, not rerun (command not a narrowed pest run)` (tests/gate/test_reviewer_gate_reruns.py, test_s9_round2.py); the consolidation exception is its own line. `GIT_OPTIONAL_LOCKS=0` stays next to `status`, `diff`, `ls-files` and `log` in one sentence (test_s9_round3.py). tests/Agents/CONTRACT-S9.md section 7 item 3 is amended to "prefixed on each and never exported".

## 5. Pitfalls and testing notes (`test_pitfalls_claims_bindings_and_ci.py`)

Pitfalls: rows 200, 202, 205 (claims and give-backs), 203, 206 (insert-or-ignore width, every unique-key column), 206, 209, 210, 211 (catch blocks inside transactions, the failing connection's level, Connection.php cited), 201, 228, 226 (package singletons, aliases, `toBase()->update()`), 190 (Foundation has no split package), 223 (`composer update --with` for a framework matrix), 239 (`run:` steps under `bash -e`), 241, 244, 245, 253, 260 (security and consent), 264 (a mounted DDEV approot), 274, 275 (resetting a reused copy), 270 (Laravel 13's `PreventRequestForgery`). Testing notes: rows 189, 197, 211, 216, 220, 235 (two notes), 249, 266. Every symbol the new text names passes the symbol check of `scripts/check.sh` (`PreventRequestForgery` is in the pinned index).

## 6. Docs and the gated build (`test_branches_docs_and_gated_build_reset.py`)

Row 186: `docs/profile.md` documents `branches` with the default `develop`, `uat`, `production` and `staging` when named; no shipped Markdown or PHP under `agents/`, `docs/`, `resources/boost/` or `README.md` names `main` as a branch (`dev-main`, `origin/main`, `` `main` ``, `branches: [main]`, `--base main`, "main branch", or `main` within 40 characters after "default branch"). Row 236: `docs/profile.md` says setup-owned workflows take no hand comments and the next run overwrites them. Row 259: `docs/outside-builders.md` says the command runs through `sh -c` and is shell source. Row 271: `docs/evals.md` says a new task mutates its reference solution once per requirement. Row 276: the gated-build skill or its report reference says a failed reset step stops the build as a harness error, not a builder failure.

## 7. Shared agent lists (`test_shared_agent_lists.py`), green by design

Row 280: every agent naming a wiping trait names all four; every "file writes of any kind" line names all ten write forms; every agent with a runner clause names `.ai/skills-profile.json`; the builder and the debugger say "ask or stop". Green on 63fc775 and later; each case went red when one item was removed from one agent (mutation run when the gate was written, files restored and `cmp` clean). The row closes with this gate commit.

## 8. Workflow branches (`tests/Profile/WorkflowBranchesTest.php`, amended `ProfileDefaultBranchTest.php`, `ProfileRound2Test.php`)

Row 186. The workflow's `on.push.branches` is `develop`, `uat`, `production` in that order by default, for an app (DDEV or host) and a package, whatever origin's HEAD and `init.defaultBranch` say; `main` is never written. The profile option `laravel.branches` (name chosen by the gate writer, under `laravel`, so the shared schema stays byte-identical) replaces the list in its order; `staging` is pushed when the profile names it. It is a known key (no `Ignoring unknown profile key`), printed among the settings as `branches: develop, staging, uat, production (profile)` when set, and a change to it plans the workflow again (`--check` exits 1 with the workflow's diff header). Refused with exit 1, `Invalid profile .ai/skills-profile.json: laravel.branches[.<i>]` and no workflow written: a string, an empty list, a branch listed twice, a name with a space, a quote or a trailing newline, a non-string. The amended S7 tests now pin the same default and that a default-branch change alone plans nothing; tests/Profile/CONTRACT.md section 11 item 5 is amended to match.

## 9. Installed skills (`tests/Profile/InstalledSkillsCheckTest.php`)

Row 204. For each pack skill that has a directory under `.claude/skills/`, `claude-skills:setup --check` compares it file for file with the package's own `resources/boost/skills/<name>/` (Boost copies Markdown byte for byte, `Laravel\Boost\Install\SkillWriter::copyFile`). A stale or missing file makes `--check` exit non-zero and prints the file's path (`.claude/skills/<name>/<path>`) and `boost:update` in the project's runner form (row 282): `php artisan boost:update` (host app), `ddev artisan boost:update` (DDEV app), `ddev exec php vendor/bin/testbench boost:update` (DDEV package). An equal copy keeps `No changes` and exit 0; a pack skill with no directory there is not checked. `--yes` never writes into `.claude/skills` (R4) and still prints the stale path, never as a planned diff. Two cases are green by design (an equal copy, an uninstalled skill); each has a red partner.

## 10. Runner quoting (`tests/Profile/RunnerQuotingTest.php`)

Row 214. The DDEV runner guideline (`.ai/guidelines/claude-skills-runner.md`, app and package) has exactly one line that names shell metacharacters (or a pipe) and a double-quoted string, with the example `ddev exec "vendor/bin/pest --filter='A|B'"`.

## 11. Amendments, green by design

- `tests/gate/test_s9d1_tools.py` (row 212): the skills.sh test compares the install from `git archive HEAD` with the skills and references in HEAD (`git ls-tree`), not the working tree, so an uncommitted new skill no longer reads red.
- `tests/gate/test_s9b_ddev.py` (row 281): the fixture builder retries `composer update` once on a download error (`curl error <n>`, `Failed to download`, `could not be downloaded`) and labels a second failure an environment error.

## 12. Findings of the pass (`test_stores_sessions_naming_and_audits.py`)

Row 282: `README.md` has a `## Upgrading` section naming `composer update`, `claude-skills:setup`, `boost:update` (after `composer update`) and `--check`. The guideline half of row 282 (an advisory when Boost's composed `CLAUDE.md` lacks the pack's current guideline) is not gated (see the triage). Row 284: a pitfall line says a package using `Illuminate\Foundation` requires `laravel/framework`, with split components (`illuminate/*`) only for Foundation-free packages, and the verdicts skill says the same; the S9d-2 pin "every `illuminate/*` component it touches in `require`" (test_package_authoring.py, row 36) stays true. Row 285: inside the core guideline's `@if ($houseStyle)` block, the naming rules apply to new names and a name a spec fixes or a release ships is renamed only through the spec. Rows 286 (a number read back from a cache store may be a string; never `is_int`; counter tests on every allowed store), 287 (select-then-update is not race-free alone, insert first and burn lower ids; consume the newest, the older is refused), 288 (every `Login` listener uses `viaRemember() && getUser() === $event->user`), 289 (`password.confirm` is not guard-scoped, `password_confirmed_at`; remember me needs a string `getAuthPassword()`). Testing notes: rows 290 (a racer reports `late` in its `RESULT:` line), 291 (whole sub-arrays before registration; nested defaults equal the code constants), 292 (no slice or round id in string literals; a rename updates every citation in `src/` and docs), 293 (feature naming replaces Boost's `{ClassName}Test.php` rule). Both reviewers, row 294: an audit mode (empty tree as base, split by area, no gate or lock lines) and an isolation check of a flushed Redis database's index and host.

## 13. Hand-edited services (`tests/Profile/WorkflowServiceHintTest.php`)

Row 283. When `--check` finds the setup's workflow edited by hand and the edit holds a service from `ProfileValidator::CI_SERVICES` (today `redis`) that the profile does not list, it prints `set laravel.ci_services: ["redis"] in .ai/skills-profile.json to keep it` (the row's own wording) beside `edited by hand`. A hand-edited service with no image in the setup (`memcached`) gets no hint, and a profile that lists the service gets none (`--check` exit 0).

## 14. Constraints for the builder

- Budgets: the builder agent is at 41.5 KB of 48 KB with its preload, so its new rules are terse; the checker stays at most 16 KB with its preload.
- tests/gate/test_s9c_gate_writer.py `test_the_secret_scan_runs_on_the_gate_files_before_the_commit` takes the first gate-writer line with `gitleaks` or "secret scan" and "before ... commit" and requires "plain words" or "key-like" on it: put the `ddev exec gitleaks` rule in that existing line, or word any new line so it does not match first.
- The gate writer's existing "never open `plan.md`" line stays (test_s9c_gate_writer.py); the slice-block allowance is an exception beside it.
- The pitfall source lines go in `internal-docs/pitfall-sources.md` under the reference's `## <stem>` section (local checkout only).
- `README.md` already pins `dev-develop`; the pack's own CI already pushes on `develop`, `uat`, `production`.
