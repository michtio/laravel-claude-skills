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
