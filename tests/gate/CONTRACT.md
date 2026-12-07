# Gate contract, slice S1 (laravel-layer)

Requirements: R3, R15, R19. Acceptance criteria: AC4, AC19, AC7. Architecture: AD1 to AD3, AD10 in `internal-docs/specs/2026-11-26-laravel-layer/plan.md`.

The gate is written before the builder starts. The builder implements to this contract and never edits `tests/gate/` or `evals/fixtures/`. A change to the gate goes back to the gate writer.

Run from the repo root:

```
python3 -m unittest discover -s tests/gate   # unit gates, no DDEV, no network
sh scripts/check.sh                              # the package quality gate
bash tests/gate/fixture-app.sh               # fixture-app gate, needs DDEV
```

## 1. Tool interfaces (ported from `craftcms-claude-skills`)

Every check takes `--root DIR`, default the repo root. Under a root, skills live in `DIR/resources/boost/skills/<name>/SKILL.md` and agents in `DIR/agents/*.md`. A missing `agents/` or `resources/boost/skills/` directory means nothing to check there (exit 0 for that part).

### `python3 scripts/agent_budget.py [--root DIR]` (standard library, Python 3.9+)

Prints one line per agent (`ok  ` or `FAIL`) and a summary line. Exit 0 when no agent fails, exit 1 otherwise. Rules, with the exact substring each failure message contains:

| Rule | Message substring |
|---|---|
| Agent file plus its `skills:` preloads over 48 KB (checker 16 KB) | `over 48 KB` |
| `Agent` in `tools:` and no line matching `At most N agents per run` or `... per review` | `Agent tool without an 'At most N agents per run\|review' line` |
| Cap N above 5 | `cap above 5` |
| File name ending `-checker` or `-gate-writer` with `Agent` in `tools:` | `must not have the Agent tool` |
| Read-only agent (file name contains `planner`, `reviewer`, `checker` or `gate-writer`) whose `disallowedTools:` does not name `mcp__laravel-boost__tinker` | `must disallow mcp__laravel-boost__tinker` |
| Planner, reviewer, checker or gate writer without `Agent` in `disallowedTools:` and without a `tools:` allowlist that omits `Agent` (it would inherit Agent). Checker and gate writer | `must not have the Agent tool` |
| Same, planner and reviewer | `must disallow Agent` |
| Agent file without a closing `---` frontmatter fence | `no frontmatter` |
| Reviewer or checker with `effort` xhigh, quotes stripped (`"xhigh"` counts); message as in the ported tool | `reviewer agents use effort high, not xhigh` |
| Same agents whose `disallowedTools:` does not name `mcp__laravel-boost__record-rule` (it writes `.ai/rules`) | `must disallow mcp__laravel-boost__record-rule` |
| Planner, reviewer or checker whose `disallowedTools:` lacks `Write`, `Edit` or `NotebookEdit` | `must disallow Write, Edit, NotebookEdit` |

The gate writer writes tests, so it is exempt from the Write/Edit/NotebookEdit rule only, and must disallow tinker and record-rule like the others. **How Agent is detected.** The Agent tool counts in every form: `Agent`, `Agent(...)` with a restriction (commas inside the parentheses included), and the old name `Task` or `Task(...)`. Inline lists (`tools: Read, Agent(a, b)`) and block lists both count, and block items may start at column 0 (`- Agent`).

**Inheritance.** An agent with no `tools:` line inherits every tool, Agent included (plan AD3). So a planner, reviewer, checker or gate writer needs `Agent` in `disallowedTools` (or a `tools:` allowlist without it), and any other agent without a `tools:` line needs the cap line unless it disallows Agent.

**Role markers** (`-checker`, `-gate-writer`, and planner, reviewer, checker, gate-writer for the read-only rules) apply to both the file stem and the frontmatter `name:`. `effort` values are compared with quotes stripped.

An agent with no Agent tool, stated or inherited, has cap 0. Reviewer and checker agents never use `effort: xhigh` (as in the Craft tool). Tool access is by `disallowedTools` (AD3); agents in this package declare no `tools:` list naming a Boost tool.

### `bash scripts/validate-skills.sh [--root DIR]` (ruby, as in the Craft tool)

Validates every `DIR/resources/boost/skills/*/SKILL.md`: strict YAML frontmatter, known keys only, `name` equals the directory and is 1 to 64 chars of lowercase letters, digits and hyphens, `description` 1 to 1024 chars, listing (`description` + `" - "` + `when_to_use`) at most 1300 chars, body at most 12 KB. The Craft-only version-script checks are dropped. Exit 0 or 1. Message substrings:

| Rule | Message substring |
|---|---|
| Body over 12 KB | `SKILL.md body is` and `max 12288` |
| Listing over 1300 | `description + when_to_use is` and `max 1300` |

### `sh scripts/check.sh`

