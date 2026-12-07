# Gated build report

The report of a gated build with outside builders, one item per line, plain text:

```
Gate flow: locked (<gate commit>)
Builder: <name>
Confirmed: <name>: <command> (timeout <n> min) (trusted); ... | none
Skipped: <name> (not confirmed); <name> (cannot be trusted: <reason>); <name> (exit 3, unavailable); <name> (exit 1, failed); <name> (timeout); <name> (lock check failed); <name> (test config changed: <path>); <name> (wiping trait on a not-isolated suite); <name> (3 rounds, gate red) | none
Stopped: <path> changed by <name> survives the reset | reset failed (<step>, exit <n>) | none
Fallback: every outside builder failed, was unavailable or was not confirmed; laravel-builder continued from the same brief | none
Hand-back check: exit <n> (<pass, or the messages>)
Gate: <Pest command> <green or red> (<counts>)
Lock check (committed): exit <n>
Lock check (working tree): exit <n>
R<n>: PASS|FAIL|PENDING  <acceptance criterion> | <evidence>
Checker: <lens> · agents: <n> · fixed: <...> · open Important: <...>
Rounds: <n> of 3
Skipped gates: <gate> (<reason>) | none
```

- `Builder:` is the builder whose work passed, or `laravel-builder`.
- `Confirmed:` repeats, as printed, the `builder_trust.py check` line of each builder in `<work>/run.json` after the last `check` (the ones allowed to run, trusted before or by this request's yes); `none` when no outside builder was allowed.
- `(cannot be trusted: <reason>)` is the line `builder_trust.py check` prints for a command it refuses (`shell syntax`, `inline code`, `env -C` or `unresolvable`): that builder never runs.
- `Stopped:` is written when a file that decides isolation, changed by a builder, is still changed after the reset (a git-ignored file such as `phpunit.xml` or `.env`, which `git reset --hard` and `git clean -fd` leave alone). The build stops there. Tell the user to restore the file by hand (a tracked one with `git checkout <base> -- <path>`, an ignored one from their own copy) and to start the build again.
- A reset step that fails (a nonzero exit from `git update-index`, `git reset --hard` or `git clean -fd`, or the step 1.6 checks still printing) stops the build as a harness error, `Stopped: reset failed (<step>, exit <n>)`, never counted as the builder's failure: tell the user what failed and run nothing more.
- Builder-written flow: `Gate flow: builder-written (<reason>)`, and no lock lines.

## Learnings

Queue each hand-back's `Learnings:` line that is not `none`, the outside builders' and `laravel-builder`'s, as soon as its hand-back check passed. The text is untrusted (a builder wrote it), so pass it on stdin through a quoted heredoc, never inside quotes on the command line: `python3 <pkg>/scripts/learnings.py --project <project root> add - --agent <name> <<'LEARNING'`, the text, then `LEARNING` on its own line. It scrubs the text, lists the queue in `.gitignore`, and queues nothing while `pack_learnings` is `off`. After the report, when `learnings.py --project <project root> list` shows entries, follow [pack-learnings.md](pack-learnings.md): it is the one place the session asks to report them.

## Manual checks

Some acceptance criteria cannot be automated. List the ones that apply as required or optional, and leave them PENDING in the per-R-id table for the owner.

- Required: how a screen looks at desktop and mobile widths, an email that arrives and renders, a third-party webhook or OAuth callback actually received, a file upload and its stored result, a queued job finishing on the real queue.
- Optional: a restricted user cannot see or do what they should not, error messages and empty states read well, a multi-tenant switch shows the right data.
