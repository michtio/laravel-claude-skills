# Gate contract: the setup merges into a project's files and never replaces them

Slice S12r of the laravel-layer spec. Requirements R9 (amended 2026-12-01), R86, R87 and R88 with AC189 to AC193 (PRD, decisions log 2026-12-01, field finding from a first Inertia and Vue build: the setup replaced a project's own secret-scanning rules, gate script, commit hook and test database pin). Approved by Michael on 2026-12-01.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files or the amended tests below, or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer.

Run, from the repo root:

```
ddev exec vendor/bin/pest --group=AC189 --group=AC190 --group=AC191 --group=AC192 --group=AC193
ddev exec vendor/bin/pest tests/Setup tests/Profile
ddev exec vendor/bin/pest
```

Several groups are one `--group=` flag each (a comma list reads as one group name). The gate lists 22 tests with `--list-tests`; three of them are green by design today (section 6). The project has no formatter (no Pint in `composer.json` or `vendor/bin`), so no format check applies.

## 1. Criteria and their tests

Fixtures are `tests/Support/OwnProjectFiles.php` (the project's four own files, the run helper and the diff-free report lines). The project is the `app` fixture with composer name `example/storefront` (the setup's own test database would be `storefront_test`), a `.env` naming the development database `storefront`, laravel/pint and pestphp/pest required (the setup's steps are `@php artisan config:clear --ansi`, `pint --test`, `pest`, `bash .githooks/gitleaks-check`), and the four own files named in AC189.

| AC | Req | File and test | Red reason today |
|---|---|---|---|
| AC189 | R9, R86 | `SetupKeepsProjectFilesTest`: keeps a project's own .gitleaks.toml byte for byte | `--yes` rewrites it to the setup's config (strings differ) |
| AC189 | R9, R86 | same file: keeps a project's own commit hook byte for byte and still executable | `--yes` rewrites the hook (strings differ) |
| AC189 | R9, R86 | same file: keeps every step of a project's own scripts.test in its order and adds only the missing gate step | `scripts.test` is replaced by the setup's four steps, the five extra steps are gone (arrays differ) |
| AC189 | R9, R86 | same file: keeps the test database a project's own PHPUnit file pins, in its env and its server twin | DB_DATABASE becomes `storefront_test` in both elements (arrays differ) |
| AC190 | R86 | `SetupCheckStricterFilesTest`: passes --check for stricter project versions of the four files | after one `--yes` the project's `.gitleaks.toml` is already the setup's (strings differ) |
| AC190 | R86 | same file: passes --check after the setup has added the one gate step a project's scripts.test lacked | after one `--yes` the project's hook is already the setup's (strings differ) |
| AC190 | R86 | same file: fails --check naming the commit hook when the project's hook accepts a message that is not a Conventional Commit | the permissive hook was replaced by the setup's during the first `--yes` (strings differ) |
| AC190 | R86 | same file: passes --check for the commit hook the setup wrote itself, although it accepts fixed stuff | green by design (section 6) |
| AC191 | R86 | `SetupDevelopmentDatabasePinTest`: reports a test database pin that names the development database and leaves the file alone without a yes (two rows: `--check`, no answer with `--no-interaction`) | no line outside the diff names DB_DATABASE and `storefront` (`Expecting [] not to be Array`) |
| AC191 | R86 | same file: changes a pin that names the development database after a yes at the prompt, and only that pin | green by design (section 6) |
| AC191 | R86 | same file: reports nothing about a test database pin that differs from the development database | green by design (section 6) |
| AC192 | R87 | `SetupYesNeverReplacesTest`: leaves a file it would replace unchanged under --yes and reports it (two rows: `.githooks/gitleaks-check` and `.github/workflows/claude-skills-gate.yml`, each edited by the project after the setup wrote it) | `--yes` replaces the file (strings differ) |
| AC192 | R87 | same file: leaves a file of the project's own that it has no record of writing, and still creates the files that are missing | `--yes` replaces the project's `.githooks/gitleaks-check` (strings differ) |
| AC192 | R87 | same file: replaces a file under --yes when its path is named with --replace (the same two rows) | `The "--replace" option does not exist.` |
| AC192 | R87 | same file: replaces only the paths named with --replace | `The "--replace" option does not exist.` |
| AC192 | R87 | same file: replaces every path named when --replace is given more than once | `The "--replace" option does not exist.` |
| AC193 | R88 | `ReadmeInstallPluginFirstTest`: says in the first paragraph of the Install section that the agents ship only as a Claude Code plugin | the first paragraph is "The order matters, and it differs a little per project kind..." (no `agents`, `only` or `Claude Code plugin`) |
| AC193 | R88 | same file: gives both /plugin commands in the first paragraph of the Install section | the paragraph holds neither command |
| AC193 | R88 | same file: puts the plugin commands before every Composer and Boost step of the Install section | the section names `composer config` and `boost:install` before the plugin commands (`false is true`) |

## 2. What AC189 pins (`SetupKeepsProjectFilesTest.php`)

Each test runs `claude-skills:setup --yes` once on a project that has its own `.gitleaks.toml` (gitleaks' defaults plus two rules of its own, `storefront-internal-token` and `storefront-tax-id`, and an allowlist), its own `.githooks/commit-msg` (rejects a first line that is not a Conventional Commit, executable), its own `composer.json` with `scripts.test` of eight steps (the setup's first three present steps `@php artisan config:clear --ansi`, `pint --test`, `pest` and the five extra steps `composer validate --strict`, `npm run lint`, `npm run typecheck`, `npm run test`, `composer audit`, with no secret scan step), and its own `phpunit.xml` (the setup's forced pins, DB_CONNECTION `mysql`, DB_DATABASE `app_test` in an `<env>` and a `<server>` twin, one unrelated `APP_NAME` env). Exit code 0 each time.

1. `.gitleaks.toml` and the commit hook are identical byte for byte afterwards; the hook is still executable and still rejects a first line that is not conventional and accepts `fix: handle an empty cart`.
2. `scripts.test`: the five extra steps survive in their order, the project's eight steps stay a subsequence in their order, the one added step is `bash .githooks/gitleaks-check` (the only difference against the original), and the setup's four steps are present in the setup's order. Every original line of `composer.json` is still there (a trailing comma is not a change). Where the added step goes is not pinned: after the setup step before it is the natural place.
3. PHPUnit: the DB_DATABASE `<env>` and `<server>` twin both hold `app_test`, and every original line is still there.

## 3. What AC190 pins (`SetupCheckStricterFilesTest.php`)

The project's files are written, `--yes` runs once (so every other file the setup owns is in place), then `--check` runs. Its only open questions are the four project files.

1. Stricter versions with all four setup steps present: the four files are still the project's own after the first run, `--check` exits 0 and prints `No changes`.
2. The same with the secret scan step missing: the first `--yes` adds it, then `--check` exits 0 with `No changes`; the extra steps are still there and the setup's steps are in order.
3. A hook that accepts everything (`exit 0`, so `fixed stuff` passes): kept by the `--yes` run, never rewritten; `--check` exits 1 and the output names `.githooks/commit-msg`.
4. Paired with 3, green today: the hook the setup wrote itself also accepts `fixed stuff`, and `--check` still exits 0 with `No changes`. Only a hook that differs from the setup's own is judged on what it accepts.

## 4. What AC191 pins (`SetupDevelopmentDatabasePinTest.php`)

The project's PHPUnit file pins DB_DATABASE to `storefront`, the name `.env` gives the development database.

1. Without a yes (`--check`, exit 1; no answer, `--no-interaction`, exit 2) the output carries a report line, outside any diff, that names `DB_DATABASE` and `storefront`, and `phpunit.xml` is unchanged. The wording is the builder's; a diff is not a report (the helper drops every line from a `--- a/` header to the next empty line before it looks).
2. With a `no` at the prompt nothing changes; with a `yes` at the prompt (`Apply these changes?`, the one confirmation of the plan, not a second question) the DB_DATABASE `<env>` and `<server>` twin become `storefront_test`, and an unrelated env (`APP_NAME`) is untouched.
3. A pin that differs from the development database (`app_test`) gets no such report line.

What `--yes` does with a pin that names the development database is not pinned (section 7).

## 5. What AC192 pins (`SetupYesNeverReplacesTest.php`)

"A file the setup would replace" is a file that exists, that the setup would rewrite as a whole (its content differs from what the setup writes), and that is not one of the merged files of R86. Two kinds are gated: a file the setup wrote and the project then edited (`.githooks/gitleaks-check` and the workflow with CI on, each with a note appended), and a file of the project's own that the setup has no record of writing (a `.githooks/gitleaks-check` of its own).

1. `--yes`: the file is byte-identical afterwards and its path appears in the output, and the output has no `Updated <path>` line. The run's exit code is not pinned.
2. The same `--yes` run still creates the files that are missing (`.githooks/commit-msg`, `.gitleaks.toml`): only replacement is held back.
3. `--yes --replace=<path>` writes the setup's content again (exit 0, `Updated <path>`).
4. With two edited files, `--replace=<one path>` replaces that one and leaves the other; a second run naming the other replaces it too.
5. `--replace` is repeatable: `--replace=<a> --replace=<b>` replaces both. The gate passes the options as a command line (`claude-skills:setup --path=... --yes --replace=...`), and the amended locked tests pass `'--replace' => ['<path>']` as an array, so the option is `{--replace=*}`.

## 6. What AC193 pins (`ReadmeInstallPluginFirstTest.php`), and the green-by-design tests

The Install section is the text after `## Install` up to the next level-2 heading. Its first paragraph is the first block up to a blank line; a fenced code block that opens inside that block or directly after it belongs to it. It must match `agents`, `only` and `Claude Code plugin` (case-insensitive), contain `/plugin marketplace add michtio/laravel-claude-skills` and `/plugin install laravel-claude-skills@laravel-claude-skills`, and the marketplace command comes before the install command, both before the first mention of `composer require`, `composer config`, `boost:install` and `claude-skills:setup` in the section. The README's later "After the install" block may keep its copy of the commands.

Green by design, with the mutation that turns each red (proved in the probe, section 9):

- AC190 "passes --check for the commit hook the setup wrote itself": the setup's own hook still passes `--check` (today's behavior and AC "No changes" idempotence). Mutation: judge every existing hook on what it accepts, the setup's own included (drop the exemption for a hook equal to `GitFiles::commitMsg()`).
- AC191 "changes a pin ... after a yes": the report-and-confirm path for a pin equal to the development database. Mutation: keep that pin like any other own pin (drop the `own !== development database` condition).
- AC191 "reports nothing about a pin that differs": the report is not unconditional. Mutation: report whenever a pin exists.

## 7. Constraints and open points for the builder

Names this gate locks (the plan fixes none of them): the option `--replace=*` (repeatable, array-valued under `Artisan::call`); the helper class `Michtio\LaravelClaudeSkills\Tests\Support\OwnProjectFiles`. Reports have no pinned wording: AC190 needs the hook path in the output, AC191 needs one non-diff line with `DB_DATABASE` and the development database name, AC192 needs the path.

1. A merge is not a replacement. Merged files (R86: the `scripts.test` steps, the PHPUnit pins) change under `--yes` (AC189 adds the missing step with `--yes`); the plan must not call them hand edits that `--yes` then holds back. The setup's own earlier written files and its other whole-file writes (the workflow, `.githooks/gitleaks-check`, `phpstan.neon`, `.mcp.json` entries, the runner guideline) are what R87 holds back when they differ from the setup's content and the project owns the difference.
2. The state file records what the setup wrote. A kept project file must not turn the next run into "edited by hand" or a pending change (AC190 expects `No changes` after the first `--yes`).
3. `.githooks/commit-msg` and `.gitleaks.toml`: an existing file is kept at any content, the setup's own earlier version included. The existing locked tests that rewrote a hand-edited copy are amended (section 8).
4. A PHPUnit file that still holds Laravel's stock sqlite `:memory:` pair, unforced, is not "a test database pin of its own": it is still replaced, as `tests/Setup/SetupIsolationRound2Test.php` and `SetupIsolationTest.php` pin today. A pin the profile moves (`laravel.test_database: ddev`) is the person's instruction and still applies (`tests/Profile/S9d1OutputTest.php`).
5. The DDEV post-start hook (`DdevDatabasePlanner`) creates `<slug>_test`. A project that keeps its own pin (`app_test`) on DDEV would get no such database unless the hook follows the kept name. The criteria do not say; the gate does not pin it (host runner only). Decide it, or raise it.
6. Exit codes: a `--yes` run that leaves a file, and a `--check` for a hook that accepts a non-conventional message (exit 1 with `No changes`, AC190) are the only new ones; the first is not pinned.
7. Locked tests that assert on the files this slice touches: `tests/Setup/SetupIsolationTest.php` (scripts.test, hooks, gitleaks config, PHPUnit pins), `SetupIsolationRound2Test.php` and `SetupIsolationRound3Test.php` (hook behavior, stock PHPUnit file, gitleaks paths), `SetupReviewFixesTest.php` (recheck before write, `.mcp.json` entry merge), `tests/Profile/S9bTest*.php` (pins, `test_pins`, `test_database`), `S9d1OutputTest.php`, `S9d1GitleaksTest.php`, `SecretScanTest.php`, `ProfileRound3Test.php`, `ProfilePhpstanOwnershipTest.php`, `WorkflowServiceHintTest.php`, `BoostCommandsInTestbenchTest.php`, `EarlierPackageMcpEntryTest.php`. The probe (section 9) shows the amended ones in section 8 and no other failure; tests that keep a hand-edited file under a prompt `yes` (interactive) still replace it: R87 is about `--yes`.

Not tested, and why:

1. AC189 "reports any missing rule ids": the setup's own `.gitleaks.toml` declares no rule of its own (it extends gitleaks' defaults and allowlists two paths), so there is no setup rule id a project file can lack and nothing to report. A question for the spec: which ids does the setup mean (the defaults it extends)? The rest of AC189 is gated.
2. R88's second sentence (the plugin those commands install matches the released pack, the marketplace serving the default branch) has no criterion: a release step, not a test.
3. AC191 under `--yes`: a pin equal to the development database with `--yes` is not stated (R87 says `--yes` replaces no file; the pin is an edit, R86 says "changed only on a yes"). Not pinned; ask.
4. AC190 "a hook that rejects a non-conventional message" is judged by running the hook on `fixed stuff`; the gate's strict hook is a shell hook. A hook in another language is the builder's to run.
5. The Python gates that run the setup in a DDEV container from the checkout (`tests/gate/test_s6a.py`, `test_s6b.py`, `test_s9b_ddev.py`) run it on fresh fixtures, where nothing exists to keep; they were not runnable in the scratch probe (section 9), so they are unproven for this slice.

## 8. Existing locked tests amended in place

Each is a separate `test(gate): S12r <path>` commit with the reason in its body. Only asserting lines and the description of a changed test change; intent stays.

| File | Test (before, after) | Why it pinned replacement | Change |
|---|---|---|---|
| `tests/Setup/SetupIsolationTest.php` | "keeps other content a person added to phpunit.xml when setup changes a pin" | a composer rename moved the setup's own `app_test` pin to `renamed_test`; R86 keeps an existing test database name, and a recorded pin is the project's own | the pin change is driven by the profile (`test_pins` CACHE_STORE `file`); the person-added `MY_FLAG` assertion is unchanged |
| same | "treats a different existing scripts.test as a hand edit: diff, ask, keep on no" becomes "shows the steps it would add to a different existing scripts.test as a diff, asks, keeps it on no" | a different `scripts.test` was a replacement flagged "edited by hand" | the `edited by hand: composer.json` expectation is removed (a merge is not a hand edit); diff headers and the confirmation stay |
| same | "replaces a hand-edited scripts.test only after a yes" becomes "adds its steps to an existing scripts.test only after a yes, keeping the project's own step" | `scripts.test` `phpunit` was replaced by the three setup steps | expects `phpunit` kept and exactly the three setup steps added |
| same | "shows a diff for a hand-edited hook, asks, and keeps the edit on no", rows `.githooks/commit-msg` and `.gitleaks.toml` | a hand-edited hook or gitleaks config got a diff and a prompt to replace it | the dataset keeps the `.githooks/gitleaks-check` row; a new test "keeps a hand-edited commit hook or gitleaks config as it is, even with --yes" takes the two other rows (file unchanged after `--yes`) |
| `tests/Setup/SetupReviewFixesTest.php` | "refuses to write a file that changed since the plan was built" | `--yes` replaced a hand-edited runner guideline, then refused on the race | `--yes` adds `--replace` for the guideline, so the write (and its recheck) still happens |
| same | "keeps extra keys of the laravel-boost entry and only rewrites command and args" | `--yes` rewrote the Boost-default entry that carries extra keys | `--yes` adds `--replace` for `.mcp.json` |
| `tests/Profile/ProfileRound3Test.php` | "replaces the rewritten phpstan.neon only after the confirmation, and not when declined" | `--yes` replaced a hand-edited `phpstan.neon` | `--yes` adds `--replace` for `phpstan.neon` |

Amendments with `--replace` are red until the option exists (`The "--replace" option does not exist.`); the others are red or green as listed in the hand-back.

## 9. Proofs

Passability: a throwaway implementation in a git-ignored copy of the repo (`internal-docs/s12r-probe/`, own `vendor/`, never committed, removed before the commit) made every gate test and every amended test pass, and left the rest of the Pest suite green (the 12 skips of the copy are tests that need `internal-docs/` or git history, absent in a copy). The throwaway: `StaticFilePlanner` with a keep-existing flag for the hook and the gitleaks config, `ComposerScriptPlanner::merge()` (project steps kept, the missing setup step inserted after the setup step before it), the PHPUnit planner keeping an own `DB_CONNECTION` and `DB_DATABASE` pair unless it is the stock `:memory:`, the development database, or `test_database: ddev`, a `--replace=*` option that lets `--yes` leave every change the plan marks edited by hand, a `--check` finding for a hook that accepts `fixed stuff`, and a README paragraph. The three mutations of section 6 each turned exactly their test red.