Runs every gate and exits 0 only when all pass. It defines `gate`, `must_fail` and `grep_ok` helpers as in the Craft pack. For S1 it runs `validate-skills.sh` and `agent_budget.py` on the repo, then one `must_fail` self-test per bad fixture, and a `gate` on the valid fixture. Each self-test line begins with `must_fail`, and names its fixture path (`evals/fixtures/<name>`) on the same line, so a checker that stops checking turns CI red. Later slices append their gates.

## 2. Fixtures (`evals/fixtures/`)

Each is a minimal tree. Each must-fail fixture violates exactly one rule.

| Fixture | Command (from repo root) | Exit |
|---|---|---|
| `agent-no-cap` | `python3 scripts/agent_budget.py --root evals/fixtures/agent-no-cap` | 1 |
| `agent-checker-with-agent` | `python3 scripts/agent_budget.py --root evals/fixtures/agent-checker-with-agent` | 1 |
| `agent-gate-writer-with-agent` | `python3 scripts/agent_budget.py --root evals/fixtures/agent-gate-writer-with-agent` | 1 |
| `agent-cap-6` | `python3 scripts/agent_budget.py --root evals/fixtures/agent-cap-6` | 1 |
| `agent-readonly-tinker` | `python3 scripts/agent_budget.py --root evals/fixtures/agent-readonly-tinker` | 1 |
| `agent-readonly-record-rule` | `python3 scripts/agent_budget.py --root evals/fixtures/agent-readonly-record-rule` | 1 |
| `agent-restricted-agent-no-cap` | `python3 scripts/agent_budget.py --root evals/fixtures/agent-restricted-agent-no-cap` | 1 |
| `agent-task-alias-no-cap` | `python3 scripts/agent_budget.py --root evals/fixtures/agent-task-alias-no-cap` | 1 |
| `agent-column0-list-no-cap` | `python3 scripts/agent_budget.py --root evals/fixtures/agent-column0-list-no-cap` | 1 |
| `agent-no-tools-no-cap` | `python3 scripts/agent_budget.py --root evals/fixtures/agent-no-tools-no-cap` | 1 |
| `checker-inherits-agent` | `python3 scripts/agent_budget.py --root evals/fixtures/checker-inherits-agent` | 1 |
| `planner-inherits-agent` | `python3 scripts/agent_budget.py --root evals/fixtures/planner-inherits-agent` | 1 |
| `agent-no-frontmatter` | `python3 scripts/agent_budget.py --root evals/fixtures/agent-no-frontmatter` | 1 |
| `agent-name-field-checker` | `python3 scripts/agent_budget.py --root evals/fixtures/agent-name-field-checker` | 1 |
| `reviewer-effort-xhigh-quoted` | `python3 scripts/agent_budget.py --root evals/fixtures/reviewer-effort-xhigh-quoted` | 1 |
| `skill-body-over-12kb` | `bash scripts/validate-skills.sh --root evals/fixtures/skill-body-over-12kb` | 1 |
| `skill-listing-over-1300` | `bash scripts/validate-skills.sh --root evals/fixtures/skill-listing-over-1300` | 1 |
| `valid` | both commands above with `--root evals/fixtures/valid` | 0 |

Contents: `agent-checker-with-agent` holds `agents/laravel-review-checker.md`; `agent-gate-writer-with-agent` holds `agents/laravel-gate-writer.md`; `agent-readonly-tinker` holds a planner that disallows Write, Edit and NotebookEdit but not tinker; `agent-readonly-record-rule` holds a planner that disallows those and tinker but not record-rule. `valid` holds an orchestrator (cap 3), a planner, a checker, a gate writer and the skill `laravel-pitfalls`, all compliant.

The unit tests check the message substring as well as the exit code, so a fixture cannot pass by crashing.

## 3. Package skeleton assertions (unit tests)

- `.claude-plugin/plugin.json`: valid JSON, no `skills` key, `agents` is a non-empty list of paths ending `.md` (AD2, AD1). `claude plugin validate .` passing is a manual gate for the builder.
- `.claude-plugin/marketplace.json`: valid JSON.
- `composer.json`: name `michtio/laravel-claude-skills`; `laravel/boost` constraint `^2.5` in `require` or `require-dev`.
- `resources/boost/skills/laravel-pitfalls/SKILL.md`: frontmatter with `name: laravel-pitfalls` and a non-empty `description`.
- `.github/workflows/ci.yml`: runs `scripts/check.sh` and `python3 -m unittest discover -s tests/gate`; every `actions/checkout` and `actions/setup-python` is on major v5 or later. Any `@v4` or lower fails; a use without a `@vN` tag fails. The exact major is not pinned: the builder verifies the current ones and cites the releases.

## 4. Fixture-app gate (`tests/gate/fixture-app.sh`, needs DDEV, not a unittest)

Assumes `fixtures/app`: a Laravel app with Boost, its own `.ddev` (PHP 8.4), requiring this package through a Composer path repository. The script runs only `ddev` commands (`ddev start`, `ddev exec`, run from inside the app), never php, composer or npm on the host.

