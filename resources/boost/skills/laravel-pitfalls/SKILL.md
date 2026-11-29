---
name: laravel-pitfalls
description: Laravel correctness pitfalls that Laravel Boost's own skills do not cover, or cover only in part, each taken from a real review finding, with the fix, a test that fails without the fix, and a static check where one exists. Covers check-then-act races, transaction boundaries and side effects, webhook and provider idempotency, authorization across every door, the population a query or job really runs over, personal data in logs and retention, input the framework accepts but should not, and documentation that claims more than the code proves.
when_to_use: Load when writing, reviewing or debugging code that changes state a concurrent request could change, wraps work in DB::transaction(), sends HTTP or mail near a write, handles a webhook, adds a route, job or command reaching an existing action, scopes data by tenant, runs a job or report over many rows, logs or audits user data, prunes data, reads env() or builds a LIKE search, or writes a docblock or README claim about behavior. Triggers on lockForUpdate, DB::afterCommit, race condition, stale model, webhook retry, createOrFirst, Gate::authorize, 403 vs 404, exists rule, tenant scope, empty whereIn, page totals, $request->all() in a log, Prunable, env(), whereLike. Read alongside Boost's laravel-best-practices; this skill does not repeat it.
---

# Laravel pitfalls

Each reference describes one class of pitfall: what goes wrong, why it is easy to miss, the fix with a Laravel 13 example, a test that goes red when the fix is reverted, and the static check that catches it where one exists.

Every reference opens with a gap line. `Gap: not covered by Boost` means Boost's skills say nothing about it. `Gap: covered partly by Boost (<rule>)` names the Boost rule it builds on. Read that rule first: this skill only adds what the rule leaves out. Anything Boost already covers fully is left out of this skill.

## Index

| Pitfall | Read when | Check |
| --- | --- | --- |
| [Concurrency: check then act](references/concurrency.md) | A guard (status, balance, "is editable") decides whether a write may happen, a counter is updated, or something may happen only once per period; a locking read (`FOR UPDATE`) filters on columns no index starts with (gap locks) | Review item; no static check |
| [Transactions: boundaries and side effects](references/transactions.md) | Code inside `DB::transaction()` calls HTTP, sends mail, dispatches work, a write that must be all-or-nothing spans more than one transaction, or a catch around a query may run inside the caller's transaction; a read after a write on a connection with a read replica (`sticky`, `useWritePdo()`) | `NoSideEffectInTransactionRule` in `extension.neon` |
| [Idempotency: webhooks and providers](references/idempotency.md) | A webhook handler applies an event, or the app records something a provider has already done | Review item; no static check |
| [Authorization: every door](references/authorization.md) | A new route, job, command or sibling method reaches an action; a refusal for another owner's record; a request body carries a foreign key; a screen receives a model | Review only |
| [Population: which rows ran](references/population.md) | A job, command or report runs without a request; an access list can be empty; a set must be complete; a list paginates or exports | Review only |
| [PII in logs and retention](references/pii-logs.md) | A log call, audit payload or exception context carries user data; a table collects personal data; a retention window is read | `NoPayloadInLogRule` |
| [Edge validation](references/edge-validation.md) | `env()` is read, cast or used outside config; a LIKE pattern is built from input; an id from the request is validated with `exists` | `NoUnescapedLikeRule`; Larastan `noEnvCallsOutsideOfConfig` for `env()`; the cast is review only |
| [Single use, counters and throttles](references/single-use-and-counters.md) | A token, code or challenge may be used once; a counter must be exact; a throttle, a lock or a write-once key sits on a cache store; old rows are burned before a new one is inserted; a won claim is followed by side effects; a value goes through insert-or-ignore | Review only |
| [Sign-in and sessions](references/sessions.md) | A `Login` listener, remember me, `password.confirm`, a session key a package writes, a per-route middleware that records state, a lookup by email, a secret derived from `APP_KEY`, laravel/passkeys | Review only |
| [Queued payloads](references/queued-payloads.md) | A listener, job or notification is queued and carries a user, a secret or text in a locale | Review only |
| [Environments](references/environments.md) | DDEV and CI run different engines, a per-engine run, a suite moves from sqlite to MySQL, a suite or build uses Redis on DDEV, a script replaces a mounted DDEV approot or resets a reused working copy, a CI `run:` step holds check lines | Review only |
| [Package authoring](references/package-authoring.md) | You write a package: its `require`, provider, config checks, tagged services, a singleton or alias consumers swap, a reach into a framework internal, a Testbench script, a Prunable model, a CI framework matrix | Review only |
| [Commands, paths and repository identity](references/command-trust.md) | Tooling approves, caches or hashes a command a repository runs, reads the repository's git identity, or checks that a path is inside a project | Review only |
| [Testing notes](references/testing.md) | Naming and grouping tests, a Testbench suite, a test that needs parallel processes, several devices or cookies in one test, time travel, `queue:work` in the suite, a lagging read replica (a snapshot connection) | Review only |
| [Docs claims](references/docs-claims.md) | A docblock, comment or README states a guarantee, lists what the code does, or says an integration is supported | Review only |

## Using the checks

Add the package's PHPStan extension to the application's `phpstan.neon` (Larastan or plain PHPStan 2):

```neon
includes:
    - vendor/michtio/laravel-claude-skills/extension.neon
```

Each rule's message ends with `See laravel-pitfalls: <reference>`, so a reported line leads straight to the reference above.

## When fixing one of these

1. Write the test from the reference first and watch it fail against the current code.
2. Apply the fix and watch the test pass.
3. Revert only the fix, watch the test fail again, then restore it. A test that stays green with the fix reverted proves nothing.
