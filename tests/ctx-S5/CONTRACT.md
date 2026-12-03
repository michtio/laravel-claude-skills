# Gate contract: run rule, docs and measurement

Slice S5 of the context-optimisation spec (`internal-docs/specs/2026-11-30-context-optimisation/`). R14, R15, R16, R17 and AC16, AC17, AC18.

The gate is written before the builder starts. The builder writes the run rule in `resources/boost/skills/laravel-gated-build/SKILL.md`, the new `docs/agents.md`, the README pointer, and the git-ignored `internal-docs/token-log.md`, to this contract, and never edits the gate files below. A change to a gate file goes back to the gate writer.

Run, from the repo root:

```
ddev exec vendor/bin/pest --filter=SkillContent
sh scripts/check.sh
python3 scripts/release_evals.py   # on the changed agents, no regression
```

`--filter=SkillContent`: 16 tests, in two files under `tests/Context/` (the existing `Context` suite in `phpunit.xml`; the class name carries `SkillContent`, so the filter selects them). 10 run everywhere; the 6 of `SkillContentTokenLogTest.php` skip with a message when `internal-docs/token-log.md` is absent, as CI always has it. Groups carry `SkillContent`, the R id and the AC id.

Gate files: `tests/Context/SkillContentRunRuleTest.php` (10), `tests/Context/SkillContentTokenLogTest.php` (6).

## 1. How content is read

A rule counts only when one line of the file (a paragraph or a bullet) carries all of its operative words. "Stated once" means exactly one carrying line in the named file and none in the others; the README only points. Patterns are case-insensitive.

## 2. AC16 (R14, R15), verbatim and pinned

AC16: Given the laravel-gated-build skill, the README and docs/agents.md, when they are read, then the run rule is stated once in the skill and pointed to from the README, and the inline mcpServers pattern with the plugin-agent limit is stated once in docs/agents.md.

One line each, in the named file only (zero lines carry it in the other two):

| Rule | File | One line carries |
|---|---|---|
| R14 run rule | skill | `pack's agents`, ``explicit `tools` list``, `never`, `unscoped`, `general-purpose` |
| R14 how to scope | skill | `Agent tool`, ``takes no `tools` list``, `scoped project or user agent` |
| R15 pattern | `docs/agents.md` | `` `mcpServers` ``, `inline`, `project or user agent`, `main session`, `never load` |
| R15 limit | `docs/agents.md` | `plugin agents`, `ignore`, `` `mcpServers` ``, `` `hooks` ``, `` `permissionMode` ``, `pack` |

README pointer: a line with `run rule` and `laravel-gated-build`, and none with `unscoped` and `general-purpose`. Plan layer (the agent table moves): `docs/agents.md` has exactly one table row per agent in `agents/` (name in backticks); the README has no row beginning `` | `laravel-... ` `` and has a line linking `docs/agents.md`.

## 3. AC17 (R16): the token log shape

Checked on `internal-docs/token-log.md` (git-ignored; `TOKEN_LOG_FILE` overrides the path). Markdown tables, header cells matched case-insensitively:

- Per-agent table, columns `Agent`, `Model`, `Before`, `After`, `Quality`: one row per agent in `agents/` and no other row; agent cell is the name, backticks allowed; `Model` equals the agent's pinned `model:`; `Before` and `After` are whole numbers (commas as thousands separators allowed), the first-step figure; `Quality` names eval cases or the gate-test task (`eval` or `gate`), says `unchanged`, `no regression`, `better` or `improved`, and none of `regressed`, `worse`, `fail`.
- Run table, columns `Steps`, `Cache reads`, `Cache writes`, `Output`: at least one row, all four whole numbers.
- No column of the agent's reported token figure.

Whether the numbers are right is Michael's manual read (plan, S5).

## 4. AC18 (R17)

In the skill, `docs/agents.md` and the README: no em dash (U+2014); no attribution line (`Co-Authored-By`, `Claude-Session`, `Generated with`, `noreply@anthropic.com`, `claude.ai/code/session`, the robot emoji). `scripts/check_deny_list.py` exits 0 over the tree with `docs/agents.md` present (skipped when `python3` is absent; `sh scripts/check.sh` runs it anyway). US spelling is not machine-checked.

## 5. Red reasons now

Skill and README tests: no line carries the rule or pointer. docs tests: `docs/agents.md` does not exist. README table test: the table rows are still there and there is no link. Em dash, attribution and deny-list tests: `docs/agents.md` must exist. Token log tests: skip (file absent), so they cannot be red locally until the file exists; shown red on a log with a placeholder, a missing agent and a regressed quality cell.

## 6. Passability

Shown on a scratch tree under `internal-docs/scratch-s5/` (git-ignored, removed): 10 of 10 run-rule tests green, 6 of 6 token-log tests green with `TOKEN_LOG_FILE` on a filled log; the bad log failed 4 of 6.

## 7. Open points

- `--filter=SkillContent` selected nothing before this slice (`tests/SkillContent/` holds only a CONTRACT and `phpunit.xml` has no such suite), so the files sit in the `Context` suite instead of adding a suite to `phpunit.xml`.
- The spec fixes no token-log layout; section 3 is the gate writer's reading of AC17. Figures are whole numbers of tokens.
