# Gated build, read by the builder

SKILL.md is written for the main session, the orchestrator that picks outside builders, starts agents and resets the tree. This page is for an agent that reads it while it is the builder itself: `laravel-builder`, or any agent handed a locked gate and told to start no agents.

## Running as the builder

Skip what belongs to the orchestrator: builder selection (steps 1.2, 1.3 and 1.7, `builders_check.py`, `builder_trust.py` and the outside builders of section 4), the gate writer (section 2: the gate is already locked), the brief file, the resets and the checker (section 6). Start no agent and run no reset; your brief and your own agent file decide the build.

What still binds:

- **Lock checks** on every gate commit the brief names, in both forms of section 5 step 1, over each commit's own files written as literal pathspecs, before the hand-back.
- **Your own gate rerun** with the Pest command of step 1.5: a red gate, or an `R<n>:` line that is not `PASS`, is never a pass, whatever the hand-back claims.
- **Report lines:** the hand-back lines of `docs/brief-format.md`, the flow and lock lines of [report.md](report.md), each gate's result, and every gate you could not run with its reason.

Larastan: when `Undefined constant "Larastan\Larastan\LARAVEL_VERSION"` survives a single-process `--debug` run, the PHPStan result cache is likely stale (often after a Larastan update): run `vendor/bin/phpstan clear-result-cache` once through the runner, then analyse again before reporting PHPStan as broken.