1. Checks `fixtures/app/.ddev/config.yaml` exists and DDEV is installed; otherwise exits 1 with a clear message.
2. Changes into `fixtures/app` (`ddev start` has no `--dir` flag and `ddev exec --dir` only sets the in-container directory), then starts DDEV.
3. Deletes `fixtures/app/.claude/skills/laravel-pitfalls` so the run proves the write.
4. Runs `ddev exec bash -c "php artisan boost:install --guidelines --skills --mcp --no-interaction"` (override with `BOOST_CMD`; the builder documents which command works, `boost:update --no-discover` being the alternative).
5. Asserts `fixtures/app/.claude/skills/laravel-pitfalls/SKILL.md` exists and is non-empty.
6. Prints `PASS` and exits 0, or prints `FAIL: <reason>` and exits 1.

AC4 in S1 covers the stub skill `laravel-pitfalls` only. House style and package verdicts arrive in later slices.

## 5. Spike-notes gate (local only)

`internal-docs/spikes/s1.md` is git-ignored. It must exist and carry three headings, each followed by a line starting `Result:` before the next heading:

1. `Preload of a project skill from a plugin agent`
2. `Boost MCP tool names`
3. `Pest custom presets`

The unit test is skipped when `internal-docs/` is absent (public clones, CI).

## 6. Layout

