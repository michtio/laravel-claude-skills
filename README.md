# Laravel Claude Skills

Skills, agents and checks for Laravel projects, on top of [Laravel Boost](https://laravel.com/docs/boost).

Boost already ships Laravel best practices, first-party package skills and version-aware documentation search. This package adds only what Boost does not: pitfalls taken from real reviews, mechanical checks for them, a project setup step, and agents with independent gates.

Work in progress. Nothing is released yet.

The project setup (`claude-skills:setup`) reads an optional profile, `.ai/skills-profile.json`: see [docs/profile.md](docs/profile.md).

## Install

The agents (planner, gate writer, builder, reviewers and debugger) ship only as a Claude Code plugin, never through Composer or Boost, so add the plugin first. In Claude Code, run:

```text
/plugin marketplace add michtio/laravel-claude-skills
/plugin install laravel-claude-skills@laravel-claude-skills
```

The marketplace serves the plugin from this repository's default branch. The Composer package and Boost then deliver the skills, the checks and the setup command, in the steps below.

The order matters, and it differs a little per project kind. Each kind runs the setup, then `boost:install`, then the setup again. Boost's `boost:install` leaves `.mcp.json` reset to its own host command (`php artisan boost:mcp`), so the second setup run puts the runner's command back; `--check` then confirms nothing is left to change. The setup also creates an empty `CLAUDE.md` when the project has none: Boost writes its guidelines to `AGENTS.md` when `CLAUDE.md` is missing, and Claude Code would then never read them. The setup never edits a `CLAUDE.md` that exists.

### Requiring the unreleased pack

Until the first tag (`1.0.0-beta.1`) the pack is not on Packagist. Require it from GitHub through a VCS repository in `composer.json`:

```json
{
    "repositories": [
        {"type": "vcs", "url": "https://github.com/michtio/laravel-claude-skills"}
    ],
    "require-dev": {
        "michtio/laravel-claude-skills": "dev-develop"
    }
}
```

Add that repository block with `composer config` (or by hand), then require it with the `dev-develop` constraint, since no stable version exists yet:

```sh
ddev composer config repositories.laravel-claude-skills vcs https://github.com/michtio/laravel-claude-skills
ddev composer require --dev "michtio/laravel-claude-skills:dev-develop"
```

`composer.lock` pins the exact commit, so every clone and CI install the same one; `composer update michtio/laravel-claude-skills` moves it to the latest `develop`. Once a release is tagged, require that version instead and drop the repository block.

### Boost without prompts

`boost:install` asks with interactive prompts, which an agent shell cannot answer, and with `--no-interaction` on a first run it takes its choices from `boost.json`, which does not exist yet. The first setup run creates this `boost.json` when the project has none (and never changes one that exists), so Boost installs for Claude Code, includes this pack's skills and leaves the Laravel Cloud skill off:

```json
{"agents": ["claude_code"], "packages": ["michtio/laravel-claude-skills"], "cloud": false}
```

The steps below run `boost:install --guidelines --skills --mcp --no-interaction`, which needs that seed. To answer Boost's prompts yourself instead, drop the flags from that line. The install blocks pass `--yes` to both setup runs, so they run unattended; drop it to review the plan and confirm at the prompt. The setup merges into what the project has and never replaces it: an existing commit hook and `.gitleaks.toml` stay as they are, `scripts.test` keeps its steps and gets only the missing gate steps, and the PHPUnit file keeps the test database it pins (a pin that names the development database is the one it changes, with `--yes` too). `--yes` never replaces a file you changed: it shows the diff, leaves the file and says so; on a first install name the file with `--replace=<path>` (repeatable) to replace it, or run without `--yes` and confirm. On a rerun a file you changed or deleted is yours at the prompt too, and only `--restore=<path>` puts the setup's version back. Without a TTY a run without `--yes` writes nothing and exits 2. After the first setup on DDEV, `ddev restart` builds the gitleaks web image and runs the hook that creates the test database; the setup prints that line when it writes either file.

### An app

On DDEV:

```sh
ddev composer config repositories.laravel-claude-skills vcs https://github.com/michtio/laravel-claude-skills
ddev composer require --dev "michtio/laravel-claude-skills:dev-develop"
test -f .ai/skills-profile.json || { mkdir -p .ai && printf '{"version": 1}\n' > .ai/skills-profile.json; }  # optional: edit it before the first setup (docs/profile.md)
ddev artisan claude-skills:setup --yes
ddev restart
ddev artisan boost:install --guidelines --skills --mcp --no-interaction
ddev artisan claude-skills:setup --yes
ddev artisan claude-skills:setup --check
```

On the host:

```sh
composer config repositories.laravel-claude-skills vcs https://github.com/michtio/laravel-claude-skills
composer require --dev "michtio/laravel-claude-skills:dev-develop"
test -f .ai/skills-profile.json || { mkdir -p .ai && printf '{"version": 1}\n' > .ai/skills-profile.json; }  # optional: edit it before the first setup (docs/profile.md)
php artisan claude-skills:setup --yes
php artisan boost:install --guidelines --skills --mcp --no-interaction
php artisan claude-skills:setup --yes
php artisan claude-skills:setup --check
```

On a DDEV project whose type is not `laravel`, use `ddev exec php artisan` instead of `ddev artisan`.

### A Testbench package

A package has no `artisan`: every command goes through `vendor/bin/testbench`. The package kind needs a `workbench/` directory, and `workbench:install --basic --devtool` creates it (without `--devtool` it writes only `testbench.yaml`). The workbench it writes is not Pint-clean, so format it once with `pint workbench`.

```sh
ddev composer config repositories.laravel-claude-skills vcs https://github.com/michtio/laravel-claude-skills
ddev composer require --dev "michtio/laravel-claude-skills:dev-develop"
ddev exec php vendor/bin/testbench workbench:install --basic --devtool --no-interaction
ddev exec vendor/bin/pint workbench
ddev exec --raw -- perl -pi -e 's/Workbench\\Workbench\\/Workbench\\/' workbench/app/Models/User.php workbench/database/seeders/DatabaseSeeder.php
test -f .ai/skills-profile.json || { mkdir -p .ai && printf '{"version": 1}\n' > .ai/skills-profile.json; }  # optional: edit it before the first setup (docs/profile.md)
ddev exec php vendor/bin/testbench claude-skills:setup --yes
ddev restart
ddev exec env APP_DEBUG=true php vendor/bin/testbench boost:install --guidelines --skills --mcp --no-interaction
ddev exec php vendor/bin/testbench claude-skills:setup --yes
ddev exec php vendor/bin/testbench claude-skills:setup --check
```

On the host, drop `ddev exec` and `ddev exec --raw --` (and use `composer` for `ddev composer`), and drop the `ddev restart` line. Boost's commands (`boost:install`, `boost:update`, `boost:mcp`) run with `env APP_DEBUG=true` in front: Boost registers them only when `app.debug` is true, and in a package with its own `config/` directory Testbench boots with the framework's default (false) before `testbench.yaml`'s `env` applies, so the process variable is the setting that reaches it. The setup sets the same variable in `.mcp.json` (the host entry's `env` map, so it also starts on Windows) and the runner guideline. The command-line form `env APP_DEBUG=true ...` needs a POSIX shell: on Windows hosts use WSL or Git Bash, or set APP_DEBUG=true in the shell before running `php vendor/bin/testbench ...`. Run `boost:install` only after the first setup: before it, Testbench's `base_path()` is its own `@testbench` skeleton in `vendor/`, and Boost writes its files there instead of into the package. The setup warns when it finds Boost's files there.

