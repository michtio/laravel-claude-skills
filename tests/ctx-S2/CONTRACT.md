# Gate contract: skills inventory

Slice S2 of the context-optimisation spec (`internal-docs/specs/2026-11-30-context-optimisation/`). R1, R2, R3 and AC1 to AC4.

The gate is written before the builder starts. The builder implements `scripts/skills_inventory.py` to this contract and never edits the gate files below, the fixtures or `tests/Support/InventoryHarness.php`; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer.

Run, from the repo root:

```
ddev exec vendor/bin/pest --filter=Inventory
sh scripts/check.sh
```

39 tests: `SkillsInventoryTest.php` 19 (AC1, AC2), `SkillsInventoryDoublesTest.php` 8 (AC3), `SkillsInventoryStaleTest.php` 12 (AC4, with datasets). Groups carry `Inventory`, the R id and the AC id (`--group=AC3`).

## 1. Layout facts the fixtures mirror

Read from the Claude Code docs and, read-only, from a real config dir on the author's machine (no secret printed).

- Plugin manifest and component layout, `.mcp.json` at the plugin root or inline `mcpServers` in `plugin.json`, names namespaced under the plugin: https://code.claude.com/docs/en/plugins-reference
- MCP scopes: user in `~/.claude.json` `mcpServers`, local in `~/.claude.json` `projects.<project path>.mcpServers`, project in `.mcp.json`; plugin servers register as `plugin:<plugin>:<server>`; connectors have display names such as `claude.ai Slack`: https://code.claude.com/docs/en/mcp
- Settings files (`~/.claude/settings.json`, `.claude/settings.json`, `.claude/settings.local.json`, local above project above user), `CLAUDE_CONFIG_DIR`: https://code.claude.com/docs/en/settings
- Not in the docs, taken from the real config dir: `<config>/plugins/installed_plugins.json` is `{"version": 2, "plugins": {"<name>@<marketplace>": [{"scope", "projectPath" (project and local scope), "installPath", "version", "gitCommitSha", ...}]}}`; a plugin whose manifest has no `version` is recorded with the first 12 characters of the commit as `version`; `~/.claude.json` has `claudeAiMcpEverConnected`, a list of connector display names (`"claude.ai Gmail"`).
- Fixtures: `tests/Context/fixtures/inventory/main/{home,project}` (personal skills with one link to Boost's project copy, project skills, user and project agents, one enabled and one disabled plugin with an old version dir beside it, `.claude.json` with a user server, a local server, another project's local server and two connectors, `.mcp.json` with `laravel-boost`), `scopes/{home,project}` (plugins enabled in user, project and local settings), `gh/{offline,release,develop}/gh` (stub `gh`). `__HOME__` and `__PROJECT__` in a fixture JSON file are filled with the copy's real paths when the harness copies the fixture.

## 2. How the script is run

`python3 -I scripts/skills_inventory.py --project <project root>`, cwd the project, environment only `HOME`, `CLAUDE_CONFIG_DIR` (`<home>/.claude` by default) and `PATH` (the stub `gh` directory first). No other flag is needed. JSON on stdout and nothing else; diagnostics on stderr. Exit 0 whenever the inventory ran, including with unreadable files and a skipped lookup. It writes no file (no cache either; the plan's 24-hour cache is dropped by R1's "read-only", see section 6). The tests copy a fixture into a fresh directory under the real temp path, hash every path of the copy and of `tests/Context/fixtures/inventory/` before and after, and fail on any difference (`changed`).

The `.claude.json` file: when `CLAUDE_CONFIG_DIR` is the default `<home>/.claude`, it is `<home>/.claude.json`; for any other `CLAUDE_CONFIG_DIR` it is `<CLAUDE_CONFIG_DIR>/.claude.json` and `<home>/.claude.json` is never read (ruled 2026-12-02; the test uses `<home>/.claude-custom` with a decoy `<home>/.claude.json`).

## 3. JSON shape

One object with exactly these lists, each always present (an empty list when there is nothing): `skills`, `plugins`, `agents`, `mcp_servers`, `connectors`, `doubles`, `stale`, `unreadable`.

Every item of the first five lists has exactly these keys:

| Key | Value |
|---|---|
| `source` | skills: `personal`, `project`, `plugin`; plugins: the settings scope that wins for the plugin: `user`, `project`, `local`; agents: `user`, `project`, `plugin`; servers: `user`, `local`, `project`, `plugin`; connectors: `claude.ai` |
| `name` | skills and agents: the frontmatter `name`, else the file or directory name; a plugin's skills, agents and servers are prefixed `<plugin>:` (agents, skills) or `plugin:<plugin>:` (servers); plugins: the manifest `name`; connectors: the display name as recorded (`claude.ai Gmail`) |
| `description` | skills, agents: frontmatter `description`; plugins: manifest `description`; servers: `<type>: <command>` for a command server (`stdio: node`) and `<type>: <host>` for a URL server (`http: api.example.test`), never arguments, headers, a path, a query or an env value; connectors: non-empty text containing `ever connected` |
| `est_tokens` | positive integer. Skills (and agents, same formula): `floor(min(len(name) + len(description), 1536) / 4)`; a stdio server: 1000; a connector: 350 (plan AD3: 7K divided by 20); other servers and plugins: any positive integer |
| `plugin_id` | `<name>@<marketplace>` for a plugin and for everything a plugin brings; `null` otherwise |

