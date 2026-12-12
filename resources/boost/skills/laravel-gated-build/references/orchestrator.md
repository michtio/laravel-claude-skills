# Gated build, the orchestrator's checkout, sibling builds, lane clones, briefs, setup runs and headless runs

Rules for the main session that runs SKILL.md, beside the gate flow: where it reads other refs while a builder may continue, when a package tests against a sibling another builder is changing, how a lane clone keeps to its own DDEV services, which test commands a brief names, when a setup run is a rerun, when a headless run ends, and how a build whose gate writer stopped picks up again.

## The checkout

- Never change the checkout of a repository whose builder may be resumed: no `git checkout`, `git switch` or detached HEAD there, not even for a moment, since the resumed builder finds its slice files gone. Read another ref with `git show <ref>:<path>`, or read or run anything else on another ref in a temporary worktree outside the repository (`git worktree add --detach <dir> <ref>`, removed afterwards). When the checkout was changed anyway, restore exactly the branch that was checked out (recorded at step 1.6), never a default branch, before the builder resumes.

## Sibling builds

- A consumer that requires a sibling package through a Composer path repository tests whatever the sibling's working tree holds, so schedule the consumer's runs (its build, gate reruns and reviews) and the sibling's build apart, one after the other, never at the same time; a consumer run that cannot wait uses a pinned sibling ref (a worktree of the sibling at that ref, reachable at the path the consumer's DDEV mount of the sibling uses; see [environments, Pitfall 7](../../laravel-pitfalls/references/environments.md)) and says so in the report.

## Lane clones

- A lane clone (a second copy of the repository for a parallel build, its DDEV project renamed through `name:` in `.ddev/config.yaml`) keeps the original's service hostnames: rewrite every `ddev-<project>-<service>` hostname in `web_environment` (`.ddev/config*.yaml`; a `REDIS_HOST`, a database or mail host) to the clone's own project name, then `ddev restart`, or its tests reach the first clone's Redis or database.
- The isolation step of a lane clone, before its first suite run, compares every `ddev-<name>-<service>` hostname in `web_environment` (and the running values, `ddev exec printenv`) with the clone's own project name (`ddev describe`), and stops on any hostname that names another project.

## Briefs

- A brief names only a per-engine test command the repository has: read the scripts in `composer.json` (and the CI jobs) before naming one, never name a script the repository lacks, and with none say so in the brief and point at [environments, Pitfall 8](../../laravel-pitfalls/references/environments.md).
- A brief that asks for a backward-compatible change to what a call returns states the call's current return type, so the options it offers fit it: a call that returns `?User` carries no new property or method, so the options become a carrier the call already has, such as an event it dispatches.
- A package's dependency step (`ddev composer require ...`) commits `composer.json` only: a library ignores `composer.lock`, so the brief never asks to commit it and the builder never force-adds the ignored lock (an app commits both).
- Before each build, the installed skills in the repository match the pack: `composer update michtio/laravel-claude-skills` (`ddev composer update ...` on DDEV; the vendor copy moves only then), then Boost's `boost:update` in the runner's form, then `claude-skills:setup --check` exits 0; never a brief line "load X (if present)", which hides a skill that never arrived.

## Setup runs

- A setup run is a rerun only when the repository has the setup manifest (`.ai/claude-skills-setup.json`): without one it is a first setup, which writes the agent files, Boost's files, `.ai/`, the hooks and the composer and PHPUnit edits, and needs its own decision before it runs, never a plan step that calls it a rerun.
- A setup rerun that changes the workflow runs through the repository's local CI runner before it is committed: a runner that stops on an expression the workflow uses turns every gate job red locally (docs/profile.md, Local runs with act).
- A workflow whose services bind host ports runs one matrix leg at a time locally: one `act --matrix <key>:<value>` per leg (`act --matrix php:8.4`), since every leg binds the same host ports at once and the legs collide on them.
- `--concurrent-jobs 1` does not serialise a matrix: act still starts every leg of it together, so only one `--matrix` leg per run works.
- Before those runs, move the `CI_*` port variables (`CI_DB_HOST_PORT` with `CI_DB_PORT`, `CI_REDIS_HOST_PORT` with `CI_REDIS_PORT`) off the ports other local projects hold, such as another project's DDEV database.

## Headless runs and resumes

- Every subagent and test run you start (the gate writer, a builder, a checker, a suite) runs in the foreground and you wait for it; past the Bash tool's time cap, background it and poll until it exits; never end the turn or hand back while one you started is still running: in a headless run (`claude -p`) the end of the turn ends the process and kills them mid-run.

- A headless run (`claude -p`, stream-json output) is finished only when its process exits, never at its first `result` event: a builder that waits on its own background jobs writes a `result` event each time it pauses and resumes on the job's notification, so the last `result` event before the exit is the hand-back; stopping the run at an earlier one kills its live test run.
- When the gate is committed and the gate writer stopped before its hand-back (usage or time ran out), resume the build with no new gate writer: the committed gate is the gate, and a second gate writer would write a competing one.
- That resume brief names the gate commit, and the builder reads every gate file first (the contract included, from `git show --name-status --no-renames` of the gate commit) before any code, since the gate writer's hand-back with its `Constraints:` line never arrived; the builder says so under Open.

## Consolidation-and-speed slices

- Plan a consolidation-and-speed slice at each release branch, and whenever the full suite passes the profile's `laravel.suite_budget` (default 1000 tests or 300 seconds for the one gate command), whichever comes first.
- Its scope: fold review-round files (`*HardeningTest`, `*ReviewFixesTest`) into the feature files they belong to, cut per-test setup a file does not need (a database wipe per test in files that never touch the database), and replace fixed sleeps and start delays with waits on a condition.
- The assertion count never drops: the hand-back gives the test count, the assertion count and the suite's duration before and after.
- A locked gate file changes only by a named gate amendment the gate writer commits (`test(gate): <slice> (amend: <reason>)`); the builder never edits one.
