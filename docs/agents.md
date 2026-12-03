# Agents

The pack's agents ship in the Claude Code plugin (`.claude-plugin/plugin.json`), separately from the skills. Each declares a `tools:` line; Boost's `tinker` and `record-rule` tools are never given to a read-only agent. This page lists them, then covers how to keep an MCP server out of the main session and what a plugin agent cannot do.

## The agents

| Agent | Model, effort | Starts | What it does |
|---|---|---|---|
| `laravel-planner` | opus, high | none | Turns an approved PRD into `plan.md`: vertical slices, each with its R ids and a runnable verification gate. Checks every package against the verdicts register and asks for a ruling on any it says to avoid. Read-only. |
| `laravel-gate-writer` | sonnet, high | none | Writes a slice's gate tests from its acceptance criteria alone, runs each red for the right reason, and commits them alone as `test(gate): <slice id>`, touching only `tests/`. Started by the builder. |
| `laravel-builder` | opus, high | at most 4 | Builds one approved slice. In the locked gate flow it starts the gate writer first, never edits the gate tests and proves it with two `git diff --quiet` checks against the gate commit; it stops after 3 fix rounds, proves each fix by reverting it, and runs an independent checker before it hands back. |
| `laravel-review-checker` | sonnet, high | none | Checks one lens of a diff (security, conventions) with evidence it read, and challenges other findings, refuting only with a citation. Read-only. |
| `laravel-reviewer` | sonnet, high | none | Everyday review of a diff, untracked files included. Flags every test weakening (skip, todo and only markers, deleted or commented-out tests, fewer assertions, loosened matchers, narrowed datasets, edits to gate-commit files or test configuration) as Important or higher, runs both lock checks against the gate commit, and reruns the builder's gate commands only on an isolated suite, else reports `claimed, not rerun (<reason>)`. Read-only. |
| `laravel-reviewer-deep` | opus, high | at most 5 | Deep review for release branches and high-stakes changes. Runs the project's static checks once (Larastan, Pint in test mode, the architecture tests) and ranks findings they back above opinions, tagged `[larastan]`, `[pint]` or `[arch]`; flags packages the register says to avoid; starts lens checkers (always conventions and security, the security lens on Opus) and one fresh challenger. A small diff in one area gets a single pass. Read-only. |
| `laravel-debugger` | sonnet, high | none | Reproduces first, writes 2 or 3 hypotheses each with one deciding check before reading code, proves the bug with a regression test that is red for the right reason before the smallest root-cause fix, and stops after 3 rounds. Hands back each root cause with file:line and a `hypothesis \| check \| result \| kept/rejected` table. Never bends a test to get green. |

## Keeping an MCP server out of the main session

An MCP server defined in `.mcp.json` loads its tool descriptions into the main session on every start, whether or not the session uses them. A browser server costs the most (the official chrome-devtools server adds about 30 tools).

Define the server inline with `mcpServers` in a project or user agent (`.claude/agents/<name>.md` or `~/.claude/agents/<name>.md`) and it connects only when that agent starts, so the main session never loads its tools; `mcpServers` is a list, and each inline entry is a server name as key with the full MCP server config as value, as in the example below (an entry can also be just the name of a server the session already has).

```yaml
---
name: browser-checker
description: Checks a page in a browser and reports console errors.
tools: Read, Bash, mcp__chrome-devtools-isolated__*
mcpServers:
  - chrome-devtools-isolated:
      type: stdio
      command: npx
      args: ["-y", "chrome-devtools-mcp@latest", "--isolated"]
---
```

The agent's `tools` list still decides which of the server's tools it may call: name them as `mcp__<server>__*`, with the exact server name.

## What plugin agents cannot do

Claude Code ignores three frontmatter fields when it loads an agent from a plugin, for security reasons, so plugin agents, this pack's included, cannot carry an inline server: they ignore `mcpServers`, `hooks` and `permissionMode`, and each of the pack's agents therefore relies on the servers the project or user already configured, narrowed by its `tools` list.

To give a pack agent an inline server, copy its file into a project or user agent folder and add the `mcpServers` entry there. A project or user agent wins over a plugin agent of the same name, so the copy replaces the pack's agent in that project and no longer moves with the pack's updates.

Source: [Create custom subagents](https://code.claude.com/docs/en/sub-agents) (the `mcpServers` frontmatter field, "Scope MCP servers to a subagent" and the note on plugin subagents), read 2026-12-03.
