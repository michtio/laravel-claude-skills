---
name: laravel-reviewer
description: Fixture read-only reviewer that lists the Boost wildcard. Must fail the tools rule.
model: sonnet
effort: high
tools: Read, Grep, Glob, Bash, Skill, mcp__laravel-boost__*
disallowedTools: Write, Edit, NotebookEdit, Agent, mcp__laravel-boost__tinker, mcp__laravel-boost__record-rule
---

Reviews only. The wildcard reaches tinker and record-rule, which must fail.
