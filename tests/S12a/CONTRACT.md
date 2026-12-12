# Gate contract: a package's first install (pack side)

Slice S12a of the laravel-layer spec, pack side: the misses a package's first install logged as rows 304 to 309 of the git-ignored `internal-docs/skills-gaps.md`. No new requirement: the rows are field findings against R4 and R8 (the setup and its docs) and R11 (the CI workflow). The rulings below are the orchestrator's, pending the owner.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes each row in `skills-gaps.md` with the commit that fixed it.

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_first_install_docs.py'
ddev exec vendor/bin/pest tests/Profile/FirstInstallSetupTest.php tests/Profile/CiComposerAuthTest.php tests/Profile/S9bRound3Test.php
sh scripts/check.sh
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
ddev exec vendor/bin/pest
```

## 1. How content is read

As in tests/SkillContent/CONTRACT.md section 1: a rule counts only when one paragraph, bullet or fenced-block line (one line of the file) carries all of its operative words. The install blocks are the fenced `sh` blocks of README.md's `### An app` and `### A Testbench package` sections that run `claude-skills:setup`: the app's DDEV block (its lines start with `ddev `), the app's host block, and the package block. The exact patterns are in `tests/gate/test_first_install_docs.py`.

## 2. Row 304: the require works before the first tag (`RequireBeforeTheFirstTag`)

1. Every `composer require --dev michtio/laravel-claude-skills` in README.md and in every `docs/**/*.md` (quotes around the name allowed) carries the constraint `:dev-develop`, so it resolves while no stable version exists ("Could not find a version ... matching your minimum-stability (stable)" otherwise). At least one such line must exist. When `git tag --list` in this repository lists a tag, the check passes on any constraint: it pins the time before the first tag. Today README.md:30 (the "After the first release" sentence, which names the plain command), README.md:47, :57, :71 and docs/profile.md:13, :17 fail it. The builder rewords line 30 so it no longer gives the plain command as a line to run (or gives it with `:dev-develop`).
2. `### Requiring the unreleased pack` keeps its JSON block with `"dev-develop"` and gives the command beside it: a line holding `composer require --dev "michtio/laravel-claude-skills:dev-develop"` (quotes optional, a `ddev ` prefix allowed). The row also suggests `composer config repositories.laravel-claude-skills vcs https://github.com/michtio/laravel-claude-skills`; the ruling does not ask for it, so it is not pinned.

## 3. Row 306 (docs): the profile first, `ddev restart` after the first setup (`ProfileFirstAndDdevRestart`)

1. Each of the three install blocks has a line naming `.ai/skills-profile.json` before its first `claude-skills:setup` line (any line, for example `mkdir -p .ai && ${EDITOR:-vi} .ai/skills-profile.json  # optional, docs/profile.md`).
2. The app's DDEV block and the package block each have a line with `ddev restart` after the first `claude-skills:setup` line and before the `claude-skills:setup --check` line. The host block is not asked for one.

Constraint: no line of an install block may start with `#`. The locked docs gates `tests/gate/test_s9b_docs.py` and `tests/gate/test_s9d1_docs.py` split README.md into sections with `^(#{1,6})\s+`, fenced blocks included, so a shell comment line such as `# optional: write .ai/skills-profile.json first` ends the `### An app` or `### A Testbench package` section early: in the mutation it turned `test_app_section_runs_setup_then_boost_install_then_setup_again`, `test_package_section_runs_the_same_order_through_testbench` and `test_package_section_documents_enforce_tests` red. A trailing comment after a command is fine.

Constraint: `tests/gate/test_s9b_docs.py` `in_order` takes the first `claude-skills:setup` in each section before the first `boost:install`; a profile line that names `claude-skills:setup` must not sit after `boost:install`.

## 4. Row 307 (docs): the doubled workbench import (`DoubledWorkbenchImport`)

README.md's `### A Testbench package` section has one line naming the doubled import `Workbench\Workbench\` and the import it should be, `Workbench\Database\...` (for example a `sed` line or a sentence after `pint workbench`).

The mechanism, orchestra/workbench v11.3.0 (vendor): `DevToolCommand` copies the stubs and runs `StubRegistrar::replaceInFile()` on `workbench/app/Models/User.php` and `workbench/database/seeders/DatabaseSeeder.php` (`src/Console/DevToolCommand.php:136`, `:154`), which applies `Actions/ReplaceNamespaces`: `Filesystem::replaceInFile()` with an ordered key list (`src/Actions/ReplaceNamespaces.php:37-62`). `'Workbench\Database\Factories'` maps to itself first, then `'Database\Factories\UserFactory' => 'Workbench\Database\Factories\UserFactory'` matches again inside the already qualified name, giving `Workbench\Workbench\Database\Factories\UserFactory`.

## 5. Row 308: a dependency's env in testbench.yaml (`DependencyEnvInTestbenchYaml`)

