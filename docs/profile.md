# The project profile

`claude-skills:setup` reads an optional profile, `.ai/skills-profile.json`, committed in your repository. The profile chooses the setup's options, adds extra setup steps, overrides package verdicts and names outside builders. It can be written by hand or by a team tool: the setup only reads it and never reformats or deletes it. The one key it writes is `laravel.pack_learnings`, and only when you pass `--pack-learnings` (see [Pack learnings](#pack-learnings)). The `laravel-project-setup` skill also records `laravel.auto_update_asked` once it has asked about auto-update (see [Auto-update question](#auto-update-question)).

With no profile, the setup uses the documented defaults below and says so on every run.

## Install and run

The full install order per project kind (the setup, `boost:install`, the setup again), requiring the unreleased pack and the agents plugin are in the [README](../README.md#install).

```sh
# DDEV
ddev composer require --dev "michtio/laravel-claude-skills:dev-develop"
ddev artisan claude-skills:setup

# Host
composer require --dev "michtio/laravel-claude-skills:dev-develop"
php artisan claude-skills:setup
```

In a Testbench package, run `vendor/bin/testbench claude-skills:setup` (or `ddev exec vendor/bin/testbench claude-skills:setup`).

Every run first prints what it detected, then every effective option with its source, `(profile)` or `(default)`, for example `  runner: ddev (profile)`, `  test_pins: none (default)`, `  ci_services: none (default)` and `  branches: develop, uat, production (default)`, and the two Claude Code commands that install the agents (until `.claude/settings.json` enables the plugin). The setup then prints every change as a diff, every command it will run, and asks once. Options:

- `--check`: exit 1 when anything would change (a file, a command, a pending extra step) or an installed pack skill is stale, and in a Testbench package when Boost registers no commands (one line says so; a list the setup cannot read never fails it) or a workbench file holds the doubled `use Workbench\Workbench\...` import that `workbench:install --devtool` writes (each file named), or a commit hook or `.gitleaks.toml` of the project's falls short (see [Your own files](#your-own-files)), 0 when nothing would. It never asks and never writes; the one thing it runs is the project's own commit hook, once on a test message and once on a second probe message (and, in a package, Testbench to list Boost's commands). Use it in CI or from a team tool. Under DDEV (`ddev artisan claude-skills:setup --check`), DDEV follows that expected exit 1 with its own red `Failed to execute command ... exit status 1` line: that is DDEV reporting the exit code, not a crash. The plan before it ends with `<N> changes planned.` (`1 change planned.` for one).
- `--yes`: apply without asking. It never replaces a file of the project's: a change that would replace a file you changed (or one the setup has no record of writing) is shown with its diff, left as it is and named in a `Left as it is: <path>` line, and the run still applies everything else and exits 0. On a first install the PHPUnit file is merged instead: `--yes` adds the missing pins and keeps the values you set; on a rerun a file you changed or deleted is left, at the prompt too (see [Rerun: only the difference](#rerun-only-the-difference)). Without it and without a TTY to answer the prompt on (an agent shell, `-n`), a run that has changes to apply writes nothing, prints one line saying so, and exits 2. Exit 2 means a plan to apply but no answer to the prompt, never a usage error; a run with nothing to apply still exits 0. After applying, a run that wrote `.ddev/config.claude-skills.yaml` or `.ddev/web-build/Dockerfile.gitleaks` prints one `ddev restart` line.
- `--replace=<path>`: on a first install, with `--yes`, replace that file although it holds values of yours, as a yes at the prompt would. Repeat it for several files (`--replace=phpstan.neon --replace=.mcp.json`). A path the run would not replace gets a line saying the option changes nothing for it. On a rerun a file you changed is yours: `--replace` writes nothing for it and the run points to `--restore`.
- `--restore=<path>`: put the setup's version of a setup-owned file back after you changed or deleted it, with `--yes` or at the prompt (see [Rerun: only the difference](#rerun-only-the-difference)); it re-creates a deleted file, which `--replace` never does (a run that names a deleted file with `--replace` says so). Repeat it for several files. `--restore-all` does it for every file you changed or deleted. A path the setup does not own gets a line saying so.
- `--pack-learnings=report|off`: the answer to "Report learnings to the pack?" (see [Pack learnings](#pack-learnings)). Any other value exits 1 and writes nothing.
- `--path=<dir>`: the project root.

Every run also compares the pack skills Boost installed under `.claude/skills/` with the package's own copy, file for file. Boost writes each Markdown file through its formatter (`MarkdownFormatter::format(trim($content))` plus a newline), so a file counts as current when it equals the pack's file or the pack's file as that formatter writes it; CRLF line endings in the installed copy and a file symlink to current content count as current too. A missing or stale file is named by its path (`.claude/skills/laravel-pitfalls/references/testing.md`) with `boost:update` in the runner's form (`php artisan boost:update`, `ddev artisan boost:update`, or `ddev exec env APP_DEBUG=true php vendor/bin/testbench boost:update` for a package on DDEV), and `--check` exits 1. A package's artisan forms carry `env APP_DEBUG=true` (in `.mcp.json` the host entry sets it in its `env` map, and DDEV runs `ddev exec env APP_DEBUG=true ...`): Testbench boots a package that has its own `config/` directory with `app.debug` false before `testbench.yaml`'s `env` applies, and Boost then registers no commands. A stale copy also plans one action, `Run: <runner form> boost:update` (one however many files or skills differ), confirmed with the other changes: a `--yes` run or a yes at the prompt runs Boost's own command, a run with no answer runs nothing, and `--check` exits 1. The setup itself never writes into `.claude/skills/`, `--yes` included: Boost owns those files, and its `boost:update` rewrites them. A pack skill Boost has not installed is not checked, and no action is planned when every installed copy is current.

Every run also prints one line naming the installed pack version, read from `vendor/composer/installed.json` with no network call (a branch install such as `dev-develop` also names its source reference, short form), and the two commands that move the installed skills forward: `composer update michtio/laravel-claude-skills` (`ddev composer ...` on DDEV), then `boost:update` in the runner's form. The vendor copy moves only on a Composer update, so a setup rerun alone never delivers a newer pack; the setup runs no `composer update` itself.

The command-line form `env APP_DEBUG=true ...` needs a POSIX shell: on Windows hosts use WSL or Git Bash, or set APP_DEBUG=true in the shell before running `php vendor/bin/testbench ...`.

Every run also prints suggested `.claude/settings.json` content: one exact `permissions.allow` rule for the gate command (`Bash(composer test)`, or `Bash(ddev composer test)` on DDEV), and the agents plugin's marketplace and `enabledPlugins` entry. It suggests no wildcard rule: `ddev exec` hands its arguments to the container's shell, which expands `$(...)` even inside single quotes, so a rule such as `Bash(ddev exec vendor/bin/pest *)` would approve any command; on the host, `pest -c <file>` can skip the test pins and `pint` can rewrite files it should not. The setup never writes `.claude/settings.json`: Claude Code's settings are yours, so merge what you want.

Some lines change nothing on disk and say what to do instead:

- Boost output under the Testbench skeleton (`vendor/orchestra/testbench-core/laravel`): `boost:install` ran before the setup pointed `testbench.yaml` at the package root; run `boost:install` again after the setup.
- On DDEV, when `CLAUDE.md` names another PHP version than DDEV's `php_version`: run `boost:update` in the runner's form.
- When Boost's guidelines block in `CLAUDE.md` or `AGENTS.md` lacks the current runner guideline (`.ai/guidelines/claude-skills-runner.md`, after a pack upgrade or a runner change): run `boost:update` in the runner's form. This is advice only; `--check` still exits 0.
- A hand-edited setup `phpstan.neon` next to your `.dist` config (see PHPStan below).
- An existing package suite moving to the DDEV database (see Test database below).
- When the suite runs on a database server: every workflow under `.github/workflows/` the setup does not own that runs the tests without a `services:` block, by name. The setup changes none of them; add a database service to each before the next push.

## Example

```json
{
    "version": 1,
    "managed_by": {"tool": "team-tool", "version": "1.2.0"},
    "gate_tests": "locked",
    "builders": [
        {"name": "local", "command": "run-local-builder", "timeout_minutes": 30}
    ],
    "setup": {
        "steps": [
            {"name": "check the local machine", "command": "sh scripts/check-machine.sh"}
        ]
    },
    "verdicts": {
        "maatwebsite/excel": {
            "use": "avoid",
            "reason": "Exports here are large and plain; we stream them.",
            "conditions": "Use openspout/openspout instead.",
            "checked": "2026-11-27"
        }
    },
    "laravel": {
        "runner": "ddev",
        "monitoring": "sentry",
        "ci": true
    }
}
```

## Schema

The file follows `schema/skills-profile.schema.json`, the same file the Craft pack (`craftcms-claude-skills`) ships, byte for byte. One profile can serve both packs: each reads its own keys.

Unknown keys are kept and ignored, at every level. The setup names an unknown key inside `laravel` (`Ignoring unknown profile key: laravel.<key>`), so a typo there is not silent; unknown keys anywhere else pass without a line.

An invalid profile is refused before anything is planned: the setup exits 1 with `Invalid profile .ai/skills-profile.json: <field>: <reason>`, where `<field>` is the dotted path of the offending value (list items by index, for example `setup.steps.1.command` or `verdicts.vendor/package.use`), and writes nothing.

## Top-level keys

| Key | Type | Read by | Meaning |
|---|---|---|---|
| `version` | integer, required | setup | The profile format version. Always `1`. |
| `managed_by` | object | nobody (informational) | The tool that wrote the file: `managed_by.tool` and `managed_by.version`, both strings. |
| `gate_tests` | `locked` or `builder-written` | agents | Who writes the gate tests of a slice: `locked`, a separate gate writer whose tests the builder cannot change, or `builder-written`. With no value, the builder uses `locked` when the test suite is isolated (`phpunit.xml` pins `DB_DATABASE` with `force="true"`). `locked` never applies to a suite that is not isolated: the builder then says `Gate flow: builder-written (no isolated suite)`. |
| `builders` | list of objects | agents | Outside builders, tried in order (see Outside builders below). Each has a `name` (string), a `command` (string) and an optional `timeout_minutes` (a number above 0; 30 when left out). A `name` must match `^[A-Za-z0-9._-]{1,64}$` (1 to 64 letters, digits, dots, underscores or hyphens): the setup refuses any other name as an invalid profile, and the gated build skips, and reports, a builder whose command holds a Unicode control, format or separator character (such as a newline, a right-to-left override or a zero-width space). |
| `setup` | object | setup | Extra project setup. `setup.steps` is the list of extra steps (below). |
| `verdicts` | object | agents | Package verdicts that take precedence over the package's register (below). |
| `craft` | object | Craft pack | Craft pack keys, ignored here: `craft.answers` (`hosting`, a string; `passwordless`, a boolean; `dev_root`, a string) and `craft.choices` (`chrome_devtools_mcp` and `craft_mcp`, booleans). They are only checked against the schema. |
| `laravel` | object | setup | The Laravel options (below). Ignored by the Craft pack. |

## Outside builders

`builders` names programs other than the package's own builder that can build a slice: a local AI, a script or a team tool. The `laravel-gated-build` skill runs a gated slice through them, in the order listed, and falls back to the package's builder, `laravel-builder`, when every one of them fails, is unavailable or times out.

- `command` is called as `<command> <brief-file> <handback-file>`: the two paths are appended to the command, so the command holds no placeholder. It runs from the project root.
- Exit 0 means done, exit 3 unavailable, any other exit failed; no exit within `timeout_minutes` counts as failed.
- Before running any of them, the gated build prints each builder as `<name>: <command> (timeout <n> min)` and waits for your yes to that list. A request counts as the yes only when it names every command exactly as the profile has it. Without a yes, with a partial yes, or in an unattended run, no builder that is not trusted runs, and when none is trusted `laravel-builder` builds the slice; the report says `Skipped: <name> (not confirmed)` for each.
- Your yes is kept once per machine in a trust list outside the repository (`~/.config/laravel-claude-skills/trusted-builders.json`), keyed on the repository and the exact name, command and timeout: a trusted builder is marked `(trusted)` and runs without asking, unattended runs included, and any change to it asks again. Revoke an entry with `python3 vendor/michtio/laravel-claude-skills/scripts/builder_trust.py remove --root <project root> --name <name>`.

The full protocol (exit codes, the reset before each builder, the checks on the result) is in [outside-builders.md](outside-builders.md); the brief and hand-back formats are in [brief-format.md](brief-format.md). The setup itself never runs a builder.

## Laravel options

Each option has a default; a value in the profile takes precedence over the default. With no profile, the setup prints `No profile found at .ai/skills-profile.json; using the defaults:` and lists every option, `ci_services` and `branches` included. Any other key under `laravel` is kept, ignored and named in an `Ignoring unknown profile key` line.

| Option | Values | Default | Effect |
|---|---|---|---|
| `runner` | `auto`, `ddev`, `host` | `auto` | Where commands run. `auto` follows detection (DDEV when `.ddev/` exists); `ddev` or `host` takes precedence over detection for every runner-dependent file (`.mcp.json`, the runner guideline, the core override, the test database hook). |
| `house_style` | `true`, `false` | `true` | The house PHP style guideline (PHPDocs on every class and method, `@author`, section headers, strict types). Read by the guideline when `boost:update` composes it; the setup plans nothing for it. |
| `phpstan_level` | integer `0` to `10` | `8` | The level of the `phpstan.neon` the setup writes (see PHPStan below). |
| `monitoring` | `none`, `sentry`, `nightwatch` | `none` | `sentry` plans `composer require sentry/sentry-laravel`, `nightwatch` plans `composer require laravel/nightwatch`, through the runner (`ddev composer require ...` on DDEV). Not planned when the package is already in `require` or `require-dev`, and never for a Testbench package. `none` plans nothing, and the setup never removes a monitoring package. |
| `ci` | `true`, `false` | `false` | `true` writes the CI workflow `.github/workflows/claude-skills-gate.yml` (below). Back to `false`, the setup deletes the workflow if it is still its own output. |
| `test_database` | `auto`, `ddev` | `auto` | `ddev` gives a Testbench package on DDEV the test database an app on DDEV gets (see Test database below); for an app it changes nothing. `auto` keeps a package on in-memory sqlite. |
| `php_matrix` | `auto`, or a list of `"X.Y"` strings | `auto` | The PHP versions the CI workflow tests on (see CI workflow below). |
| `test_pins` | an object of pin name to value or `env` | `none` | Overrides single PHPUnit pins (see Test pins below). Isolation stays the default: every pin the profile does not name stays forced. |
| `ci_services` | a list of service names: `redis` | `none` | Extra service containers for the CI workflow's gate job, beside the database (see CI workflow below). |
| `ci_extensions` | a list of unique PHP extension names, each optionally with a version suffix (`swoole-1.9.3`, `xdebug-beta`) | `none` | PHP extensions the CI workflow's `setup-php` step installs (see CI workflow below). |
| `ci_siblings` | a list of objects, each with `repository` (`<owner>/<name>` on GitHub), `path` (`../<dir>`, leaving the checkout) and optionally `ref` (a branch or tag) and `token_secret` (the name of a repository secret) | `none` | Sibling repositories the CI workflow clones before `composer install`, for a Composer path repository outside the checkout (see Path repositories below). |
| `branches` | a non-empty list of unique branch names: letters, digits, `.`, `_`, `/`, `-`, starting with a letter or digit. Refused as git refuses them: `..`, `//`, a part starting with `.` or ending in `.lock`, a trailing `/` or `.`. Refused by the pack: a part starting with `-` (so no part reads as an option) and main or master in any case (the workflow pushes environment branches only) | `develop`, `uat`, `production` for an application; a package `develop` and `v<major>` (the major of composer.json `version`, else of the highest version tag, else 1; a 0.x major gives `v1`) | The branches a push runs the CI workflow on (see CI workflow below); add `staging` when the client has that environment. An application has composer.json `type` `project` or an `artisan` file; every other repository, a Testbench package with a `workbench/` directory included, is a package. |
| `suite_budget` | an object with positive integers `tests` and `seconds` | `tests` 1000, `seconds` 300 | The size or duration of the full suite (the one gate command) past which the gated build calls for a consolidation-and-speed slice. Read by the agents; the setup only checks and prints it. A field left out keeps its default. |
| `setup_skip` | a list of unique paths relative to the project root, with forward slashes (no leading `/`, no `.` or `..` part), never `.ai/claude-skills-setup.json` | `none` | Setup-owned files the setup never writes, plans or records, for example `[".ddev/config.claude-skills.yaml", ".githooks/commit-msg"]`: the project owns them. It covers the `--pack-learnings` writes too: with `.gitignore` or `.ai/skills-profile.json` listed, that run leaves the file and says what to add yourself. A path taken out of the list is written on the next run. |
| `ci_composer_auth` | `true`, `false` | `false` | The CI workflow's `composer install` step (that step only) reads `COMPOSER_AUTH` from the repository secret of that name, so a private Composer dependency installs (see CI workflow below). |

An empty list, `"laravel": []` (what PHP's `json_encode` writes for an empty map), counts as no options set. Booleans must be JSON booleans and `phpstan_level` a JSON integer: `"false"`, `0`, `null` or `"8"` are refused.

### Test database

A Testbench package tests on in-memory sqlite by default. With `"test_database": "ddev"` a package on DDEV tests on DDEV's db service instead, as an app does: the setup writes the post-start hook in `.ddev/config.claude-skills.yaml` that creates `<slug>_test` (with a `web_environment` list for DDEV's host, port and credentials, since a package has no `.env` that names them), forces `DB_CONNECTION` (from the DDEV database type: `mysql`, `mariadb`, or `pgsql` for postgres) and `DB_DATABASE=<slug>_test` in `phpunit.xml.dist`, and gives the CI workflow a database service. Run `ddev restart` once so the hook creates the database.

The engine and version come from the `database:` block of `.ddev/config.yaml` when it names both. When it names none, or only a type, the setup asks the installed DDEV (`ddev describe -j` for the project, inside the web container `DDEV_DATABASE`, else the default `ddev config --help` prints), so the pins, the hook and the CI service run what DDEV runs; a version-less block takes the version only when DDEV reports the same type. A version-less `postgres` block uses 17. When DDEV cannot tell, the setup exits 1 and asks for an explicit `database:` block in `.ddev/config.yaml`, writing nothing. When DDEV's default later moves, a rerun plans only the workflow (and the pins when the engine changes). `ddev` on a project that does not run on DDEV (no `.ddev/`, or `"runner": "host"`) is refused with exit 1, and nothing is written.

Moving an existing suite from in-memory sqlite to the DDEV database can break it in two ways, and the setup warns when the package already has tests and the move is not applied yet:

- `already exists`: in-memory sqlite forgets the tables a test creates, MySQL and MariaDB keep them. DDL commits implicitly, so a `RefreshDatabase` transaction cannot undo a `Schema::create()` either, and the next test that creates the table fails with `Table '...' already exists`.
- `Too many connections`: Testbench builds an application per test, and each one leaves its database connections open until the server refuses new ones.

A base `TestCase` handles both: it refuses any database whose name does not end in `_test` (or is not `:memory:`), drops every table before each test, and disconnects every connection when the test's application is destroyed. Point `tests/Pest.php` at it with `pest()->extend(Tests\TestCase::class)->in(__DIR__);` and add the `Tests\` namespace to `autoload-dev`:

```php
<?php

declare(strict_types=1);

namespace Tests;

use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;
use Orchestra\Testbench\TestCase as Testbench;

abstract class TestCase extends Testbench
{
    protected function setUp(): void
    {
        parent::setUp();

        $database = (string) DB::connection()->getDatabaseName();

        if ($database !== ':memory:' && ! str_ends_with($database, '_test')) {
            throw new \RuntimeException("Refusing to drop the tables of {$database}: not a _test database.");
        }

        Schema::dropAllTables();

        $this->beforeApplicationDestroyed(function (): void {
            foreach (array_keys(DB::getConnections()) as $name) {
                DB::disconnect($name);
            }
        });
    }
}
```

This is for tests that create their own tables. A suite on `RefreshDatabase` migrates inside `parent::setUp()` with `migrate:fresh`, which drops the tables itself: keep the `_test` guard and the disconnects there, and leave out `Schema::dropAllTables()`.

### Test pins

The setup forces the test environment in the PHPUnit file so the suite never reaches the dev database, a real mailer, queue or cache, or a live provider. `test_pins` overrides single pins and nothing else: only `SESSION_DRIVER`, `CACHE_STORE`, `QUEUE_CONNECTION` and `MAIL_MAILER` can be named. The database pins (`DB_CONNECTION`, `DB_DATABASE`, `DB_URL`), `APP_ENV` and the live-provider flags cannot be named, so isolation stays the default; naming one, or a value that is not plain letters, digits, `_`, `.` and `-`, is refused. Every forced pin that reaches outside the process (the database pins, `MAIL_MAILER`, `QUEUE_CONNECTION` and the live-provider flags) also gets a `<server>` twin with the same value: Laravel reads `$_SERVER` first, so a value in the shell or container environment cannot redirect the suite.

```json
"laravel": {"test_pins": {"CACHE_STORE": "redis", "SESSION_DRIVER": "env"}}
```

- A value, such as `redis`, replaces the standard one and stays forced (`force="true"`, with the `<server>` twin for `QUEUE_CONNECTION` and `MAIL_MAILER`).
- `env` writes the pin without force and without a `<server>` twin, with the standard value as its default (`array`, `array`, `sync`, `array`), so a value the shell or `ddev exec env SESSION_DRIVER=file vendor/bin/pest` sets wins, and the default applies when nothing is set. Use it for a gate that runs the same tests under several drivers.
- Changing or removing a pin plans only that line of the PHPUnit file; a rerun reports `No changes`.

`BCRYPT_ROUNDS` is pinned to `4`, forced, as Laravel's app skeleton does, so every hash a test makes stays fast. A `BCRYPT_ROUNDS` the PHPUnit file already sets without `force` (the stock skeleton line) is left as it is; a forced one is owned like the other pins and set to `4`.

## Pack learnings

When an agent's hand-back ends with a `Learnings:` line that is not `none`, the session can queue it locally and, at the end of a build or review, ask whether to report the queued learnings to the pack as GitHub issues. `pack_learnings` under `laravel` holds the answer:

| Key | Values | Default | Effect |
|---|---|---|---|
| `pack_learnings` | `report`, `off` | none (not written until answered) | `report`: learnings are queued in `.ai/pack-learnings.jsonl` and offered for reporting at the end of a build; nothing is posted without your yes to the full text. `off`: nothing is queued and nothing is asked. Any other value is refused as an invalid profile (`Invalid profile .ai/skills-profile.json: laravel.pack_learnings: ...`). |

The `laravel-project-setup` skill asks the question once (yes is the default) and passes the answer to the setup: `claude-skills:setup --pack-learnings=report` or `--pack-learnings=off`; a non-interactive run passes `--pack-learnings=report`. A run with the option plans two changes, shown and applied like any other: `laravel.pack_learnings` in `.ai/skills-profile.json` (a new profile `{"version": 1, "laravel": {"pack_learnings": ...}}`, or the key merged into yours with every other key kept) and `.ai/pack-learnings.jsonl` as a line of `.gitignore` (created, or appended once). `--check` exits 1 while either is pending. Every run whose profile holds the value prints `Pack learnings: <value>`; a run without the option never writes either file. The setup records neither in its state: both are your files, and `python3 vendor/michtio/laravel-claude-skills/scripts/learnings.py setting off` (what answering "never" at the ask runs) changes the value too. What leaves your machine, and when, is in [PRIVACY.md](../PRIVACY.md).

## Auto-update question

For a plugin install, the `laravel-project-setup` skill asks once whether to turn on auto-update for the pack's marketplace. After your answer, a yes or a no, it runs `python3 vendor/michtio/laravel-claude-skills/scripts/marketplace_autoupdate.py --record-asked <project root>`, which sets `auto_update_asked` under `laravel` (a new profile `{"version": 1, "laravel": {"auto_update_asked": true}}`, or the key merged into yours with every other key kept), and a later run does not ask again. To be asked again, say so on a rerun, or remove the key.

| Key | Values | Default | Effect |
|---|---|---|---|
| `auto_update_asked` | `true`, `false` | none (not written until answered) | `true`: the setup skill does not ask about auto-update again. `false` or no key: it asks on the next run. Any other value is refused as an invalid profile (`Invalid profile .ai/skills-profile.json: laravel.auto_update_asked: ...`). `claude-skills:setup` only reads it. |

## Extra setup steps

`setup.steps` is an ordered list of commands the setup runs after its own work, each with a `name` and a `command`:

- The plan shows them last, after every file diff and every other command, as `Extra step: <name>` followed by `Run: <command>`.
- They run only after you confirm (or with `--yes`), never with `--check`, never when you decline. They run after every file is written and every other command ran, one by one, in order, as `sh -c <command>` from the project root.
- A step that fails (non-zero exit) stops the run with exit code 1: later steps do not run, files already written stay written.
- A step that ran is recorded by exact name and command in `.ai/claude-skills-setup.json`. A rerun plans only steps that are not recorded: a new step, or one whose name or command changed in any way, even by a space. A failed step is not recorded, so the rerun plans it again. Removing a step plans nothing.
- So a team tool that updates other options must not rewrite the text of existing steps (reformat, re-quote, rename): any change to a step's name or command runs that step again.
- A name is one line of plain text and a command plain text: control characters (a carriage return, an escape sequence, NUL and the like), right-to-left overrides, zero-width characters and other Unicode format characters, and line or paragraph separators are refused, so a step cannot hide or reorder what it runs. A command may hold tabs and newlines; a multi-line command is shown as one block under `Run:`. Steps recorded in `.ai/claude-skills-setup.json` are checked the same way, and a state file with such a step is refused.

## Package verdicts

The package ships a register of verdicts on common Laravel packages (the `laravel-package-verdicts` skill): for each package its use (`use`, `avoid` or `depends`), the reason, the conditions and the date it was last checked. The planner and the builder consult it before proposing or adding a package, cite a verdict as `<package>: <use> (<reason>)`, and ask for a ruling instead of adopting a package it says to avoid; the builder also flags an avoided package already in `composer.json`.

Profile verdicts take precedence over the register. They are matched by package name: a profile entry replaces the register row for that package as a whole (a `conditions` or `checked` it leaves out is empty, not inherited from the row), and a package only the profile names is added. Each entry has:

- `use`: `use`, `avoid` or `depends` (required);
- `reason`: a non-empty string (required);
- `conditions`: a string (optional);
- `checked`: a date as `YYYY-MM-DD` (optional).

The setup writes nothing for verdicts, so changing only a verdict leaves the plan empty.

## PHPStan

The setup manages PHPStan only for a project that is on Larastan (`larastan/larastan` in `require` or `require-dev`) or whose profile sets `laravel.phpstan_level` itself. Any other project gets nothing about PHPStan, so the default level `8` applies only once one of the two holds.

When it manages PHPStan, it writes `phpstan.neon`:

```neon
includes:
    - vendor/larastan/larastan/extension.neon
    - vendor/michtio/laravel-claude-skills/extension.neon

parameters:
    level: 8
    paths:
        - app
        - config
        - database
        - routes
```

- The paths are those of `app`, `config`, `database` and `routes` that exist, in that order; when none exists, `src` if it exists, else `app`. A Testbench package gets those of `src`, `tests` and `workbench/app` that exist, in that order (`tests` also when the same run creates `tests/Pest.php`), so a fresh package with an empty `src` still has files to check and no missing path fails the gate.
- If Larastan is not required yet, the plan adds `composer require --dev larastan/larastan` (`ddev composer require --dev larastan/larastan` on DDEV), run after the other commands and before the extra steps. Larastan is never removed.
- An existing `phpstan.neon`, `phpstan.neon.dist` or `phpstan.dist.neon` that the setup did not write is never changed, and nothing is installed for it: the setup prints `Left alone: <file>` on every run. A `phpstan.neon` the setup wrote earlier is removed (if unchanged) once you add one of your own, so it cannot shadow yours.
- To take PHPStan over, create `phpstan.neon.dist` with your config and delete the setup's `phpstan.neon` in the same change, then run `claude-skills:setup --yes` and commit `.ai/claude-skills-setup.json` with it. `--check` exits 0 after the takeover: the stale record of the deleted file stays until the next real change.
- Shadowing: PHPStan reads `phpstan.neon` first, then `phpstan.neon.dist`, then `phpstan.dist.neon`, so a leftover `phpstan.neon` shadows your `phpstan.neon.dist` and it is never read. When the setup's copy was edited by hand, it is not removed: the setup prints a line saying it shadows your `.dist` on every run until you delete it, and never deletes a hand edit itself. A `phpstan.neon` you wrote yourself (one that includes the `.dist`, PHPStan's local override) is never named.
- The written file is owned like every setup file: a rerun reports `No changes`, and changing `phpstan_level` plans only that file. If you edit or replace it, the plan says `edited by hand: phpstan.neon` and `phpstan.neon: applying replaces your changes with level <n>`; on a rerun both a yes at the prompt and `--yes` leave it unless you add `--restore=phpstan.neon`. To keep your own config, rename it to `phpstan.neon.dist` or `phpstan.dist.neon`: the setup then leaves it alone.
- A package's `tests` are analyzed too (a fresh package's empty `src` alone fails PHPStan with no files). Pest's `$this` in a test closure is typed only by Pest's PHPStan plugin, `pestphp/pest-plugin-phpstan`, which exists for Pest 5 only (https://packagist.org/packages/pestphp/pest-plugin-phpstan): require it on Pest 5 and the setup includes its `extension.neon` after the pack's, and until then prints one line naming it. On Pest 4 no plugin version installs, so the line says so: write tests without `$this` (`app()`, the `test()` helpers) or move to Pest 5.
- With `phpstan/extension-installer` in `require` or `require-dev`, the file has no `includes` block: the installer already includes Larastan and this pack, and including them again makes PHPStan fail with "included multiple times". Adding or removing the installer later plans that change to `phpstan.neon` like any other refresh.

## CI workflow

With `"laravel": {"ci": true}` the setup writes `.github/workflows/claude-skills-gate.yml`, for an application or a Testbench package, whatever the runner. The workflow runs the same gate command as your machine, `composer test` (the script the setup writes), after `composer install`, on every push to the long-lived environment branches and on every pull request, with read-only repository permissions. The branches follow `branches`: by default `develop`, `uat` and `production` for an application and `develop` and `v<major>` for a package, in that order, whatever git's default branch is. A client with a staging environment lists it, `"branches": ["develop", "staging", "uat", "production"]`, and `staging` is then pushed too; the list replaces the default in its order. A newer run cancels an older one for the same pull request; runs on a pushed branch always finish. It never runs Pint, PHPStan or the test runner on its own: the gate is the one command.

A package releases from its release line: cut a release branch (`release/<version>`) from the work line (`develop` for the first major, `develop-v<N>` for a later one), open a pull request into `v<N>`, tag the release there, then back-merge `v<N>` into the work line. A package that gives a later major its own work line lists that pair in `branches`, for example `"branches": ["develop-v2", "v2"]`; pin `branches` too once it maintains several majors, or when the setup runs `--check` on a shallow clone without tags, where the computed default falls back to `v1`.

For a project whose gate runs `npm run test` it also sets Node up and runs `npm ci` first (see [Front end](#front-end)). It also installs gitleaks (checksum verified), which the secret scan of `composer test` needs in CI, and, for a suite that runs on MySQL, MariaDB or PostgreSQL (an application, or a package with `"test_database": "ddev"`), starts a database service with the test database. On DDEV the service runs the engine and version of the `database:` block in `.ddev/config.yaml`; when the block is missing or names no version, the installed DDEV is asked which one it runs (`ddev describe -j`, `DDEV_DATABASE`, or the default `ddev config --help` prints). When DDEV cannot tell, the setup warns and uses DDEV's documented default (MariaDB 11.8) for a missing block or a mariadb block without a version, or the image's default version for a mysql or postgres block without one: add the block so CI tests the engine you run.

Extra services follow `ci_services`: `"ci_services": ["redis"]` starts a Redis service (the `redis` image) in the gate job and sets `REDIS_HOST` and `REDIS_PORT` in its env, so a suite that needs Redis runs in CI without a hand edit of the workflow. Any other name is refused. It takes effect only with `"ci": true`. Changing the list plans only the workflow.

PHP extensions follow `ci_extensions`: `"ci_extensions": ["redis", "gd"]` writes `extensions: redis, gd` into the gate job's `setup-php` step, so a suite that needs an extension the runner's PHP lacks gets it without a hand edit of the workflow. Without the key the step has no `extensions` line. Names are written as setup-php takes them; a name with a comma, a space, a quote or setup-php's `:` disable prefix is refused, and so is a YAML keyword such as `null` or `true`. It takes effect only with `"ci": true`, and is printed among the options as `ci_extensions: redis, gd (profile)`. Changing the list plans only the workflow.

The workflow tests one database engine. For an extra engine job of your own (MariaDB beside MySQL, PostgreSQL), no environment variable reaches the suite: the database pins are forced `<env>` elements with a `<server>` twin, and PHPUnit sets `$_SERVER` from them whatever the job's env says. Have that job write its own copy of the pinned file before the tests run, with the engine's `DB_CONNECTION`, `DB_DATABASE` and host values: a `phpunit.xml` beside the setup's `phpunit.xml.dist` (PHPUnit reads `phpunit.xml` first), or the setup's `phpunit.xml` rewritten in the job's checkout. The copy lives only in the job, so the setup-owned file in the repository never drifts.

Private dependencies follow `ci_composer_auth`: with `true`, the `composer install` step gets `env: COMPOSER_AUTH: ${{ secrets.COMPOSER_AUTH }}` and no other step or the job sees it. Add a repository secret named `COMPOSER_AUTH` holding Composer's auth JSON (https://getcomposer.org/doc/03-cli.md#composer-auth), for a private GitHub VCS dependency `{"github-oauth": {"github.com": "<token>"}}` with a fine-grained token that can read the private repositories' contents, or `{"http-basic": {"repo.example.com": {"username": "<user>", "password": "<token>"}}}` for a private Composer repository. Changing the option plans only the workflow.

The PHP versions follow `php_matrix`. A list runs the job once per version, as a matrix (`fail-fast: false`). With `auto`, the default, a package is tested on every PHP minor from the composer.json require.php floor (its lowest X.Y version) up to the latest the setup knows; the DDEV PHP version does not decide it. With `auto`, an application runs one version, the first of: `php_version` in `.ddev/config.yaml` (and its `config.*.yaml` overrides), `config.platform.php` in `composer.json`, the lowest version `require.php` allows, else 8.4, each reduced to X.Y. Changing the matrix plans only the workflow.

The setup owns the file like every file it writes: the plan shows it as a diff, a copy you changed is reported as `edited by hand: .github/workflows/claude-skills-gate.yml` and is only replaced with `--restore=.github/workflows/claude-skills-gate.yml`. A setup-owned workflow takes no hand comments or edits you want kept: a rerun leaves an edited copy as yours, so it stops getting the setup's refreshes until `--restore` overwrites it, so put what you need in the profile (`ci_services`, `ci_extensions`, `ci_siblings`, `php_matrix`, `branches`) or in a workflow of your own. When a hand edit holds a service `ci_services` can produce (`redis`) and the profile does not list it, the plan says `set laravel.ci_services: ["redis"] in .ai/skills-profile.json to keep it` beside the hand-edit line.

### Local runs with act

The workflow also runs on a local Docker runner such as act (https://nektosact.com), unchanged. Each service's `ports` entry reads its own optional workflow variable for the host port, `CI_DB_HOST_PORT` and `CI_REDIS_HOST_PORT`, and the hosts and ports the `composer test` step connects to read `CI_DB_HOST`, `CI_DB_PORT`, `CI_REDIS_HOST` and `CI_REDIS_PORT`. On GitHub they are all unset, so the defaults apply (`127.0.0.1` and the engine's port), and the job's own env keeps those literal values.

- act reads the project's `.env` by default (its `--env-file` defaults to `.env`) and loads it into the job containers, so a local run can carry real secrets: run act with `--env-file /dev/null`, or with a CI-only env file of your own.
- Under act, a job without `container:` runs on the host network and cannot resolve a service by its name (`database`, `redis`): only a container job can, so the workflow reaches its services on `127.0.0.1` through the published host ports.
- Run one matrix leg at a time when the services bind host ports: every leg of the PHP matrix starts its services on the same host ports at once, so all legs fail to start. Give each leg its own run with `act --matrix php:8.4` (one `act --matrix <key>:<value>` per leg); `--concurrent-jobs 1` does not serialise a matrix.
- Move the `CI_*` port variables off the ports other local projects hold (another project's DDEV database or Redis), as below, before the first leg runs.
- Under act on the host network, a local MySQL, DDEV or Redis already holding a host port makes the service collide, and the step connects to that same host port, so move both together with `--var`, for example `act --env-file /dev/null --var CI_DB_HOST_PORT=13306 --var CI_DB_PORT=13306 --var CI_REDIS_HOST_PORT=16379 --var CI_REDIS_PORT=16379`.
- A runner that starts the services on a private network of its own sets `CI_DB_HOST` and `CI_REDIS_HOST` to the service containers' names and leaves `CI_DB_PORT` and `CI_REDIS_PORT` unset, so the step uses the container ports; when it still publishes `ports:` and a host port collides, it moves only that host port with `CI_DB_HOST_PORT` or `CI_REDIS_HOST_PORT`.
- A local runner for the setup-owned workflow must evaluate `${{ vars.NAME || <literal> }}` with an unset variable read as empty, so the literal applies, as GitHub and act do; a runner that stops on the expression (an "unsupported expression" error) has a gap of its own, the runner's gap, not the workflow's, and the expressions stay.
- The gitleaks step picks the x64 or arm64 archive by `uname -m` (an Apple silicon runner gets arm64), each checked against gitleaks' own checksum; any other architecture fails the step before a download.

### Path repositories

A dependency installed from a sibling checkout through a Composer path repository (`"type": "path"`, `"url": "../sibling-package"`) is not in the repository the workflow checks out, so `composer install` in CI cannot resolve it. With `"ci": true` the setup names each path repository in composer.json whose url leaves the checkout (a leading `..` segment, or an absolute path); a url inside it (`packages/*`, `./modules/x`) is checked out with the repository and gets no line. The setup changes nothing for those lines.

To make CI resolve a sibling, list it in `ci_siblings`: `"ci_siblings": [{"repository": "example/sibling-package", "path": "../sibling-package", "ref": "develop", "token_secret": "SIBLINGS_TOKEN"}]` makes the workflow clone `https://github.com/example/sibling-package` into `../sibling-package` before `composer install`, at `develop`, and skip the clone when that path already holds a git checkout (the step prints the ref it found, and warns when it is not `ref` or the checkout is of another repository; anything else at the path fails the step). `ref` is optional (the repository's default branch without it), and so is `token_secret` (a public sibling needs none). For a private sibling, add a repository secret holding a fine-grained token that can read the sibling's contents and name it in `token_secret`: only the clone step reads it, and it reaches git as a header set through the step's environment, never on the command line or in the clone url; when the secret is empty (a pull request from a fork, or a mistyped name) the clone runs without it. A failed clone names the repository and the secret, so a wrong or under-scoped token shows up there, and says when the secret is empty. A secret name starting with `GITHUB_` is refused, as GitHub refuses it. Paths are relative to the repository root and name one directory next to the checkout, `../<dir>`, of letters, digits, `.`, `_` and `-`; a deeper path, or the same path twice, is refused. A path the workflow clones gets no path-repository line. Changing the list plans only the workflow.

- `ci_composer_auth` does not reach a path repository: it only authenticates VCS and Composer repositories, and a path repository has no host to log in to.
- To run the workflow anyway, check the sibling out at the same relative path before `composer install` in a workflow of your own, or install the dependency from a VCS or Composer repository in CI. The `laravel-pitfalls` environments reference has the local recipe (symlink, `options.versions`, the DDEV mount).

## Front end

A project has a front end when its `package.json` lists `vitest` (in `dependencies` or `devDependencies`) or it has a `resources/js` directory. The setup then wires the front-end gate into the one gate command and the workflow; with no front end nothing changes.

- `composer.json` `scripts.test` gets the step `npm run test`, after the test runner and before the secret scan, when the step has something to run: `package.json` lists Vitest or has a `test` script. A front end with no `package.json`, or a stock Laravel skeleton (`resources/js`, a `package.json` with Vite, no Vitest, no `test` script), gets no step and, with `"ci": true`, no Node steps in the workflow, since `npm run test` would fail every run. The step is plain `npm run test` on every runner, DDEV included: `composer test` already runs inside the runner (`ddev composer test` runs in the web container, where `ddev` is not available), and `ddev npm run test` is the form you type on the host.
- A `package.json` that lists Vitest and has no `test` script gets `"test": "vitest run"` added at the end of `scripts`. It is a merge: every other key, their order and the file's indentation stay, and a `package.json` that has a `test` script, whatever it runs, is left as it is.
- A `resources/js` directory whose `package.json` is missing, unreadable, or has no `test` script and no Vitest, is reported on every run, with what the setup did: in both cases the setup adds no `npm run test` step to the gate command and no Node steps to the workflow (it writes no `package.json`). Add Vitest and a `test` script, and the next run wires the step.
- With `"ci": true` and the step in the gate command, the workflow, before the gate step, sets Node up with `actions/setup-node@v7` (the version of `.nvmrc`; else of `engines.node` in `package.json`; else the latest LTS) and runs `npm ci`, which needs the `package-lock.json` (or `npm-shrinkwrap.json`). The gate step's `composer test` then runs `npm run test`. With no lockfile at all the steps stay and the setup reports that `npm ci` fails until you run `npm install` and commit the lockfile; with only a `pnpm-lock.yaml` or `yarn.lock` the workflow gets no Node steps (`npm ci` is the wrong tool there) and the setup reports it, so add a step that installs the way the project does.
- When `package.json` lists `playwright`, `@playwright/test` or `@vitest/browser-playwright` (Vitest browser mode), the workflow also runs `npx playwright install --with-deps chromium` after `npm ci` and before the gate step: CI has no browser until it is installed. In DDEV the same install is a one-off command in the web container, or a `.ddev/web-build/Dockerfile.playwright` to keep it across `ddev restart` (see the front-end testing reference).
- A `package.json` the setup cannot read (invalid JSON, or not a JSON object) is reported as unreadable and written to never; a UTF-8 byte order mark and a CRLF line ending in it are kept when the setup adds the `test` script. Vitest with a `scripts` that is not an object gets no step and no script, and is reported.

The front-end testing reference of the `laravel-gated-build` skill covers the tools (Vitest with `@vue/test-utils`, the Storybook Vitest and accessibility addons), the keyboard tables, jsdom against Vitest browser mode, and the DDEV recipe with Playwright's Chromium.

## Secret scan

`composer test` runs `.githooks/gitleaks-check`, gitleaks with `.gitleaks.toml`. In CI the workflow installs the pinned gitleaks; without it the step fails there. On DDEV the setup writes `.ddev/web-build/Dockerfile.gitleaks`, which installs the same gitleaks release into the web image (the archive for the image's architecture, checked against gitleaks' own checksums), so the local scan is the CI scan. Run `ddev restart` once to build it. On the DDEV runner, a missing gitleaks inside the web container fails the step and names `ddev restart`; elsewhere (the host, or a project set to the host runner) it skips with a message.

- Scope: locally `gitleaks detect` reads the whole git history, while CI checks out one commit (`fetch-depth: 1`) and scans only that. A secret removed in a later commit still fails the local scan until the history is rewritten.
- An existing `.gitleaks.toml` is yours and stays as it is. The setup says when it does not extend gitleaks' default rules (`[extend]` with `useDefault = true`): without them the scan checks only your own rules. `--check` exits 1 until it does. Only `useDefault = true` counts: an `[extend]` table that names a base file with `path = "..."` and no `useDefault` fails `--check` too, since the setup does not read that file. To satisfy it, add `useDefault = true` to the `[extend]` table (it can sit beside `path`), or put the setup's own rules into the file.
- A historical false positive (a fixture value in an old commit that reads as a key) goes into `.gitleaksignore`, one finding per line by its fingerprint (`<commit>:<file>:<rule>:<line>`, printed by `gitleaks detect`). Never widen `.gitleaks.toml` for it; changing the config is a security decision.

## Rerun: only the difference

The profile is meant to be updated by a tool and the setup rerun to keep a repository current. A rerun applies only the difference:

- Changing one option plans only what follows from it: `ci`, `php_matrix`, `ci_services`, `ci_extensions`, `ci_siblings`, `branches` and `ci_composer_auth` plan only the workflow; `phpstan_level` plans only `phpstan.neon`; `test_pins` plans only the PHPUnit file; `test_database` plans the hook, the PHPUnit file and the workflow; `runner` plans only the runner-dependent files; `house_style`, `suite_budget` and `gate_tests` plan nothing.
- Rewriting the profile with the same meaning (keys reordered, other formatting, `managed_by` added) plans nothing.
- A rerun on an unchanged project reports `No changes` and `claude-skills:setup --check` exits 0.
- A rerun keeps your deliberate changes. The setup records each file it wrote, with a sha256 hash of its content, in `.ai/claude-skills-setup.json` (commit it). On a rerun, with `--yes` or after a yes at the prompt, a setup-owned file you deleted is not created again, and one whose content differs from its recorded hash (composer.json `scripts.test` included) is not written again: each is shown with its diff and named as yours (`Left as it is: <path>`), on every later run too. A project installed before the record existed has no hashes to compare: there, a file that differs from what the setup would write is yours the same way, and the record the rerun writes marks it as yours. A rerun reads as an install made before the record only while a setup file named `claude-skills` (the runner guideline, the DDEV hook, the workflow) is there: with all of them deleted or listed in `laravel.setup_skip`, the run reads as a first install and merges into the PHPUnit file and `scripts.test` again. Neither the profile nor Boost's `.claude/skills/` copies can tell, since both may exist before the first setup run. `--replace` writes nothing for a file you changed on a rerun and points to `--restore`.
- `--restore=<path>` (repeatable) or `--restore-all` puts the setup's version back. A test database pin that names the development database is changed whatever you edited, and the run says why: a test run against that database wipes it (see the PHPUnit file under [Your own files](#your-own-files)).
- `laravel.setup_skip` lists files the setup must never own: they are not written, planned or recorded, by `--pack-learnings` either. An entry that matches no file the setup writes is named on every run. When it names the PHPUnit file and that file pins the development database, the run says the pin stays and `--check` exits 1.
- `--check` keeps exiting 1 while a file you changed or deleted differs from the setup's plan: settle it with `--restore=<path>`, or list the path in `laravel.setup_skip`.

## Your own files

The setup merges into the files a project already has and never replaces what is there:

- `.githooks/commit-msg`: an existing hook is kept, whatever it holds, and `--replace=.githooks/commit-msg` changes nothing: delete the file and run the setup again with `--yes --restore=.githooks/commit-msg` to get the setup's version. A hook that is not byte-equal to a version of the setup's own (carrying the setup's header is not enough) is run on two test messages, the way git runs it, with only `PATH`, `HOME` and `LANG` in its environment, and its whole process group is killed when it runs past ten seconds. `fixed stuff`: when the hook accepts it (it does not enforce Conventional Commits), every run says so and `--check` exits 1. `chore: probe` with a `Co-Authored-By: Claude <noreply@anthropic.com>` trailer: when the hook accepts it, every run warns that it lets an AI-attribution trailer through; the warning never fails `--check`. A hook that cannot be run is named without failing `--check`. The setup's own hook rejects AI attribution, not the message format, so it is not judged.
- `.gitleaks.toml`: an existing file is kept, whatever it holds, and `--replace=.gitleaks.toml` changes nothing (delete the file and run the setup again with `--yes --restore=.gitleaks.toml` for the setup's version); see [Secret scan](#secret-scan) for the report on gitleaks' default rules.
- composer.json `scripts.test`: your steps stay in their order, and each missing gate step is added after the gate steps already there (`config:clear` first, the secret scan after the test runner). A step counts as present by its tool, its flags and a `vendor/bin/`, `@php` or `composer` prefix ignored: `vendor/bin/pest --parallel` is the `pest` step (`artisan`, `testbench`, `phpstan` and `bash` also count by their first argument, so `artisan test` and `artisan config:clear` are two steps). An npm step counts as present by its script instead: `npm test`, `npm t`, `npm run test --silent` and `npm run --silent test` are the `npm run test` step, `npm run lint` and `npm run test:unit` are other steps. A script that holds every gate step, in any order, with steps of its own anywhere, is left as it is. On a first install adding replaces nothing, so `--yes` applies it; once the setup has written the script, a script you changed afterwards (a gate step removed, say) is yours and a `--yes` rerun leaves it (see [Rerun: only the difference](#rerun-only-the-difference)).
- `package.json`: with Vitest and no `test` script it gets `"test": "vitest run"` added (see [Front end](#front-end)); nothing else in it is touched, and with a `test` script of your own it is left as it is.
- The PHPUnit file: your own test database pin is kept with its connection (an `<env name="DB_DATABASE">` that is not empty, not `:memory:` and not the development database), and the DDEV post-start hook, the CI database service and the host notice name that database. A kept name that is not a plain identifier (`/^[a-z][a-z0-9_]{0,62}$/`; `app-test` is not) gets no DDEV hook and no database name in the CI service: the pin stays and the setup says to create the database yourself. An unforced value that is not Laravel's stock skeleton value (for example `QUEUE_CONNECTION=database`, or a sqlite file `DB_DATABASE` with its `DB_CONNECTION`) is your own like a forced one and is kept under `--yes`; the stock values (`APP_ENV=testing`, `CACHE_STORE=array` or `file`, `QUEUE_CONNECTION=sync`, `MAIL_MAILER=array` or `log`, `SESSION_DRIVER=array` or `file`, `BCRYPT_ROUNDS=4`, sqlite `:memory:`) are replaced by the isolation pins. A pin that names the development database (the `DB_DATABASE` of `.env`) is reported on every run and changed to `<slug>_test` when the plan is applied, with `--yes` too: a suite that refreshes the database would wipe it. Other pins you set to a value of your own are reported as `edited by hand: phpunit.xml`; on a first install a yes at the prompt writes the setup's values, while `--yes` keeps yours, adds the missing pins and names `--restore=phpunit.xml` for the next run. On a rerun a PHPUnit file you changed since the setup wrote it is yours, and both a yes at the prompt and `--yes` leave it, missing pins included, until `--restore=phpunit.xml`; the one exception is a test database pin that names the development database, which the rerun changes while it keeps your other values, saying why.
- `testbench.yaml`: a `laravel` path of your own, or an `APP_DEBUG` that is set and not true (`false`, `0`), is a value of yours: `--yes` leaves the file, and `--yes --restore=testbench.yaml` rewrites it (`--replace` does on a first install only).
- Every other file the setup writes as a whole (the runner guideline, `.mcp.json`'s `laravel-boost` entry, `phpstan.neon`, `.githooks/gitleaks-check`, the workflow, `testbench.yaml`'s keys, the DDEV files): a copy you changed or deleted is shown with its diff and written only with `--restore=<path>` (or `--restore-all`), at the prompt or with `--yes`.

## Files created once

Three files are created when they are missing and never touched again, whoever writes into them later:

- `CLAUDE.md`, empty, when Claude Code is one of the agents (`boost.json` is missing or its `agents` lists `claude_code`): Boost writes its guidelines into `AGENTS.md` when `CLAUDE.md` does not exist. When `AGENTS.md` exists without `CLAUDE.md`, the setup says so and leaves `AGENTS.md` alone.
- `boost.json`, so a non-interactive `boost:install --no-interaction` installs for Claude Code, includes this pack's skills and leaves the Laravel Cloud skill off: `{"agents": ["claude_code"], "packages": ["michtio/laravel-claude-skills"], "cloud": false}`. An existing `boost.json` is never changed and never reported as edited by hand.
- `tests/Pest.php` in a Testbench package on Pest (`pestphp/pest` required) whose tests pick no base case yet (no `tests/TestCase.php`, no test file calling `uses(`), extending `Orchestra\Testbench\TestCase` for every test, so a fresh package has a suite to run.

A symlinked `tests` folder in a Pest package, or a `CLAUDE.md` that is a dangling symlink or points outside the project, is refused like the setup's other files: exit 1, nothing written. A `CLAUDE.md` symlink to a file inside the project is left alone.