A plugin item also has `version` (the recorded version). Listed means installed and enabled: a plugin set `false` (after local above project above user), a plugin in the cache but not in `installed_plugins.json`, an old version directory, a directory without `SKILL.md` and another project's local server are never listed.

`unreadable`: a list of `{path, reason}`, `path` the absolute path of the file that could not be parsed (`.../home/.claude.json`, `.../<plugin>/<version>/.claude-plugin/plugin.json`), `reason` non-empty text. An absent file is not unreadable.

`doubles`: a list of `{kind, name, sources, message}`. A skill double: `kind` `skill`, `sources` `["personal", "project"]`, `message` contains `personal shadows the project copy`; both skills stay in `skills`. An agent double: `kind` `agent`, `sources` `["user"]` or `["project"]`, plus `shadows` (the plugin agent, `laravel-claude-skills:<agent>`), `message` contains `shadows the plugin agent` and the plugin agent's name. The pack's seven agent names are the script's only built-in knowledge (no pack plugin has to be installed). A name from one source, and a plugin's own skills or agents, are never doubles: plugin skills are namespaced, so a plugin skill `laravel-pitfalls` beside a personal or project one is not flagged (ruled 2026-12-02).

`stale`: a list of `{plugin_id, kind, installed, latest, command, message}` for the pack plugin `laravel-claude-skills@laravel-claude-skills` only, and only when it is installed and enabled. No lookup and an empty list otherwise.

| `kind` | When | `installed`, `latest` | `message` contains |
|---|---|---|---|
| `release` | the latest release is newer (numeric compare of dotted versions, a leading `v` of the tag dropped) | `1.2.0`, `1.4.0` | both versions and `claude plugin update laravel-claude-skills@laravel-claude-skills` (also in `command`) |
| `develop` | no release exists and the installed commit differs from the head of `develop` | first 12 characters of each sha | `behind the head of develop`, both short shas and the update command (also in `command`) |
| `skipped` | the lookup failed | any | `skipped` |

Nothing is flagged for an equal or newer installed version, or for an installed commit equal to the head.

## 4. The lookup

The script runs `gh api <endpoint>` with no other flag and parses the JSON: `repos/michtio/laravel-claude-skills/releases` (an array, newest first; `[]` when there is no release; the first `tag_name` is the latest) and, when that is empty, `repos/michtio/laravel-claude-skills/commits/develop` (`{"sha": ...}`). A non-zero exit of `gh`, or no `gh`, is the offline case: `skipped`, exit 0, no fallback to another network path. The stubs: `gh/release` answers the first endpoint with one release whose tag is `$STUB_GH_TAG`, `gh/develop` answers `[]` and then `{"sha": "$STUB_GH_HEAD"}` (default `fedcba9876543210fedcba9876543210fedcba98`), `gh/offline` fails every call.

## 5. Tests, criteria and red reasons

All 39 are red today with `scripts/skills_inventory.py` missing: the script run exits 2 with empty stdout, so each test fails on its first assertion (exit code, `null` JSON, or an empty list against the expected set). Passability was shown on a throwaway copy of a minimal script outside the clone: 19, 8 and 12 pass.

| File | Tests | Criteria |
|---|---|---|
| `tests/Context/SkillsInventoryTest.php` | ships the script; one JSON object with the eight lists; exact skill, plugin, agent, server and connector sets; every item carries the five keys; descriptions from frontmatter through a link; skill cost formula and cap; server description and cost; no secret in the output; nothing stale or unreadable on a clean machine; plugins across the three settings scopes; `.claude.json` inside a custom `CLAUDE_CONFIG_DIR` with a decoy in the home; unreadable `~/.claude.json`; broken plugin manifest; no file written (broken case, clean case) | R1, AC1, AC2 |
| `tests/Context/SkillsInventoryDoublesTest.php` | skill double with the spec's wording; both copies still listed; user agent double with the shadowed plugin agent; project agent double; no false doubles; a plugin skill with a borrowed bare name is not a double; no doubles once the files are gone; no file written | R2, AC3 |
| `tests/Context/SkillsInventoryStaleTest.php` | release flag with both versions and the command; numeric version compare (4 cases); develop flag; develop up to date; offline skipped; no pack plugin, no lookup; no file written for each lookup result (3 cases) | R3, AC4 |

## 6. Rulings and open points

- Ruled 2026-12-02: no lookup cache (R1 and AC2 win over plan AD5); a custom `CLAUDE_CONFIG_DIR` keeps its own `.claude.json`; connectors come from `claudeAiMcpEverConnected` and say `ever connected`; a bare-name match with a plugin skill is not a double; "installed commit behind develop" means "differs from the head".
- A plugin with a broken manifest is named in `unreadable`; whether its skills are still listed is not pinned.
- The plan's `--offline` flag is not tested: offline is the stub failing.