`workbench:install --devtool` writes a doubled import, `use Workbench\Workbench\Database\Factories\UserFactory;`, into `workbench/app/Models/User.php` and `workbench/database/seeders/DatabaseSeeder.php`, which fails PHPStan in the first `composer test`: change both to `use Workbench\Database\Factories\UserFactory;` (the block's `perl -pi` line does it). Until you do, `claude-skills:setup --check` names each file and exits 1.

The setup's `phpstan.neon` analyzes a package's `tests` as well. PHPStan types Pest's `$this` in a test closure only through `pestphp/pest-plugin-phpstan`, which exists for Pest 5 only: on Pest 5 require it and the setup includes it; on Pest 4 write tests without `$this` (`app()`, the `test()` helpers). While a Pest package runs without the plugin, every setup run prints one line saying which of the two applies.

A dependency that refuses to boot in the Testbench skeleton (it validates its own config outside the `testing` environment) breaks every Testbench command, `boost:install` and `composer dump-autoload` included: set the keys its own config reads under `env:` in `testbench.yaml`, which the setup keeps.

Boost decides whether its guidelines enforce tests with `config('boost.enforce_tests')`, else by running `artisan test --list-tests`, which a package has no `artisan` for, so enforcement stays off in a package. To switch it on, set `config(['boost.enforce_tests' => true]);` in the `register()` method of a provider Testbench loads (the workbench's `WorkbenchServiceProvider`, listed under `providers:` in `testbench.yaml`), then run `boost:install` again. The runner guideline tells agents to run a package's tests with `vendor/bin/pest`, to keep package classes under `src/`, that `make:` generators write into the skeleton, not into `src/`, and that a local full run needs a throwaway `APP_KEY` per run (a package has no `.env`), never a key committed into the PHPUnit file.

### After the install

The agents ship only as a Claude Code plugin, separately from the skills. If you skipped the first step of [Install](#install), run in Claude Code:

```text
/plugin marketplace add michtio/laravel-claude-skills
/plugin install laravel-claude-skills@laravel-claude-skills
```

The setup prints these two commands on every run until the project's `.claude/settings.json` enables the plugin.

When the DDEV PHP version changes (`php_version` in `.ddev/config.yaml`), run `boost:update` (`ddev artisan boost:update`, or `ddev exec env APP_DEBUG=true php vendor/bin/testbench boost:update` in a package): Boost's guidelines in `CLAUDE.md` keep naming the old PHP version until Boost composes them again. For an app with `"ci": true` and `"php_matrix": "auto"`, also rerun the setup: its CI workflow takes the PHP version from DDEV and refreshes it. A package matrix and a `php_matrix` list do not follow DDEV.

A project with a front end (Vitest in `package.json`, or a `resources/js` directory) that has tests to run (a `package.json` with Vitest or a `test` script) gets `npm run test` in the same gate command, and, with `"ci": true`, Node set up and `npm ci` in the workflow before it; a `package.json` with Vitest and no `test` script gets `"test": "vitest run"`. See [Front end](docs/profile.md#front-end) in the profile docs and the front-end testing reference of the `laravel-gated-build` skill.

Every setup run also prints suggested `.claude/settings.json` permissions for the project; the setup never writes that file.

A gated pull request (one that carries a `test(gate):` gate commit) merges with a merge commit, never a squash: a squash rewrites the slice into one new commit and removes the gate commit that the lock check compares against, so the gate can no longer be proven untouched.

A package releases from its release line: cut a release branch (`release/<version>`) from the work line (`develop` for the first major, `develop-v<N>` for a later one), open a pull request into `v<N>`, tag the release there, then back-merge `v<N>` into the work line. A package that gives a later major its own work line lists that pair in `branches`, for example `"branches": ["develop-v2", "v2"]`; pin `branches` too once it maintains several majors, or when the setup runs `--check` on a shallow clone without tags, where the computed default falls back to `v1`. An application keeps its environment branches (`develop`, `uat`, `production`) and promotes through them.

To merge a stack of pull requests (each based on the branch of the one below), first retarget every pull request above the bottom one to the long-lived base (`gh pr edit <n> --base develop`), then merge them bottom-up, each with `gh pr merge <n> --merge --delete-branch`.

Why: we observed that deleting the merged head branch with `--delete-branch` on a stack closed the next pull request instead of retargeting it, and a closed pull request cannot be reopened until its base branch is pushed back. Retargeting first is safe either way, whether or not GitHub would have retargeted the next pull request itself.

In a private repository without rulesets (they need a paid plan there), keep the repository's auto-delete of head branches off (without a ruleset nothing stops it from deleting a long-lived branch such as `develop` after a promotion pull request), and delete each head branch per merge with `--delete-branch`.

### Install with skills.sh

The skills alone (`laravel-pitfalls`, `laravel-package-verdicts` and `laravel-gated-build`) also install through [skills.sh](https://skills.sh), without Composer or Boost, for example in a project that does not run Boost or for another agent:

```sh
npx skills add michtio/laravel-claude-skills
```

Add `-a claude-code` to install for Claude Code only (into `.claude/skills/`), and `npx skills update` later to move them to the latest commit. This channel carries the skills and their references only: no guideline, no setup command, no PHPStan rules and no agents. In a Laravel project with Boost, prefer the Composer install above, which keeps the skills in step with the package version.

## Upgrading

The pack has two halves, and each updates on its own route.

**The plugin (the agents).** Third-party marketplaces have auto-update off by default: the `laravel-project-setup` skill asks once per project whether to turn auto-update on for this marketplace (and records that it asked in `.ai/skills-profile.json`), or turn it on yourself in `/plugin` under Marketplaces. Without auto-update, update with `claude plugin update laravel-claude-skills@laravel-claude-skills`. At session start the plugin checks the latest GitHub release at most once a day (once an hour after a failed check) and, when your plugin is behind, shows a notice with the release's highlights, its link and the update command; after an update it shows the new version's highlights once. The check stays silent without a network and is off when `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`, `DISABLE_UPDATES` or `DISABLE_AUTOUPDATER` is set (the highlights after an update still show). Only a plugin install gets the notice. What the check sends is in [PRIVACY.md](PRIVACY.md).

**The Composer package (the skills and guidelines).** Composer has no notice of its own: `composer update michtio/laravel-claude-skills` runs when you run it. The plugin's notice also names that update, and `boost:update`, when the project's `vendor/composer/installed.json` holds an older package (a local read, no request), even when the plugin itself is current; without the plugin, nothing tells you a release is out. Update the package, refresh Boost's copies of the skills and guidelines, then check what the setup would still change. On DDEV:

```sh
ddev composer update michtio/laravel-claude-skills
ddev artisan boost:update
ddev artisan claude-skills:setup --check
```

`boost:update` alone refreshes the skills and guidelines: you do not need to rerun the setup for them. Rerun the setup (`ddev artisan claude-skills:setup`) only when `--check` names a new setup-owned file, or a change to one the setup owns that you want.

On the host, drop `ddev` (`composer update ...`, `php artisan ...`); in a Testbench package, run the artisan commands through `vendor/bin/testbench` with the `APP_DEBUG=true` prefix (`ddev exec env APP_DEBUG=true php vendor/bin/testbench boost:update`, or `env APP_DEBUG=true php vendor/bin/testbench boost:update` on the host). `--check` also fails, with one line, when Boost registers no commands in the package. A setup rerun refreshes the files it owns (the runner guideline, the CI workflow, the PHPUnit pins) and keeps your deliberate changes: a setup-owned file you changed or deleted is reported as yours and left as it is, under `--yes` and at the prompt alike (`--replace` writes nothing for it); `--restore=<path>` (repeatable) or `--restore-all` puts the setup's version back, and `laravel.setup_skip` in `.ai/skills-profile.json` lists paths the setup never writes ([docs/profile.md](docs/profile.md)). Boost keeps its own copies in `.claude/skills/` and in `CLAUDE.md` or `AGENTS.md`, and only `boost:update` refreshes them: until it runs, `--check` names each stale skill file and exits 1, and says when the composed `CLAUDE.md` lacks the current runner guideline.

## Using it with Spatie's guidelines

[spatie/guidelines-skills](https://github.com/spatie/guidelines-skills) ships Spatie's code style for Laravel, PHP and JavaScript as Boost guidelines and skills. The two packages install side by side: their skill names do not overlap, and Boost keys each package's guideline by package name, so neither replaces the other. Spatie's PHP style contradicts this pack's house style (PHPDocs on every method, `@author`, `=========` section headers), so switch the house style off in `.ai/skills-profile.json`:

```json
{"version": 1, "laravel": {"house_style": false}}
```

With `"house_style": false` this pack keeps its pitfalls, package verdicts, runner guideline, project files rule and agents, and Spatie's guideline decides the code style. Then require Spatie's package, add `"spatie/guidelines-skills"` to `packages` in `boost.json` (for a non-interactive install), and run `boost:install` again (`ddev artisan boost:install --guidelines --skills --mcp --no-interaction` on DDEV) so Boost composes both.

## Agents

The Claude Code plugin (`.claude-plugin/plugin.json`, from this repository's root) carries the agents: add it with `/plugin marketplace add michtio/laravel-claude-skills` and `/plugin install laravel-claude-skills@laravel-claude-skills` (see [After the install](#after-the-install)). Skills ship through Boost, not through the plugin: install the Composer package and run `boost:install` in the order of [Install](#install), so the agents find `laravel-pitfalls` and `laravel-package-verdicts` in `.claude/skills/`.

The agents, their models and what each one does are in [docs/agents.md](docs/agents.md). Laravel work runs on these agents or on an agent with an explicit `tools` list: the run rule is stated once, in the `laravel-gated-build` skill.

The locked gate flow needs an isolated suite: `phpunit.xml` pins the test database with `<env name="DB_DATABASE" ... force="true"/>` (the setup writes it). Without one, or when the profile sets `"gate_tests": "builder-written"`, the builder writes its own tests, each failing first, and its hand-back opens with `Gate flow: builder-written (<reason>)`.

A defect an agent finds is fixed in the slice (a finding, for the read-only agents), unless the fix needs a ruling (a spec change, the public API, or scope); then it is raised with the owner. It is never marked later, out of scope or for a follow-up.

Every hand-back and report ends with a `Learnings:` line in two kinds, gaps in the agent or skill rules and stack learnings with evidence, or `none`.

Every agent declares a `tools:` line; read-only agents never get Boost's `tinker` or `record-rule` tools; the agents use Boost's read-only tools (`search-docs`, `database-schema`, `last-error`, `read-log-entries`) where they replace guessing. `python3 scripts/agent_budget.py` checks each agent's startup budget, agent cap, `tools:` line and tool rules: planners, reviewers, checkers and the gate writer start no agents, except `laravel-reviewer-deep`, which orchestrates its checkers under its `At most 5 agents per review` line.

Claude Code drops a `tools:` entry naming a tool it does not register silently, with no warning: version 2.1.332 registers no `Grep`, `Glob` or `TodoWrite`, so on that version those entries are dropped and an agent that names them searches through `Bash` (grep, find) instead; they stay in the lists for versions that register them. A list made only of such names would leave the agent with no tools, so the agent check fails any agent whose `tools:` list keeps no built-in the running version registers (`Read`, `Bash`, `Write`, `Edit`, `Skill` and the like), naming the agent. MCP entries do not count toward that, since a server that is not connected drops them the same way.

## Learning loop

When an agent hits a gap in the pack's rules, its hand-back says so on its `Learnings:` line. The pack can collect those lines in your project and offer them back to the pack as GitHub issues, so the next release fixes the gap. You decide what leaves your machine:

- The `laravel-project-setup` skill asks once: "Report learnings to the pack? I'll ask before anything is posted. (Y/n)". It passes your answer to the setup, `claude-skills:setup --pack-learnings=report` (or `off`), which writes `"pack_learnings"` under `laravel` in `.ai/skills-profile.json` and adds the local queue, `.ai/pack-learnings.jsonl`, to `.gitignore` (see [Pack learnings](docs/profile.md#pack-learnings)).
- During a gated build, each non-empty `Learnings:` line is queued by `scripts/learnings.py`, which removes paths, domains, email addresses and token-like strings first. With `off`, nothing is queued.
- At the end of a build, with learnings queued, Claude asks "<n> learnings collected. Report them to the pack?", searches the open issues for a match, and shows the full text of every issue and comment before posting. It posts only on your yes, under your own GitHub account (through `gh`, or a prefilled link you submit yourself). A non-interactive run posts nothing. "never" sets `pack_learnings` to `off`.
- Reports use the [learning issue form](https://github.com/michtio/laravel-claude-skills/issues/new?template=learning.yml): pack, Laravel and Boost versions, the skill or agent, what happened, what was expected, evidence and a scrub note.

What leaves your machine, to whom, and how to have a posted report removed is in [PRIVACY.md](PRIVACY.md). The pack has no telemetry.

## Skills inventory

`scripts/skills_inventory.py` lists what Claude Code loads into a project's context, so you can see what costs tokens and what shadows what. Run it from the project (Python 3, standard library only, no install):

```text
python3 scripts/skills_inventory.py --project .
```

It prints one JSON object on stdout with the lists `skills`, `plugins`, `agents`, `mcp_servers`, `connectors`, `doubles`, `stale` and `unreadable`. Each item carries its `source`, `name`, `description`, `est_tokens` (name plus description characters divided by four, capped at the 1,536-character listing cap; about 1,000 for a local server and 350 for a connector, both estimates) and `plugin_id`.

What it reads, and nothing else:

- Personal skills and user agents in `$CLAUDE_CONFIG_DIR` (default `~/.claude`), project skills (Boost's copies included) and project agents in `.claude/`.
- Enabled plugins: `enabledPlugins` of the user, project and local settings (local over project over user) matched against `plugins/installed_plugins.json`, with each plugin's skills, agents and servers.
- MCP servers: user and local scope from `~/.claude.json` (for a custom `CLAUDE_CONFIG_DIR`, from `.claude.json` inside that directory), the project's `.mcp.json` and plugin servers. A server is described by its transport and command name or host only, never arguments, headers, URL paths or queries, or environment values. The claude.ai connectors come from the connectors recorded as ever connected.

It flags doubles (a personal skill with the name of a project skill, where the personal one wins; a user or project agent named like one of the pack's agents, which shadows the plugin's agent) and, when the pack plugin is installed, a plugin older than the latest release, or, before the first release, a commit that is not the head of `develop`. The lookup runs `gh api` (plain HTTPS only when `gh` is not installed); when it fails the entry says the check was skipped. `--offline` skips the lookup. A file it cannot parse is named under `unreadable` and the rest is still listed; the exit code is 0 whenever the inventory ran.

Each server also carries a `state`: `disabled` (named in `disabledMcpjsonServers` of any settings file, or in the project's `disabledMcpServers` in the `.claude.json` it reads), `unapproved` (a `.mcp.json` server that neither `enabledMcpjsonServers` nor `enableAllProjectMcpServers` approves) or `enabled`. `est_tokens` is the cost when the server loads; `state` says whether it loads now.

It reads `enabledPlugins` from the user, project and local settings files only: plugins switched on or off by managed or policy settings are not seen. A server's transport is shown only when it is `stdio`, `http`, `sse` or `ws`, and a leading `NAME=value` in a command is never printed.

The script writes no file and keeps no cache.

### Trimming the context

The `laravel-project-setup` skill (ask Claude Code to trim this project's context, after `claude-skills:setup`) turns the inventory into choices. Run its scripts on the host, never inside DDEV, since they read your own `~/.claude` and `~/.claude.json`. `scripts/context_write.py --propose` lists the personal skills and plugins that could be hidden and every MCP server and claude.ai connector with its cost; Claude proposes the ones that look unrelated to the project and asks which MCP servers to deny. Nothing is written without your yes.

What it writes, and nothing else:

- The project's `.claude/settings.local.json` (through a symlink, to its target), merged with what is there after a timestamped backup beside it (a link that leads into user settings, `.claude.json`, the shared `.claude/settings.json`, the managed folder or the project's `.mcp.json` is refused, and so is a file that changed between the read and the write, in which case every file already written in that run is restored from the bytes read and the message names what was rolled back): `skillOverrides` set to `"off"` for skills, `enabledPlugins` set to `false` for whole plugins, `disabledMcpjsonServers` for a server from the project's `.mcp.json`, and `deniedMcpServers` (`{"serverName": ...}`) for every other server. A plugin server is denied only by its plugin-qualified name, `plugin:<plugin>:<server>`. A `deniedMcpServers` entry is a hard block for the project, so deny only what it never needs. A file that is not a JSON object is refused.
- A record of what it wrote, `.claude/.laravel-claude-skills-context.json`, so a rerun (`--status`) lists what was added since the last run and lets you lift one hiding or denial; a lift removes that key and never writes `true`, and an entry it did not write is never lifted. Keep the record and the backups (`.claude/settings.local.json.*.bak`) out of git, for example in the file `git rev-parse --git-path info/exclude` names; the skill does that for you.
- On your pick only, a `chrome-devtools` entry in the project's `.mcp.json` with the `command` and `args` of the browser server you choose, copied exactly as they are (check them first: a flag such as `--user-data-dir` comes along), because the pack's agents match that exact name. The script refuses a pick that was not offered. `.mcp.json` is usually committed and shared with the team.

Items your user or managed settings already turn off are listed as "off by your user or team settings" and never re-enabled or lifted. Managed settings are read, read-only, from `managed-settings.json` and the `managed-settings.d/*.json` drop-ins in the system folder (`/Library/Application Support/ClaudeCode` on macOS, `/etc/claude-code` on Linux and WSL, `C:\Program Files\ClaudeCode` on Windows; see https://code.claude.com/docs/en/managed-settings.md); `--managed-dir <folder>` reads another folder. MDM profiles, the Windows registry and server-managed settings are not files and are not read. To skip the claude.ai connectors without a hard block, start Claude Code with `ENABLE_CLAUDEAI_MCP_SERVERS=false`; `disableClaudeAiConnectors` is never written, because nothing can turn it back on. Servers named `laravel-boost` and `chrome-devtools*` are kept by default.

## Outside builders

A slice can also be built by a program other than `laravel-builder`: a local AI, a script or a team tool. Name them under `builders` in `.ai/skills-profile.json` and ask Claude Code to build the slice with the `laravel-gated-build` skill. The gate writer still commits the gate first; each builder, in the profile's order, is called as `<command> <brief-file> <handback-file>`, gets the same brief and writes a hand-back; both lock checks, the hand-back check (`scripts/handback_check.py`), your own gate run and `laravel-review-checker` cover its result, with at most 3 rounds per builder. A builder that exits 3 (unavailable), fails or outlives its `timeout_minutes` hands over to the next one, and `laravel-builder` builds the slice from the same brief when none of them succeeds. The build never stops silently: the report names every builder tried and how it ended.

The commands come from the repository, so the gated build prints each one as `<name>: <command> (timeout <n> min)` and runs none of them until you say yes to that list; a request that names every command exactly counts as the yes. Your yes is kept once per machine, outside the repository (`~/.config/laravel-claude-skills/trusted-builders.json`): a builder you confirmed is marked `(trusted)` and runs without asking, unattended runs included, until its name, command, timeout or the repository file it runs changes (a task runner such as `make` is marked `(runs repo code)`); `scripts/builder_trust.py remove --root <project root> --name <name>` revokes it, and a trust file inside the project is ignored. Without a yes, or in an unattended run, a builder that is not trusted is skipped with `Skipped: <name> (not confirmed)`, and `laravel-builder` builds the slice when none is left. A builder whose name is not plain letters, digits, `.`, `_` and `-` (at most 64), or whose command holds a Unicode control, format or separator character, is skipped and reported. A builder that changes the test configuration (`phpunit.xml`, `phpunit.xml.dist`, `tests/Pest.php`, `tests/TestCase.php`, `.env`, `.env.testing`, `testbench.yaml`, `config/database.php` and the phpunit bootstrap file (unless it is under `vendor/`)) is disqualified before the gate runs on its code; a suite that is not isolated and wipes its database (a wiping trait, or `migrate:fresh`, `migrate:refresh`, `migrate:reset` or `db:wipe`) runs no builder at all, and a builder that adds such a test is disqualified.

The protocol is in [docs/outside-builders.md](docs/outside-builders.md) and the brief and hand-back formats in [docs/brief-format.md](docs/brief-format.md), written for any builder, not only Claude.

A builder's hand-back ends with exactly one `Learnings: <text> | none` line, what it learned that the brief or the rules did not say, or `none`; the hand-back check refuses a hand-back without it, with two, or with the line anywhere but last.

## Evals and the benchmark

`sh scripts/check.sh` is the package's deterministic gate, with no model calls: besides the skill, agent and symbol checks it holds a lexical routing baseline for the skill listings and checks the facts every behavior case pins. The AI evals run only at release time: `python3 scripts/release_evals.py --dry-run` shows which behavior cases and trigger queries depend on what changed since the last tag, and a run without `--dry-run` spends your Claude Code seat on exactly those, stopping at the first usage-limit message as an error (exit 3) rather than scoring it as a failure.

`evals/benchmark/run --builder <command>` runs six fixed Laravel 13 tasks on the fixture app with any builder that follows the outside-builder protocol, and reports per task whether it passed, the rounds it used and the time it took, so a change to a builder or an agent can be compared before and after. How to run each tier, and what the output means, is in [docs/evals.md](docs/evals.md).

## Contributing and releases

How to write a changelog entry, the domain subheaders and the release steps are in [docs/contributing.md](docs/contributing.md). `bash scripts/release.sh <version>` prepares a release: it refuses a version whose changelog section has no valid `### Highlights` block or whose checks fail, and otherwise dates the section's heading; it never commits, tags or pushes. The same run moves every unbuilt Should requirement to `ROADMAP.md`, under `## Unbuilt Shoulds` with its `future-feature` issue: pass `--shoulds FILE` (one `R<n> | <title> | <issue url>` per line), or let it scan the specs for Shoulds marked `(not built in <version>: #<n>)`; a Should whose issue is already listed is skipped. `--dry-run` prints what it would move and changes no file. Pushing the `v<version>` tag publishes the GitHub release from that section, ending with a line on how to sponsor the pack.
