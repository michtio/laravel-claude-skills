# Gate contract: propose, ask and write

Slice S3 of the context-optimisation spec (`internal-docs/specs/2026-11-30-context-optimisation/`). R4 to R9, R13, R18, R20 and AC5 to AC7, AC9 to AC11, AC15, AC19, AC20, AC21 (AC8 is the live check, see section 7).

The gate is written before the builder starts. The builder implements `scripts/context_write.py`, the Boost skill `resources/boost/skills/laravel-project-setup/SKILL.md`, and the setup report lines (`src/Console/SetupCommand.php`, `McpPlanner` or `SetupOutput`) to this contract and never edits the gate files below, the fixtures or `tests/Support/ContextWriteHarness.php`; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer.

Run, from the repo root:

```
ddev exec vendor/bin/pest --filter=ContextWrite
ddev exec vendor/bin/pest --filter=Setup
sh scripts/check.sh
```

`--filter=ContextWrite`: 52 tests (45 plus the 7 of `ContextWriteBrowserTest.php`, section 8). `--filter=Setup` runs the existing setup suite plus `tests/Setup/SetupContextTest.php` (11 tests) and the skill test named after `laravel-project-setup`. Groups carry `ContextWrite` or `Setup`, the R id and the AC id (`--group=AC7`).

## 1. Acceptance criteria, verbatim

- **AC5 (R4)** Given the AC1 machine, when the step proposes, then the non-Laravel plugin and unrelated personal skills are proposed, the pack's skills, its plugin and Boost's skills are not; given the answer "no", nothing is written; given "yes", `.claude/settings.local.json` gains exactly the proposed `skillOverrides` and `enabledPlugins` entries.
- **AC6 (R5)** Given servers `laravel-boost` (project `.mcp.json`), `chrome-devtools-isolated` (user), a plugin server, a user server `figma-local` and two connectors, when the step asks, then it lists all six with source, what each is and its cost, marks `laravel-boost` and `chrome-devtools-isolated` as kept, proposes the other four, and with no answer or an answer naming no server writes nothing.
- **AC7 (R6)** Given the person denies the plugin server and one connector and keeps the rest, when the step writes, then `.claude/settings.local.json` holds exactly two `deniedMcpServers` entries in the R10 form, no entry for any kept server, and the hard-block line appeared before the question; given a denied server from `.mcp.json`, then it goes to `disabledMcpjsonServers`.
- **AC8 (R6, R10)** Given the denials written, when a new session starts in the project, then the denied servers' tools are absent and the kept servers' tools are present. (Live check, not a Pest test.)
- **AC9 (R7)** Given `.claude/settings.local.json` as a symlink to a file with other keys, when the step writes, then the link is still a link to the same target, the other keys are unchanged, a timestamped backup exists, and the user `settings.json` and `.mcp.json` are byte-identical; given a target that is not a JSON object, then it refuses, names the file and writes nothing.
- **AC10 (R8)** Given connectors in the inventory, when the step reports them, then it names `ENABLE_CLAUDEAI_MCP_SERVERS=false` and why not `disableClaudeAiConnectors`; and no written file contains `disableClaudeAiConnectors`.
- **AC11 (R9)** Given a project with earlier hidings and denials and a skill added since, when the step reruns, then it lists the new skill and every current hiding and denial; given the person lifts the connector's denial, then only that entry is removed and the next session has the connector again (with connectors on in that shell).
- **AC15 (R13)** Given a project `.mcp.json` with Boost's server named `boost`, when the setup runs, then it prints that the pack's agents expect `laravel-boost` and the rename.
- **AC19 (R18)** Given user settings with the Mailchimp plugin `false`, a skill `name-only` and a `deniedMcpServers` entry, when the step proposes, asks and writes (yes to everything), then none of those three is proposed, re-enabled or lifted, they are listed as "off by your user or team settings", the user settings file is byte-identical, and the written `.claude/settings.local.json` holds only new hides and denies; given an existing local entry the step did not write, then a rerun does not offer to lift it.
- **AC20 (R19)** Given browser servers named `chrome-devtools-isolated` and `chrome-devtools-signed-in` and none named `chrome-devtools`, when setup runs, then it offers to add a project `chrome-devtools` entry, lists both servers to pick from, writes nothing without a yes, and on a yes naming the isolated one writes a `.mcp.json` entry with that server's command under the name `chrome-devtools`; given a `chrome-devtools` server already present, then it offers nothing.
- **AC21 (R20)** Given no `gh` on PATH, when setup runs, then its report offers to install `gh` with the platform's command and installs nothing without the person's yes; given the person declines, when the inventory runs, then it uses the HTTPS lookup and says so.