One line, in `resources/boost/skills/laravel-pitfalls/references/package-authoring.md` or else in README.md's `### A Testbench package` section, with: `testbench.yaml`, `env:`, `dependency` (or `dependencies`), `boot`, and `own config` (keys the dependency's own config reads; contrast row 303, whose framework keys need the process env). When the line is in the pitfall reference, the reference keeps its Gap line and `internal-docs/pitfall-sources.md` `## package-authoring` cites `skills-gaps row 308` (checked where `internal-docs/` exists). The README line needs neither.

## 6. Row 309 (docs): the credential (`CiComposerAuthDocs`)

1. docs/profile.md's Laravel options table has a row starting `` | `ci_composer_auth` ``, whose third cell (the default) is exactly `` `false` ``, and that names `COMPOSER_AUTH`. The row must sit inside the table (after the `branches` row, before the blank line that ends the table).
2. One line of docs/profile.md names `COMPOSER_AUTH`, the word `secret`, and the JSON shape: `{"github-oauth": {` or `{"http-basic": {` (Composer reads `COMPOSER_AUTH` as a JSON object holding `http-basic`, `github-oauth`, `bitbucket-oauth` and like objects, https://getcomposer.org/doc/03-cli.md#composer-auth). For a private GitHub VCS dependency that is `{"github-oauth": {"github.com": "<token>"}}` with a fine-grained token that has contents: read on the private repositories (the row's suggestion; not pinned).

## 7. Row 305: no TTY and no `--yes` (`tests/Profile/FirstInstallSetupTest.php`, section 1)

The case is the field one: the setup runs through Testbench in a child process (`PHP_BINARY vendor/bin/testbench claude-skills:setup --path=<temp copy of tests/Fixtures/app>`, from this repo's root, only `PATH` and `HOME`, stdin `/dev/null`, stderr into stdout).

1. With a plan to apply and neither `--yes` nor `--check`: exit code 2, nothing written (the project snapshot is unchanged), and exactly one printed line holding `TTY` (a word, case-sensitive) and `--yes`. Today: exit 0 and `Nothing written. Pass --yes to apply without a prompt.` (no `TTY`).
2. Green by design (they keep existing behaviour): with `--yes` it applies, exit 0, no `TTY` line; with `--check` exit 1, no `TTY` line, nothing written; on a set-up project with nothing to apply, exit 0, `No changes.`, no `TTY` line. The ruling names a run that "writes nothing"; the gate reads it as a run that had changes to apply, so an empty plan keeps exit 0.

How it is printed today: Symfony's `QuestionHelper::ask()` reads stdin, gets EOF, catches `MissingInputException`, sets the input non-interactive and returns the default answer (no) (`vendor/symfony/console/Helper/QuestionHelper.php:64-87`); `SetupCommand::handle()` then reads `isInteractive()` false. Symfony 7/8 `Application::configureIO()` no longer marks a non-TTY stdin as non-interactive (`Application.php:1031-1033` only for `-n` or a negative `SHELL_VERBOSITY`). The prompt leaves ` > ` in front of the next line printed, so the test drops a leading ` > ` before reading a line.

Constraint: the declined-confirmation tests run through Laravel's `PendingCommand` with `expectsConfirmation(..., 'no')` and assert exit 0 (`tests/Setup/SetupCommandTest.php:150`, `SetupIsolationTest.php:441` and others, `ProfileStepsTest.php:57`). Their stdin is not a TTY either, but the mocked prompt answers and the input stays interactive. So the exit 2 must follow from the prompt finding no answer (the input non-interactive after the confirm, or `-n`), never from a `stream_isatty(STDIN)` check before asking, which would turn those tests red.

## 8. Row 306: the `ddev restart` line (section 2 of the same file)

A printed line is an output line that does not start with `+`, `-`, `@` or a space (the gitleaks Dockerfile and the gitleaks-check script both say `ddev restart` in their own text, which the plan prints as diff lines).

1. A first `--yes` run on DDEV that writes the DDEV files (an app; a package with `laravel.test_database: ddev`) prints exactly one line with `ddev restart`.
2. A `--yes` rerun on a set-up DDEV package that writes only one of them (the gitleaks Dockerfile `.ddev/web-build/Dockerfile.gitleaks`, or the test database hook `.ddev/config.claude-skills.yaml`, the other one deleted beforehand) prints exactly one.
3. None (green by design today, and kept): a host app's first run; a DDEV rerun with nothing to apply; a DDEV rerun that writes only the runner guideline; a `--check` run (it writes nothing).

A deleted DDEV file (a plan that removes the hook) is not pinned either way.

## 9. Row 307: `--check` reports the doubled workbench import (section 3 of the same file)

The gate writer chose the `--check` report (the ruling's preference): it gates cleanly against a fixture of the generated workbench. The fixture is written by the test: `workbench/app/Models/User.php` and `workbench/database/seeders/DatabaseSeeder.php` as `workbench:install --basic --devtool` writes them, each with `use Workbench\Workbench\Database\Factories\UserFactory;`.

1. In a set-up host package with the doubled import, `--check` prints, for each of the two files, exactly one line naming its path relative to the root (`workbench/app/Models/User.php`, `workbench/database/seeders/DatabaseSeeder.php`) and holding `Workbench\Workbench\`; plans no file change; and exits 1 (a finding fails `--check`, like a stale installed skill or an empty boost namespace).
2. The same files with the corrected import `Workbench\Database\Factories`: no line with `Workbench\Workbench\`, `No changes.`, exit 0 (green by design).

What `--yes` does with the finding, and doubled imports outside `workbench/`, are not pinned.

## 10. Row 309: `laravel.ci_composer_auth` (`tests/Profile/CiComposerAuthTest.php`)

The key is `ci_composer_auth` under `laravel` (the shared schema stays byte-identical: `laravel` is a free object there).

1. With `ci` and `ci_composer_auth` true, the setup-owned workflow's one step whose `run` starts with `composer install` has `env.COMPOSER_AUTH` exactly `${{ secrets.COMPOSER_AUTH }}`; the job's `env` and every other step have no `COMPOSER_AUTH` (an app and a package).
2. With the key false or left out, the workflow holds no `COMPOSER_AUTH` at all (green by design today).
3. After an applied run with the key on, `--check` exits 0 with `No changes.` (the setup owns the env line, so it is no hand edit).
4. Turning the key on after an applied run without it: `--check` exits 1, the plan shows the workflow's diff header, the output names `COMPOSER_AUTH`, and nothing says `edited by hand`.
5. A known option: no `Ignoring unknown profile key: laravel.ci_composer_auth`; printed among the options as `ci_composer_auth: true (profile)` when set and `ci_composer_auth: false (default)` when left out.
6. Not a boolean (`"COMPOSER_AUTH"`, `"true"`, `1`, `null`, `[]`): exit 1, `Invalid profile .ai/skills-profile.json: laravel.ci_composer_auth`, nothing written.
7. `Profile::effective()` ends with `ci_composer_auth`, `false` when left out and `true` when set.

Amended (the key joins `effective()` as the last optional key): `tests/Profile/S9bRound3Test.php`, section 3. The printed-order list and the `effective()` key list end with `ci_composer_auth`; "every key, scrambled" sets it; the branches test, renamed "returns the profile's branches through Profile::effective, last before ci_composer_auth, in their order", asserts the last two keys are `branches`, `ci_composer_auth`. tests/S9b/CONTRACT.md section 13 item 3 records the order. Grep of every form of the key-set pin (`effective`, `'ci_services', 'branches'`, `OPTIONAL_DEFAULTS`, `LARAVEL_DEFAULTS`, `array_key_last`, `(default)`) over `tests/`: S9bRound3Test.php lines 179, 187, 197, 202 and 208 (amended); `tests/Profile/S9bOutputTest.php:35-40` and `CiServicesValidationTest.php:60` pin single keys' lines (unchanged); `WorkflowBranchesTest.php:93` pins the `branches` line (unchanged). In `src/` (the builder's): the `Profile::laravel()` and `effective()` docblocks and `ProfileValidator::unknownLaravelKeys()` ("the nine options") name the key set; `docs/profile.md:23` lists printed options by example only.

## 11. Proofs

- Red on develop (9a1b554): the eight Python cases fail on their missing line or constraint (11 failures with sub-tests). In FirstInstallSetupTest, six cases fail on their first, new-content assertion (`actual size 0 matches expected size 1`: no `TTY` line, no `ddev restart` line in four cases, no workbench line); eight pass by design (sections 7.2, 8.3, 9.2). In CiComposerAuthTest, 13 fail (`null is identical to '${{ secrets.COMPOSER_AUTH }}'`, no `ci_composer_auth` line, no `Invalid profile ...` line, last key `branches`) and two pass by design (10.2). In S9bRound3Test, the six amended cases fail on the key list without `ci_composer_auth`.
- Passable: with backed-up copies of `src/Console/SetupCommand.php`, `src/Profile/ProfileValidator.php`, `src/Setup/Planners/WorkflowPlanner.php`, `README.md` and `docs/profile.md`, a mutation (exit 2 and a `No TTY found ... rerun with --yes` line when the input is non-interactive after the confirm; a `Run ddev restart once` line after `Applied:` when the written paths include either DDEV file; a `--check` scan of `workbench/**/*.php` for `^use Workbench\\Workbench\\` that warns per file and fails `--check`; `ci_composer_auth => false` last in `OPTIONAL_DEFAULTS` with a boolean check; the workflow's install step env; the README and docs lines) turned every new and amended case green, and the whole Pest suite passed (789 tests) with it. The whole unittest suite under it failed only the three section-split cases of section 3's constraint (the mutation's first README used `# ` comment lines); with the profile line as a command those three and this slice's eight cases pass. Files restored, each `cmp` clean, `git status` showing only the gate files.