Tooling lives in `scripts/`, never `bin/`: a root `bin/` goes on the Bash PATH while the plugin is enabled and claude.ai and Cowork refuse such a plugin (https://code.claude.com/docs/en/plugins/manifest-reference, Standard layout). A unit test asserts the repo root has no `bin/` directory.

## LL1. Learnings line enforced, changelog rules and Highlights

Requirements: R1, R17, R18, R19. Acceptance criteria: AC1, AC16, AC17, AC18. Architecture: AD1 and AD2 in `internal-docs/specs/2026-12-03-learning-loop-and-updates/plan.md`. Ported from `craftcms-claude-skills` (`scripts/handback_check.py`, `scripts/highlights_check.py`, `scripts/release.sh`, `.github/workflows/release-validation.yml`). Gate files: `tests/gate/test_ll1_*.py`, `tests/gate/ll1_support.py`, `tests/gate/fixtures/ll1/`. Run: `python3 -m unittest discover -s tests/gate -p 'test_ll1_*.py'`.

### 1. `Learnings:` line (AC1, R1)

`python3 scripts/handback_check.py --brief <brief> <handback>` gains one rule, same exit codes as before (0, 1, 2), one message per problem on stdout:

| Problem | Message substring |
|---|---|
| no `Learnings:` line at column 0 outside code fences | `missing line: Learnings` |
| two or more | `duplicate line: Learnings` |
| nothing after the colon (`Learnings:` or `Learnings: `) | `bad line: Learnings` |
| the line is not the last non-empty line | `bad line: Learnings` |

`Learnings: none` and `Learnings: <text>` pass. A `Learnings:` line inside a fence does not count (fence handling is the existing one). `docs/brief-format.md` defines the line (its name, `<text> | none`, exactly once, last). Craft's checker applies the same four rules.

Amendment this forces (not in the gate files): `evals/fixtures/handback/complete.md`, `complete-bom.md` and `complete-builder-written.md` (accepted by the locked `test_handback_check.py`), the sample in `docs/brief-format.md` and any hand-back the outside-builder stubs print each need a final `Learnings: none`. The rejected fixtures stay as they are (their tests only assert one needle).

### 2. `scripts/highlights_check.py` (AC16, AC18; R17, R19)

One standard-library file (no sibling import), Python 3.9+. Section headings are `## X.Y.Z` optionally followed by whitespace and anything (` - 2026-12-10`), prerelease suffix allowed (`1.0.0-beta.1`). `## Unreleased` and `## [Unreleased]` are the unreleased section (a difference from the Craft pack, which skips it). First checked version: 1.0.0 (compared numerically, prerelease suffix dropped); older sections are never checked.

```
python3 scripts/highlights_check.py [CHANGELOG ...]              Highlights of every section >= 1.0.0 (default CHANGELOG.md)
python3 scripts/highlights_check.py --entries [CHANGELOG ...]    the above, then the entry rules, on every section >= 1.0.0 and on Unreleased
python3 scripts/highlights_check.py --version X.Y.Z [CHANGELOG]  that version's Highlights only; a missing section fails; below 1.0.0 passes
```

Exit 0 valid, 1 findings (printed on stdout as `<file>: <version>: <detail>`, `<version>` is `Unreleased` for that section), 2 usage error or unreadable file (a bad version after `--version`, an unknown option, a missing file).

Highlights block: the first `###` subsection of a released section is `### Highlights` (prose before it allowed). It runs to the next heading or the first blank line after its first line. Every line is `- New: <sentence>`, `- Improved: <sentence>` or `- Fixed: <sentence>`; 1 to 4 bullets. A sentence is at most 100 characters (counted in characters, final period included), ends with a period, has no backtick, no control or invisible character, no file name (a word ending in `.md`, `.sh`, `.py`, `.json`, `.yml`) and no path or URL (a token holding `/`, except `and/or`). Unreleased needs no block. Message substrings:

| Fault | Substring |
|---|---|
| no block as first subsection | ``no `### Highlights` block`` |
| empty block | `0 bullets (1 to 4 allowed)` |
| five bullets | `5 bullets (1 to 4 allowed)` |
| sentence over 100 characters | `over 100 characters` |
| bullet without a valid prefix | ``not a `- New: ` `` (the Craft message) |
| no final period | `does not end with a period` |
| backtick | `backtick` |
| file or path | `names a file or path` |

Entry rules (`--entries`), on the lines after the Highlights block, printed `<file>: <version>: <rule>: <detail>`:

| Rule | Fault |
|---|---|
| `verb-subheader` | `### Added`, `### Changed` or `### Fixed` (any case) |
| `unknown-subheader` | another `###` heading that is not a known domain |
| `bold-lead-in` | entry text starts with `**` |
| `two-line-entry` | a non-blank line directly under an entry that is not an entry or heading |
| `no-final-period` | the sentence does not end with a period |
| `dash` | an em dash or an en dash on the entry line |
| `too-long` | the sentence is over 200 characters, counted in characters, before an optional link |
| `link-not-last` | a parenthesized PR or issue link that is not the last thing on the line, after one space |
| `imperative-verb` | the entry starts with `Add`, `Fix`, `Update`, `Remove`, `Improve`, `Change`, `Rename`, `Deprecate` (or the `s` form) |

An entry is a `- ` line at column 0: a sentence, optionally one space and one link `([<text>](<url>))` whose url holds `/pull/<n>` or `/issues/<n>`. Known domains: `Skills`, `Agents`, `Setup`, `Installation and updates`, plus each `- ` line between `<!-- changelog-domains -->` and `<!-- /changelog-domains -->` in `docs/contributing.md` (next to the script's own `scripts/` directory). A patch section may follow its Highlights block with a flat list of entries (no subheader).

### 3. `scripts/check.sh` wiring (AC16, AC18)

`gate` and `must_fail` lines running the checker, each running as written from the repo root with the exit code its kind demands (the unit tests execute them):

- `gate` on `python3 scripts/highlights_check.py --entries CHANGELOG.md`
- `gate` on `python3 scripts/highlights_check.py --entries tests/gate/fixtures/ll1/changelog-valid.md`
- `must_fail` on `python3 scripts/highlights_check.py tests/gate/fixtures/ll1/changelog-invalid-highlights.md`
- `must_fail` on `python3 scripts/highlights_check.py --entries tests/gate/fixtures/ll1/changelog-invalid-entries.md`

### 4. `scripts/release.sh <version>` (AC16, R17)

New (the Laravel pack has none). `bash scripts/release.sh <version>`; run in a temp tree holding only `.claude-plugin/`, `agents/`, `docs/`, `scripts/` (without `scripts/data`), `composer.json`, `README.md` and `CHANGELOG.md`, git-initialised, with `scripts/check.sh` replaced by a stub that exits 0. No test-only switch. Order: semver shape (refuse otherwise, Craft exit 64), a working `python3` (refuse naming `python3`, exit 69, before any edit and without blaming the Highlights block), `highlights_check.py --version` (refuse, exit 65), `scripts/check.sh`, then the edits. Every refusal leaves every file byte-identical. On success exit 0 and stamp the version's heading as `## <version> - <YYYY-MM-DD>` (today). It never commits, tags or pushes. Which manifest sites it bumps is the builder's choice, not gated.

### 5. Release workflow (AC17, R18)

Some workflow under `.github/workflows/` runs `gh release create` with `--notes-file <file>`. Between the last `> <file>` write (the changelog extraction) and `gh release create`, at least one `>> <file>` append holds `github.com/sponsors/michtio` and `buymeacoffee.com/michtio`, and nothing is written to `<file>` after it, so the release body ends with the sponsorship line. The file name is not pinned (Craft: `release-validation.yml`).

## LL3. Learning queue, setup question, end-of-build ask, issue forms and PR template

Requirements: R2, R3, R4, R5, R6. Acceptance criteria: AC2, AC3, AC4, AC5, AC6. Architecture: AD1 and AD3 in `internal-docs/specs/2026-12-03-learning-loop-and-updates/plan.md`. Ported from the Craft pack (`scripts/learnings.py`, `scripts/forms_check.py`, `.github/ISSUE_TEMPLATE/`, its PR template and setup question), adapted: the choice lives in `.ai/skills-profile.json`, the skills are `resources/boost/skills/*/`, the report has a Boost version. Gate files: `tests/gate/test_ll3_*.py`, `tests/gate/ll3_support.py`, `tests/Profile/PackLearningsSetupTest.php`. Run: `python3 -m unittest discover -s tests/gate -p 'test_ll3_*.py'` and `ddev exec vendor/bin/pest tests/Profile/PackLearningsSetupTest.php`. Nothing here uses the network: posting goes through a stub `gh` first on PATH.

### 1. `scripts/learnings.py` (standard library, Python 3.9+)

`python3 scripts/learnings.py [--project DIR] <command>`; `--project` defaults to the current directory and goes before the command. The queue is `<project>/.ai/pack-learnings.jsonl`, one JSON object per line with at least `id` (string), `text` (the scrubbed text) and `agent` (string or null). The setting is `laravel.pack_learnings` (`report` or `off`) in `<project>/.ai/skills-profile.json`. The script never reads outside the project and this pack, and never touches the network except through `gh` in `post`.

| Command | Behaviour |
|---|---|
| `add "<text>" [--agent NAME]` | Exit 0. Strips a leading `Learnings:`. Queues nothing (still exit 0) for `none`, empty or blank text, and when the setting is `off`. Otherwise scrubs the text (below) and appends one entry. |
| `list` | One line per entry (id, time, agent, text), then `<n> learning(s) queued`. |
| `render [ID ...]` | For each entry (only the given ids when any), in the queue order: a line `<!-- entry ID -->`, a line `Title: [Learning] <first 70 characters of the text>`, a blank line, then one `### <heading>` section per heading of 2 below. Entries are separated by a `---` line. An empty queue prints a line saying so, no heading, exit 0. |
| `clear [ID ...]` | Removes the given ids, every entry when none are given; prints `cleared <n> learning(s); <m> left`. |
| `post [--yes] [--comment ID=NUMBER ...] [ID ...]` | See 3. |
| `setting [report\|off]` | No argument: prints the current value alone on a line. With a value: writes `laravel.pack_learnings`, keeping every other key; creates `{"version": 1, "laravel": {"pack_learnings": <value>}}` when there is no profile, adds the `laravel` object when the profile has none. Any other value (`never`, `Report`, empty) exits non-zero naming `report` and `off`, and changes nothing. A profile that is not valid JSON exits non-zero naming `skills-profile.json` and is left byte for byte. |

Scrubbing, before anything is stored: absolute, home (`~/`) and Windows paths become the pack-relative tail (`resources/boost/skills/laravel-pitfalls/SKILL.md` survives) or `<path>`; email addresses go; domains and URLs go except the public documentation hosts (`laravel.com`, `github.com/laravel/`, `github.com/michtio/laravel-claude-skills`, `php.net`, `packagist.org`, `pestphp.com`, `getcomposer.org`, `ddev.readthedocs.io`, `ddev.com`, `docs.anthropic.com`, `code.claude.com`), with or without a scheme; another GitHub repository is removed; secrets go (`ghp_`, `github_pat_`, `sk-` keys, `Authorization: Bearer ...`, `NAME_PASSWORD=value` and `api_key: value` pairs, hex strings of 32 or more characters, long mixed-case alphanumeric strings). The entry records the kinds removed, which the report's scrub note names.

### 2. The report shape (R5)

Headings, in this order, in `render` and as the `label:` of each field of `.github/ISSUE_TEMPLATE/learning.yml`: `Pack version`, `Laravel version`, `Boost version`, `Skill or agent`, `What happened`, `What was expected`, `Evidence`, `Scrub note`. `What happened` holds the text; `Skill or agent` holds the agent name or `other`; `Laravel version` and `Boost version` hold the `laravel/framework` and `laravel/boost` versions from the project's `composer.lock` (`packages` or `packages-dev`), a leading `v` removed (`12.34.1`), or a `<fill in ...>` marker without one; `Scrub note` names what was removed (`absolute paths`, `email addresses`, `domains`, `token-like strings`, `URLs`).

### 3. `post` (R4)

The session shows `render`, asks, searches the pack's open issues and decides which learning matches which issue; the script does the deterministic rest. Repository: `michtio/laravel-claude-skills`.

- Without `--yes`: prints, for every entry it would post, its full text exactly as it would be posted (an issue's title and body, a comment's body), posts nothing, changes no queue entry, exits 2. This is also what a non-interactive run does.
- With `--yes`: for each selected entry, in queue order (all entries when no ids are given): `gh issue create --repo michtio/laravel-claude-skills --title <the render Title value> --body <or --body-file>` with a body equal, line for line without blank lines, to the render output of that entry minus its `<!--` and `Title:` lines; or, for an id named in `--comment ID=NUMBER`, `gh issue comment NUMBER --repo michtio/laravel-claude-skills` with a body that holds the entry text. A posted entry leaves the queue. A failed `gh` call keeps its entry, exits non-zero, and posted entries stay cleared.
- Before posting it runs `gh auth status`. When that fails it posts nothing and prints `https://github.com/michtio/laravel-claude-skills/issues/new?template=learning.yml` (title and body may be appended as query parameters).
- With the setting `off`, `post --yes` posts nothing and exits non-zero. A `--comment` naming an id that is not queued exits non-zero before any call.
- "never" at the ask is `learnings.py setting off`: the value becomes `off` and later `add` queues nothing.

### 4. Issue forms, PR template and `scripts/check.sh` (R6)

- `python3 scripts/forms_check.py [--root DIR]` (standard library; default root the repo). Every `.github/ISSUE_TEMPLATE/*.yml` except `config.yml` whose dropdown label mentions `skill` must list exactly `resources/boost/skills/*/` names, `agents/*.md` stems and `other`, one bare name per `- ` line. Exit 0 and one summary line when all agree; exit 1 printing `<form> (<label>): missing <name>`, `unknown <name>` or `duplicate entries`, and `learning.yml: form is missing` when that form is absent; exit 2 naming `ISSUE_TEMPLATE` when the root has no `.github/ISSUE_TEMPLATE` directory.
- `.github/ISSUE_TEMPLATE/learning.yml` exists with the dropdown of the pack and the eight fields of 2; every other form with a skill dropdown lists the pack too.
- `.github/pull_request_template.md` names the spec, the slice, the R ids, `gate tests` and `sh scripts/check.sh`.
- No file under `.github/` holds an em dash.
- `scripts/check.sh` has a `gate` line `python3 scripts/forms_check.py` and at least one `must_fail` self-test `python3 scripts/forms_check.py --root evals/fixtures/<name>` (the fixture directory exists, the pattern is printed by the checker, exit 1), each runnable as written.

### 5. Setup text and the reference (R3, R4, AD3)

- `resources/boost/skills/laravel-project-setup/` (any Markdown file in it) holds the question `Report learnings to the pack? I'll ask before anything is posted. (Y/n)`, says yes is the default, says a non-interactive run passes `--pack-learnings=report` (a no passes `--pack-learnings=off`), that a rerun shows the current value instead of asking, and names `.ai/pack-learnings.jsonl` with `.gitignore`.
- `docs/profile.md` documents `pack_learnings` and `--pack-learnings`.
- `resources/boost/skills/laravel-gated-build/references/pack-learnings.md` holds: the ask `<n> learnings collected. Report them to the pack?`; `gh issue list` or `gh search issues` first and a comment or reaction on a match; the full text shown before posting; a yes in the user's own message; the `scripts/learnings.py` commands `render`, `post` (`--yes`, `--comment`) and `setting`; `issues/new?template=learning.yml`; "never" setting the value to `off`; a non-interactive run posting nothing; clearing posted entries only; the report's Boost version; `michtio/laravel-claude-skills`. Another file of `laravel-gated-build` points at `pack-learnings.md` (it loads at the end of a build). No file under `agents/` holds the ask or `pack_learnings`.

### 6. `claude-skills:setup --pack-learnings=<report|off>` (R2, R3)

A new option of the command. Only a run that passes it writes anything about learnings, so every earlier run behaves as before.

- It writes `laravel.pack_learnings` in `.ai/skills-profile.json` (creating `{"version": 1, "laravel": {"pack_learnings": <value>}}` when there is no profile, merging into an existing one and keeping every other key, unknown ones too) and lists `.ai/pack-learnings.jsonl` as one line of the project's `.gitignore` (creating the file, or appending once to an existing one and keeping its lines), for `report` and for `off`, in an app and a package.
- Both changes are planned like any file (`+++ b/.ai/skills-profile.json`, `+++ b/.gitignore`), applied with `--yes` and never with `--check`, which exits 1 while either is pending and 0 with `No changes` once both are written.
- A value other than `report` or `off` (`maybe`, `never`, `Report`, empty) exits 1 with the output naming `--pack-learnings`, and writes nothing.
- A profile whose `laravel.pack_learnings` is not the string `report` or `off` is refused like any invalid profile: exit 1, `Invalid profile .ai/skills-profile.json: laravel.pack_learnings: <reason>`.
- Every run whose profile holds a value prints a line `Pack learnings: <value>` (a rerun shows the current value). Without the option the profile and `.gitignore` are left as they are.
- The profile's `laravel` defaults (`Profile::laravel()`) are unchanged: the value is read from the file only.

## LL5. PRIVACY.md and the GDPR check

Requirements: R10, R11. Acceptance criterion: AC10. Gate file: `tests/gate/test_ll5_privacy.py`. Ported from the Craft pack's `PRIVACY.md` and its GDPR record.

- `PRIVACY.md` at the repo root, plain words, no em dash, names: the update check (`api.github.com/repos/michtio/laravel-claude-skills/releases/latest`, no user or project data, the Composer half a local read of `vendor/composer/installed.json` with no further request); learning reports (only after the user's explicit yes, public, under the user's own GitHub account, GitHub's privacy statement applies; a no answer or a non-interactive run posts nothing; answering "never" or `pack_learnings` `off` in `.ai/skills-profile.json` turns reporting off); the local queue `.ai/pack-learnings.jsonl` (never sent without a yes, git-ignored); no telemetry; and a `Removal` heading whose section names how to have a posted report removed (an issue, or the maintainer at `github.com/michtio`).
- The README links `PRIVACY.md`.
- The GDPR record is `internal-docs/gdpr-check.md` (git-ignored; its test runs wherever `internal-docs/` exists). It names Regulation (EU) 2016/679, the date of the check, and the flows checked (`PRIVACY.md`, `scripts/learnings.py`, `.ai/pack-learnings.jsonl`), and holds exactly one line per article that starts `- <Article>: pass` or `- <Article>: fail`, for `Art. 4`, `Art. 5`, `Art. 6`, `Art. 7`, `Recital 32`, `Art. 12`, `Art. 13`, `Art. 17`, `Art. 25` (Art. 4 covers 4(1) and 4(11); Art. 5 covers 5(1)(b), (c) and (e); Art. 6 covers 6(1)(a)).

## LL6. Unbuilt Shoulds to ROADMAP.md at release

Requirement: R20. Acceptance criterion: AC19. Gate file: `tests/gate/test_ll6_shoulds.py` (every run in a temporary git copy of the files `release.sh` touches, with `scripts/check.sh` a stub that exits 0). Ported from the team's release script (`--shoulds FILE` and the scan step); extends the LL1 `scripts/release.sh`.

`bash scripts/release.sh <version> [--shoulds FILE] [--dry-run]`; options in any order, one version. Order of refusals is the LL1 one (64, 69, 65 Highlights, 65 heading, 65 check.sh), then the Shoulds are read and validated, then every edit, so a refusal leaves every file byte-identical.

- Shoulds come from `--shoulds FILE`: one per line `R<n> | <title> | <issue url>` (the url `http(s)://...`), blank lines and `#` lines ignored. A malformed line exits 65 printing the file path and the line number; an unreadable file exits 66; `--shoulds` without a file exits 64.
- Without `--shoulds`, a scan of `internal-docs/specs/*/prd.md`: a requirement `- **R<n>** <text>` (continuation lines indented) whose text holds `(SHOULD)` and a back-link `(not built in <x>: #<n>)` or `(not built in <x>: <full issue url>)` is a Should; `#<n>` resolves to `https://github.com/<owner>/<repo>/issues/<n>` from the `origin` remote, which must be a GitHub remote (otherwise exit 65 and no change); a `(MUST)` or a Should without a back-link is not moved. The title is the requirement's first sentence. A `--shoulds` file replaces the scan.
- A Should whose issue url already occurs in `ROADMAP.md` is skipped, and so is a repeat within the run. Each other Should becomes one line `| <R id> | <title> | <issue url> | <version> |` (the row of the existing table when `## Unbuilt Shoulds` has one, cell count fitted; a new table otherwise) under `## Unbuilt Shoulds`; the section is added at the end when `ROADMAP.md` lacks it, and `ROADMAP.md` is created (starting `# Roadmap`) when absent. Every earlier `ROADMAP.md` line stays, in place.
- Nothing else changes beyond the LL1 edits: the changelog heading stamp and the manifest versions.
- `--dry-run`: exit 0, prints the version, then one line `would move: <R id> | <title> | <issue url>` per Should it would add (none for a skipped one), and changes no file (the changelog and manifests included).
- With no Shoulds (no file, no specs, no back-link), `ROADMAP.md` is left alone.

## LL2. Update notice, "just updated" message and auto-update

Requirements: R12, R13, R14, R15, R16. Acceptance criteria: AC11 to AC15. Gate files: `tests/gate/test_ll2_update_notice.py` (AC11, the manifests, the hook entry), `test_ll2_notice_content.py` (AC14), `test_ll2_just_updated.py` (AC15), `test_ll2_autoupdate.py` (AC12), `test_ll2_readme_updates.py` (AC13); shared helpers in `tests/gate/ll2_support.py`. Ported from the Craft pack (`hooks/hooks.json`, `scripts/update-check.sh`, `scripts/marketplace_autoupdate.py`, `scripts/settings_io.py`); the held text is `PRIVACY.md`. Python standard library only, no network: a local release stub on `127.0.0.1`, a temporary `CLAUDE_PLUGIN_DATA`, a temporary `CLAUDE_CONFIG_DIR`.

### 1. Files and names

- `hooks/hooks.json`: valid JSON; `hooks.SessionStart` holds an entry whose `matcher` matches `startup` and whose command hook (`type` `command`) runs `scripts/update-check.sh` through `${CLAUDE_PLUGIN_ROOT}` with an integer `timeout` of at most 5 seconds.
- `scripts/update-check.sh`: `#!/bin/sh`, POSIX (run as `sh`, `/bin/bash` 3.2 and `dash` with identical output); reads `${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json` for the installed version, `${CLAUDE_PLUGIN_ROOT}/CHANGELOG.md` for the installed highlights, `${CLAUDE_PLUGIN_ROOT}/scripts/highlights_check.py` for highlight extraction; writes only inside `${CLAUDE_PLUGIN_DATA}`, never inside the plugin root.
- `scripts/marketplace_autoupdate.py`: `python3 scripts/marketplace_autoupdate.py`, no arguments; the settings file is `$CLAUDE_CONFIG_DIR/settings.json` (default `~/.claude/settings.json`). Exit 0 on success, non-zero on a refusal.
- `.claude-plugin/plugin.json` and the `laravel-claude-skills` entry of `.claude-plugin/marketplace.json` carry the same `version` (semver `X.Y.Z`, optional `-prerelease`), equal to the top dated `## X.Y.Z - YYYY-MM-DD` CHANGELOG section once one exists.

### 2. Environment names

- `LARAVEL_SKILLS_UPDATE_URL`: overrides the release lookup URL, for tests only; the default is `https://api.github.com/repos/michtio/laravel-claude-skills/releases/latest` (the script text holds it, as `PRIVACY.md` does).
- Opt-outs (any non-empty value): `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`, `DISABLE_UPDATES`, `DISABLE_AUTOUPDATER`. They stop the lookup and the update notice only; the "just updated" message still shows.
- `NO_COLOR` (non-empty): no escape character in the message. `CLAUDE_PROJECT_DIR`: the project whose `vendor/composer/installed.json` is read; when unset, the current directory.
- Time comes from `date +%s` (a test puts a `date` stub first on `PATH`); the lookup is a plain GET by `curl` with a 3 second limit.

### 3. State files in `${CLAUDE_PLUGIN_DATA}`

- `installed-version`: line 1 is the last seen installed version. Written on the first start (no record: nothing shown) and after the "just updated" message.
- The lookup cache has a file name the script chooses; the tests use only behavior (request counts at faked times): after a successful lookup no request for 24 hours (a request at 24 hours and one minute), after a failed one none for an hour (a request after an hour and a minute).

### 4. Output (SessionStart, stdout, exit 0 always)

Nothing, or one JSON object. Update notice: `{"systemMessage": <text>, "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": <one line>}}`. "Just updated" alone: `{"systemMessage": <text>}` (no `hookSpecificOutput`: nothing for Claude).

- The context line is exactly `laravel-claude-skills <latest> is available (installed: <installed>). Update with: claude plugin update laravel-claude-skills@laravel-claude-skills`, one line, also when the Composer package is behind.
- The notice text: one line holding both versions (the title bar); the update command; the release's `### Highlights` bullets (their sentences, from the lookup's `body`); the link `https://github.com/michtio/laravel-claude-skills/releases/tag/v<latest>`; the sponsorship line with `https://github.com/sponsors/michtio` and `https://buymeacoffee.com/michtio`. Nothing from the release body outside the Highlights block. Without a block: the link and the sponsorship line only.
- When `<project>/vendor/composer/installed.json` (Composer 2 `{"packages": [...]}` or Composer 1 list) holds `michtio/laravel-claude-skills` at a numeric version (a leading `v` allowed) below the latest release, the notice text also holds `composer update michtio/laravel-claude-skills` and `boost:update`. An equal or newer package, a `dev-` version or no file adds nothing.
- Layout: the text starts on a new line; at least two rule lines made only of `═`, all of one width; escape sequences present without `NO_COLOR` and absent with it; every control and format character of the release body dropped (an escape, U+202E).
- "Just updated" text: a title line with the installed version, the highlights of the installed CHANGELOG.md section `## <installed> - ...` (its `### Highlights` bullets only), the link `.../releases/tag/v<installed>`, the sponsorship line; the title bar uses Laravel red, 24-bit color `255;45;32` (`38;2;255;45;32` or `48;2;255;45;32`). It shows when `installed-version` holds a version below the installed one, once per version, with no request.
- Silent and exit 0, inside the hook timeout: no network, a server error, a body that is not JSON, a tag that is no version, a lookup that hangs; an equal or newer installed version; a data folder that cannot be created or written.

### 5. `marketplace_autoupdate.py` (R13)

On a settings file that is a JSON object: sets `extraKnownMarketplaces["laravel-claude-skills"]["autoUpdate"] = true`, keeps an existing `source` of that entry and otherwise adds `{"source": "github", "repo": "michtio/laravel-claude-skills"}`, keeps every other key (other marketplaces and entries, unknown keys, nesting) equal, saves the original bytes first to a file `settings.json.bak*` in the same folder (an earlier backup is never overwritten), writes the new file, exit 0. A missing file is created with the entry (no backup). A file that is not valid JSON or whose top level is not an object: exit non-zero, the output names the file, the file is byte-identical, no backup. An entry that already has `autoUpdate: true` and a `source`: exit 0, file and backups untouched.

### 6. Texts

- `laravel-project-setup` (any Markdown file of the skill): for a plugin install, asks once whether to turn on auto-update for the `laravel-claude-skills` marketplace; on a yes runs `scripts/marketplace_autoupdate.py` (only then); on a no, a manual install or a refusal (invalid JSON) changes nothing and the report gives the `/plugin` steps; names `extraKnownMarketplaces` and `autoUpdate`.
- README: the update section names each route and what it lacks (section 3 of the test file `test_ll2_readme_updates.py`): plugin (auto-update, the notice at session start, `claude plugin update laravel-claude-skills@laravel-claude-skills`, the opt-out variables) and Composer (`composer update michtio/laravel-claude-skills` then `boost:update`, no notice of its own).