## 2. The deny entry form asserted

The form is the one the S1 record proved: `internal-docs/spikes/2026-11-30-mcp-matching.md` (Claude Code 2.1.332, `scripts/probe_mcp_matching.sh`), "Reading" section and probe table:

- `deniedMcpServers` entry: exactly `{"serverName": "<name>"}` (one key).
- a plugin server only by its plugin-qualified name `plugin:<plugin>:<server>` (the bare key blocks nothing); the inventory already names plugin servers that way (`plugin:notes-kit:notes-index`);
- a user or local server by its key (`figma-local`, `scratch-api`); a connector by its display name (`claude.ai Gmail`);
- a server whose inventory `source` is `project` (from the project's `.mcp.json`) goes to `disabledMcpjsonServers` as its bare name, never to `deniedMcpServers` (decisions log 2026-11-30).
- skills: `skillOverrides: {"<name>": "off"}`; plugins: `enabledPlugins: {"<id>": false}`; a lift removes the key and never writes `true`.

## 3. The interface the tests pin (names chosen by the gate writer; behavior values are from the criteria)

Run as `python3 -I scripts/context_write.py --project <root> <mode>`, cwd the project, environment only `HOME`, `CLAUDE_CONFIG_DIR` (`<home>/.claude`) and `PATH`; stdlib only. The inventory file is the saved stdout of `scripts/skills_inventory.py` (S2 shape, `tests/ctx-S2/CONTRACT.md`).

| Mode | Arguments | Result |
|---|---|---|
| propose | `--propose --inventory <file>` | read-only; stdout one JSON object, exit 0: `candidates` `{skills: [name], plugins: [plugin_id]}`; `servers` `[{name, source, description, est_tokens, kept, proposed}]` (every server and connector of the inventory that user settings do not already turn off; `kept` xor `proposed`); `enabled_est_tokens` (sum of `est_tokens` of `mcp_servers` whose `state` is `enabled`; connectors carry no state and are not in the sum); `off_by_higher` `{skills: [name], plugins: [id], servers: [name]}` (sorted) |
| status | `--status --inventory <file>` | read-only; stdout one JSON object, exit 0: `added` `{skills, plugins, servers}` (names in the inventory that the record's baseline did not hold), `hidden` `{skills, plugins}` (what the script hid and can lift), `denied` `[{name, source}]` (what it denied and can lift) |
| apply | `--choices <file> [--inventory <file>]` | choices JSON object: `skills_off` `[name]`, `plugins_off` `[id]`, `deny_servers` `[{name, source}]` (`source` as in the inventory: `project`, `user`, `local`, `plugin`, `claude.ai`), `lift` `[{kind: skill\|plugin\|server, name}]`; every key optional. With `--inventory` the record keeps that inventory's names as the baseline of `added`. Nothing chosen: exit 0 and no file written at all (no record, no backup). |

- `candidates.skills`: personal skills only (`skillOverrides` does not apply to plugin skills; project skills are Boost's or the project's), minus the pack's own skill names (`laravel-gated-build`, `laravel-package-verdicts`, `laravel-pitfalls`, `laravel-project-setup`), minus every skill user settings turn off (`skillOverrides` value `off`, `user-invocable-only` or `name-only`). `candidates.plugins`: the inventory's enabled plugins minus the pack plugin (`laravel-claude-skills@...`) and minus any plugin user settings set `false`. Candidates are eligibility; which of them are unrelated is the model's judgement from the descriptions (skill text).
- `kept`: `laravel-boost`, and the browser server `chrome-devtools-isolated` (AC6); every other server is `proposed`. Only AC6's machine is pinned (see section 7).
- `off_by_higher` reads the user's `settings.json` under `CLAUDE_CONFIG_DIR` read-only: `skillOverrides`, `enabledPlugins` set `false`, `deniedMcpServers` `serverName`s and `disabledMcpjsonServers`.
- The record is `.claude/.laravel-claude-skills-context.json` (plan AD6), a JSON object; its content is the builder's. A `lift` entry that is not in the record is left in the file.
- Writes: only `.claude/settings.local.json` (through a symlink, to its target), merged key by key with what is there; a timestamped backup of the target beside it (a file whose name starts with the target's name and holds a date of 8 digits or a 10-digit epoch) before the write, when the file existed; the record file. A file that is not a JSON object (a list, a string, broken JSON) is refused: non-zero exit, the output names `settings.local.json`, no path of the sandbox changes.
- Every apply, status and propose test hashes the whole sandbox (user settings, `~/.claude.json`, `.mcp.json`, plugin cache, the project's other files) and the fixture directories before and after; `ContextWriteHarness::outside()` fails any change outside the settings file, a backup beside it and the record.
- Skill text: one line (paragraph or bullet) carries all of a rule's words, case-insensitive. Patterns are in `tests/Context/ContextWriteSkillTest.php`. The question line must contain `which`, `MCP servers`, `deny` and a `?`; the hard-block line (`deniedMcpServers`, `hard block`, `this project`, `never need(s)`) must come before it; no line may name `disableClaudeAiConnectors` without a negation.
- Setup report (`claude-skills:setup`, `--check` and `--yes`): AC15 needs a line with `agents`, `expect` and `laravel-boost`, and a line with `rename`, the old name in quotes or backticks (`` `boost` ``) and `laravel-boost`; Boost's server is found by its command (`boost:mcp` in its args), not by name; nothing is printed for a server already named `laravel-boost` or for a `boost` server that does not run `boost:mcp`. AC21 needs a line with `gh`, `install` and an install command (`brew install gh` on macOS; `apt install gh`, `apt-get install gh`, `dnf install gh`, `yum install gh`, `pacman -S github-cli`, `zypper install gh`, `winget install`, `scoop install gh`, `choco install gh` elsewhere), and no installer (`brew`, `apt`, `sudo` and the rest, stubbed on the test PATH) invoked, with `--check` and with `--yes` (the plan's yes is not a yes to installing `gh`); no such line when a `gh` is on PATH. One more line carries `python3` and `skills_inventory.py` (the host command).

## 4. Tests, criteria and red reasons

| File | Tests | Criteria | Red today because |
|---|---|---|---|
| `tests/Context/ContextWriteProposeTest.php` | 9: script ships; candidates on the AC1 machine with the pack installed; enabled-only sum; six servers with kept and proposed; off by user settings (the AC19 machine); three skill settings (dataset); `.mcp.json` server disabled by user settings | R4, R5, R18; AC5, AC6, AC19 | `scripts/context_write.py` missing: exit 2 (first test: file missing) |
| `tests/Context/ContextWriteApplyTest.php` | 14: AC5 write; nothing chosen writes nothing (2); AC7 plugin server and connector; user and local server; `.mcp.json` server; merge; symlink; refusal (3); record; no `disableClaudeAiConnectors`; yes to everything on the AC19 machine | R4 to R8, R18; AC5, AC7, AC9, AC10, AC19 | script missing: exit 2 |
| `tests/Context/ContextWriteRerunTest.php` | 6: status after a first run and a new skill; lift connector; lift skill and `.mcp.json` denial; lift plugin; entries it did not write are not listed or lifted (2) | R9, R18; AC11, AC19 | script missing: exit 2 on the first run |
| `tests/Context/ContextWriteSkillTest.php` | 15: the skill exists, proposal rules, question, list, hard-block before question, deny forms, connector note, no `disableClaudeAiConnectors` suggestion, rerun and lift, off by user or team settings, host | R4 to R9, R18; AC5 to AC7, AC10, AC11, AC19 | `resources/boost/skills/laravel-project-setup/SKILL.md` missing |
| `tests/Context/ContextWriteGhFallbackTest.php` | 1: inventory without `gh` on PATH goes to `api.github.com` over HTTPS (a proxy socket of the test) and says HTTPS | R20; AC21 | green by design (S2 already does it, ruled 2026-12-02) |
| `tests/Setup/SetupContextTest.php` | 11: AC15 rename (4 forms), three negatives, `gh` offer (2), no offer with `gh`, host command line | R13, R20, R4; AC15, AC21 | the report has none of these lines |

Green by design today (they keep existing behavior and guard against over-reporting): the HTTPS fallback test, the three "says nothing about a rename" tests, "offers nothing when gh is on PATH".

## 5. Passability

Shown on throwaway minimal files (a 130-line `context_write.py`, a minimal `SKILL.md`, three lines in `SetupCommand::handle()` in a scratch worktree): ContextWrite 45 of 45 (Propose 9, Apply 14, Rerun 6, Skill 15, GhFallback 1), SetupContext 11 of 11. The scratch files lived under the git-ignored `internal-docs/`, because the DDEV container sees only the project mount; they are removed.

## 6. Constraints on the builder

- `scripts/context_write.py` ships in the Composer dist, Python 3.9+, stdlib only, no network, no `gh`.
- The AC8 live deny form must stay the S1 one; `scripts/check.sh` must stay green (no em dash, US spelling, no attribution, deny-list).
- The skill text stays one rule per line (long lines are fine); keep `disableClaudeAiConnectors` only in refusing sentences.

## 8. AC20 (R19), added to the gate by ruling 2026-12-02

`tests/Context/ContextWriteBrowserTest.php`, 7 tests, fixture overlay `fixtures/write/browsers` (user servers `chrome-devtools-isolated` and `chrome-devtools-signed-in`). Interface, consistent with section 3:

- `--propose` also prints `browser`: `{offer: bool, pick_from: [{name, source}]}`. `offer` is true when no server is named `chrome-devtools` and at least one server whose name starts with `chrome-devtools` exists; `pick_from` lists those servers (both here). False otherwise (a `chrome-devtools` server present, or no browser server).
- The choices file takes `browser_server`: the picked server's name. With no pick nothing is written. With a pick the script adds `mcpServers.chrome-devtools` to the project's `.mcp.json` with that server's `command` and `args`, read from its definition in the user's `~/.claude.json` (the inventory hides args); other `.mcp.json` entries stay. It is the only write besides the settings file, its backup and the record, and the signed-in server is copied only when named. The tests hash everything else.
- Skill text: one line with `offer`, `chrome-devtools`, `.mcp.json` and `yes`; one line with `never`, `signed-in` or `persistent`, and `unless`/`picks`/`names`.
- Red: script and SKILL.md missing (exit 2; skill file missing). Passability on a throwaway stub: 7 of 7.
- Per ruling 4 the `gh` check and offer live in the Claude-facing step (host); the DDEV report only names the host command, which `SetupContextTest` already pins; the yes path stays manual.

## 7. Open points for the orchestrator (not invented, not gated)

1. **`kept` rule.** AC6 marks `chrome-devtools-isolated` kept, but R11 and the S1 proof make agents match only the exact `chrome-devtools` (and the official plugin's qualified name); `-isolated` and `-signed-in` match nothing. AD7 says kept is "the browser form S1 proves". Only AC6's machine is pinned; the rule for `chrome-devtools-signed-in` and others is the builder's, to be ruled.
2. (Resolved: AC20 added, section 8; AC6 `kept` is about deny proposals.)
3. **Team settings.** R18 and AD7a name user and managed settings; a shared `.claude/settings.json` (team, committed) is not read for off items and is not tested.
4. **Where `gh` is checked.** The setup report runs inside DDEV, where the host's `gh` is not on PATH, so an in-container check offers an install the host may not need. The test builds the PATH itself and cannot tell the builder how to reach the host; the yes path (installing on a yes) is not gated.
5. **Interface names** (`--propose`, `--status`, `--inventory` baseline on apply, `candidates`, `enabled_est_tokens`, the `lift` shape) are the gate writer's choice, since the plan fixes only `--project`, `--choices` and the four choice keys.
6. **AC8 and AC11 live** (a new session without the denied tools, connector back after the lift) are not Pest tests; per the decisions log (2026-12-02) the manual check moved to after the first package build and stays a release condition for 1.0.0.
