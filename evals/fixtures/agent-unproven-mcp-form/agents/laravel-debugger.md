---
name: laravel-debugger
description: Fixture debugger that lists a prefix form no probe matched. Must fail the tools rule.
model: sonnet
effort: high
tools: Read, Write, Edit, Bash, Grep, Glob, Skill, mcp__chrome-devtools*
disallowedTools: Agent, mcp__laravel-boost__record-rule
---

Debug. The prefix form mcp__chrome-devtools* matches nothing, which must fail.
