# Checker sizing

Size an outside builder's commits with `git diff --numstat <base>..HEAD` and choose the `laravel-review-checker` lens from the line count and whether the diff touches a sensitive path.

Sensitive paths: request input reaching a write or a query, policies, gates and middleware, raw SQL, unescaped Blade, `$guarded` or `$fillable` changes, webhooks, auth flows, migrations on existing tables, `config/` and env keys.

## Brief, agent cap and severities

Brief it with the lens, the Laravel and PHP versions, `git diff <base>..HEAD`, the gate commit and files, and the static and test results (or "not run" with the reason). Pass no `model`. At most 4 agents per run: the gate writer, the checker and up to two re-checks. Critical: a round, then one re-check. Important: send it in the round, or list it with the reason. Suggestions: list only.

A gate commit that amends a locked test to resolve a conflict between two gate tests is Important unless the orchestrator or owner ruled it in the decisions log: cite the row in the report, else send it as an Important finding in the round.
