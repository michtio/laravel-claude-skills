# Gate contract: agent rules from a breaking package round and the S12e rounds (pack side)

Slice S12f of the laravel-layer spec, pack side: the findings a package's breaking gate and build round and the pack's own S12e gate and review rounds logged as rows 352 to 360, 363, 364 and 367 to 370 of the git-ignored `internal-docs/skills-gaps.md`. New requirements R31 (gate writer), R32 (builder) and R33 (pitfalls) with AC41 to AC46 (PRD, decisions log 2026-11-29). The rulings below are the orchestrator's, pending the owner; where the gate writer had to choose, the contract says so.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes each row in `skills-gaps.md` with the commit that fixed it, or with this contract's section for a row that needs no pack change.

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_locked_callers_fakes_and_proof_trees.py'
python3 -m unittest discover -s tests/gate -p 'test_builder_contradicting_gates_and_bash_lock_loops.py'
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_queued_notifications_shared_keys_and_bindings.py'
sh scripts/check.sh
ddev exec vendor/bin/pest
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree: `test_benchmark` compares the checkout before and after, so editing a tracked file during its run fails it falsely (row 369). The Python files carry AC41 to AC46 in their class docstrings.

## 1. Triage and design choice

Sixteen rows: 15 get a pack change, folded into 13 rules; row 364 gets none.

| Row | Requirement | Design (smallest change that would have prevented the miss) |
|---|---|---|
| 352 | R31, AC42 | Gate writer line: the contract and its API sketch live in the slice's plan block and each gate file's header docblock (or a neutral path the project already uses), never a slice-named path; a brief asking for one gets a note under Open |
| 353 | R31, AC41 | One amendment rule with 357 and 368: a gate that changes a public signature or narrows a shared semantic greps the earlier locked gates for callers (racers included) and fixtures relying on the old behavior, amends them in the same gate round and lists them under `Breaks later:` |
| 354 | R31 AC43, R33 AC46 | Gate writer line next to the existing single-use interleave line, and a pitfall line: when the answer reads another table after the burn, interleave after the burn too and race two distinct tokens sharing the deciding key |
| 355 | R31, AC43 | Gate writer line beside "Write tests without `$this`": project helpers that take the test case are followed; their PHPStan `method.notFound` reports are named as noise, only missing symbols block |
| 356 | R31 AC43, R33 AC46 | Gate writer: never queue assertions under `Notification::fake()`, one fake per test; each new assertion run once against a hand-written stub to see it can pass at all. Testing note in testing.md (the fake's `send()` only records through `sendNow()`) |
| 357 | R31, AC41 | The 353 rule (a narrowed semantic, not only a signature) |
| 358 | R32, AC45 | Builder line under "A gate test you believe is wrong": locked gate tests that contradict each other or an older locked test: build to the spec, keep the rest green, report both under Open, never detect a test fake in production code |
| 359 | R33, AC46 | Pitfall line: Larastan types `make()` of a binding as its bound concrete class, so an `instanceof` guard reads `instanceof.alwaysTrue`; widen with `@var`, keep the guard |
| 360 | R32, AC45 | Builder line under the union lock-loop exception: macOS bash 3.2 has no associative arrays: parallel indexed arrays, exit nonzero on no paths, run under bash (zsh does not word-split) |
| 363 | R31, AC41 | Gate writer line: before choosing a design, name the locked tests asserting on each file it touches on `Constraints:`, with the amendment a different design would need |
| 364 | none | No pack change. A learning about GitHub's behavior: README already keeps the retarget-first recipe and states it is safe either way (AC40, locked in S12e). The row's proposal is a reproduction on a throwaway private repository, which creates a GitHub repository and needs the owner's go; it is not an agent or skill gap. Row stays open for that decision (see Open) |
| 367 | R31 AC43, R33 AC46 | The 356 rule; the testing note's source row cites both 356 and 367. That gate itself was fixed in that project; only the pack rule was open |
| 368 | R31, AC41 | The 353 rule (fixtures relying on the old behavior, listed under `Breaks later:` or amended in the same gate). Fixed in the project; the pack rule was open |
| 369 | R31 AC44, R32 AC44 | One line in the gate writer and one in the builder: a suite that compares the checkout before and after runs last, on a committed, frozen tree; a failure after a mid-run edit is void until rerun clean |
| 370 | R31, AC44 | Gate writer line in step 6: when auto mode refuses the checkout fallback, prove passability in a scratch worktree, and when that is refused too, by pattern checks against sample lines stated in the contract; never stop for it. This round used the scratch worktree (section 6) |

## 2. Gate writer rules (`tests/gate/test_gate_writer_locked_callers_fakes_and_proof_trees.py`)

A rule counts only when one line of `agents/laravel-gate-writer.md` carries all its operative words (tests/SkillContent/CONTRACT.md section 1).

1. AC41, rows 353, 357, 368: a line with `signature`, `semantic`, `locked`, `grep...`, `fixture`, `amend` and `Breaks later`, which also says `same round` or `same gate round`.
2. AC41, row 363: a line with `before choosing a design`, `locked test(s)`, `Constraints:` and `amendment`.
3. AC42, row 352: a line with `contract`, `plan block`, `header`, `API sketch` and `slice id` or `slice-named`, a negation (`never`, `not`, `no`) and `Open`.
4. AC43, row 354: a line with `single-use` (any separator), `after the burn`, `distinct tokens`, `share`/`shares`/`sharing` and `key`.
5. AC43, row 355: a line with `$this`, `helper(s)`, `test case`, `method.notFound` and `noise`.
6. AC43, rows 356 and 367: a line with `Notification::fake()`, `Queue::fake()`, `one fake` and `never`; and a line with `assertion`, `can pass at all` and `stub`.
7. AC44, row 369: a line with `frozen`, `tracked file(s)`, `unchanged` or `before and after`, and `void` or `rerun`.
8. AC44, row 370: a line with `auto mode`, `refus...`, `worktree` and `sample`.

## 3. Builder rules (`tests/gate/test_builder_contradicting_gates_and_bash_lock_loops.py`)

1. AC45, row 358: a line of `agents/laravel-builder.md` with `contradict`, `locked`, `production code`, `fake(s)`, `never`, `Open` and `spec`.
2. AC45, row 360: a line with `bash 3.2` (those words together), `associative`, `indexed`, `nonzero` (or `non-zero`), `no paths` and `zsh`.
3. AC44, row 369: the line of section 2 item 7, in the builder.

## 4. Pitfalls and testing notes (`tests/gate/test_pitfalls_queued_notifications_shared_keys_and_bindings.py`)

A pitfall counts when one line of a `laravel-pitfalls` reference carries it (the first such line over the references in file order), the reference keeps its Gap line, and its `## <stem>` section of the git-ignored `internal-docs/pitfall-sources.md` cites the row (`skills-gaps row N`, or `skills-gaps rows ..., N`), checked where `internal-docs/` exists. A testing note goes in `references/testing.md` under the same rules (`## testing`).

1. AC46, rows 356 and 367, a testing note: a line with `Notification::fake()`, `Queue::fake()`, `SendQueuedNotifications`, `ShouldQueue` and `alone`; the `## testing` source section cites row 356 and row 367.
2. AC46, row 354, any pitfall reference: a line with `burn`, `two tokens` or `distinct tokens`, `deciding key` (or `shared key`, `same key`) and `interleav...`; that reference's source section cites row 354. The probe put it in single-use-and-counters.md, after Pitfall 6's interleave bullet.
3. AC46, row 359, any pitfall reference: a line with `instanceof`, `alwaysTrue`, `@var` and `make(`; that reference's source section cites row 359. The probe put it in package-authoring.md, beside the swappable-collaborator bullets.

Evidence for the stack claims: `vendor/laravel/framework/src/Illuminate/Support/Testing/Fakes/NotificationFake.php` (`send()` calls `sendNow()`, which only records); Larastan ships `src/ReturnTypes/ContainerMakeDynamicReturnTypeExtension.php`, `ApplicationMakeDynamicReturnTypeExtension.php` and `AppMakeDynamicReturnTypeExtension.php`, which resolve `make()` through the container to the bound class.

## 5. Constraints

First-match pins on the same words (a pin takes the first line that matches its patterns and then asks it for more). Place each new line after the line named, or keep it free of the listed words; the probe placed every line as below and the whole non-DDEV suite passed.

- Gate writer, `test_agent_field_learnings.py` (row 141): the first line with `single-use`, `interleav`, `read` or `SELECT`, and `update`. Keep the row 354 line after the existing "A single-use gate also interleaves" line, or free of `update`.
- Gate writer, `test_gate_writer_env_traits_and_names.py`: the first line with `$this` and `pestphp/pest-plugin-phpstan` (keep that package name out of the row 355 line; say "the Pest PHPStan plugin"); the first line with `API sketch`, `greenfield` or `public API`, `top`/`first`/`start` and `contract` (keep the row 352 line free of `greenfield`, `public API`, `top`, `first` and `start`, or after the API sketch line).
- Gate writer, `test_s9c_gate_writer.py`: the first line with `Breaks later` and `grep` or `search`, then asked for `removed` or `renamed`; the first line with `amend`, `authori[sz]` and `locked gate file(s)`, then asked for `only` or `minimal` and `git diff --stat`; the first line with `(whole|full|entire) suite` and `passed`, `failed` or `count`, then asked for `Suite:`; the first line with `passab`, `spike|throwaway|probe` and `revert|git checkout|restore`. Put the row 353 line after the existing `Breaks later:` line (or give it `removed`), keep `authoriz...` out of it, keep `full suite`, `passed`, `failed` and `count` out of the row 369 line, and keep the row 370 line free of `revert`, `restore` and `git checkout`.
- Gate writer, `test_gate_writer_briefs_and_proofs.py`: the first line with `passability`, `worktree` (or a `tests/` stub) and `src`. Keep `src` out of the row 370 line, or put it after step 6's existing worktree line.
- Builder, `test_s9c_builder.py`: the first line with `zsh`, `variable` and `function`, `bash script` or `array`, then asked for `command`; the `Shell.` bullet of `## Environment` matches first today, so the row 360 line (which names zsh, a variable and arrays) must stay after it. The first line with `brief`, `contradict` or `conflict`, and `gate wins`: keep `gate wins` out of the row 358 line, or `brief`.
- Builder, `test_lock_loops_and_builder_handoffs.py`: the first line with `loop`, `union` and `summary line`. Keep the row 360 line free of `union` or `summary line`.
- Pitfalls, `test_pitfalls_cache_and_concurrency.py`: row 141 takes the first line over the references with `interleav`, `read` or `SELECT`, `update` and `different`; row 111 the first with `interleav`, `double`, `add` and `atomic`. Keep the row 354 line free of `update` and `double`, or after Pitfall 6's first bullet.
- `test_testing_notes.py` (row 175): the first testing.md line with `queue:work` and `--stop-when-empty`; keep `queue:work` out of the row 356 note.
- Every Illuminate name a skill or agent adds must exist in the pinned framework (`scripts/laravel_source.py`): the probe's `Notification::fake()`, `Queue::fake()`, `SendQueuedNotifications`, `ShouldQueue`, `sendNow()`, `QueueFake`, `app()->runningUnitTests()`, `travel()` and `freezeTime()` passed `sh scripts/check.sh`.
- The agent files stay under the 48 KB startup budget (`agent_budget.py`): the builder is at 40.0 KB before this slice, about 41.2 KB with the probe's lines.
- Shipped text names no private project (`test_skill_content_hygiene.py`): generic examples only (two links for one address, an account lookup).
- No em dashes in shipped text.

## 6. Open

- Row 352 against this repository's own convention: the pack keeps its gate contracts under slice-named paths (`tests/S12e/CONTRACT.md`, this file), which the new rule tells a gate writer to refuse in a project. The pack's own briefs name the path explicitly; default: the pack keeps its historic `tests/<slice>/CONTRACT.md` layout (its specs are internal and the rule targets consumer projects), and the rule allows "a neutral path the project already uses". Confirm, or rule a move.
- Rows 353, 357, 368: the rule amends only when the brief rules the change breaking; without that ruling the gate writer stops and asks, naming the locked files. Row 353's second proposal (a brief template naming the locked files a breaking change touches) is not gated: `docs/brief-format.md` is the outside builder's brief, not the gate writer's, and the gate writer now greps them itself. Confirm or ask for a template line.
- Row 360: gated in the builder only. The reviewers and the `laravel-gated-build` skill also describe the union lock loop; default: they point at the builder's recipe and get no line. Confirm, or extend.
- Row 364: no pack change in this slice; the row stays open until the owner decides whether to run the reproduction (a throwaway private repository, UI delete against `gh pr merge --delete-branch`). Default: close it as "no pack change, README safe either way (AC40)" if no reproduction is wanted.
- Row 369: gated in the builder and the gate writer; the reviewers rerun the suite too. Default: no reviewer line.
- Placement of the row 354 and 359 pitfall lines is the builder's choice within the Constraints above (any reference, with its source row).
- `plan.md` ends with a stray decisions row (2026-11-27, consolidation before every release) after `## Risks`, outside the PRD's decisions log. Not touched; flag for the owner.

## 7. Proofs

- Red on develop (7f720c1) plus the gate commits, each on its own assertion: the 16 Python cases (9, 3 and 4 per file) fail with `no single paragraph or bullet states: ...`, `laravel-pitfalls/references/testing.md has no paragraph or bullet that states: ...` and `no laravel-pitfalls reference has a paragraph or bullet that states: ...`, never on an import or a missing file.
- Passable, proven in a scratch worktree (`git worktree add --detach` in the session scratchpad, the checkout untouched, row 370's fallback): with the three gate files copied in, the git-ignored pitfall-sources.md copied in, and a mutation of one line per rule (eight gate writer lines, three builder lines, a testing note, a single-use pitfall bullet, a package-authoring bullet, and three source rows citing 354, 359, and 356 and 367), all 16 cases went green. The first probe wording of the bash line ("host bash is 3.2") missed the `bash 3.2` pattern; reworded to "bash 3.2", green. Under the mutation `sh scripts/check.sh` passed (symbols, agent budget, facts, lexical, deny list) and every gate file that starts no DDEV project passed (71 files, 888 run, 2 skipped); of the rest, test_s3, test_s8_round3, test_branches_docs_and_gated_build_reset, test_s7 and test_s1 ran with two failures from the worktree itself (a DDEV project already registered for the main checkout, and the git-ignored internal-docs/spikes/s1.md absent), none on agent or skill text. The worktree was removed (`git worktree list` shows the checkout only).
- Static analysis: the gate has no PHP file; the three Python files import only the standard library and `skill_content`.
- Format: none (no Python formatter in this repo; no Pint or other formatter in vendor/bin or the composer scripts).
- Secret scan, one path per call: `ddev exec gitleaks dir --no-banner <file>` on each gate file, each `no leaks found` with the scanned size matching the file (6551, 3066, 3144 bytes, and this contract).

## 8. Suite on the gate tip

`sh scripts/check.sh` passes. `ddev exec vendor/bin/pest`: 840 passed, 0 failed. `env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate`, run on the committed gate tip with no edit during the run: 1094 run, 16 failures, 3 skipped: exactly the 16 new cases of sections 2 to 4 (9, 3 and 4), nothing else.

## 9. Gate commits

One commit per file, subjects `test(gate): S12f <path>`: d60b2d0 (tests/gate/test_gate_writer_locked_callers_fakes_and_proof_trees.py), 2488b92 (tests/gate/test_builder_contradicting_gates_and_bash_lock_loops.py), 5c0acf7 (tests/gate/test_pitfalls_queued_notifications_shared_keys_and_bindings.py), then this contract. The lock check may run as one loop over the union of these commits and paths (tests/S12c/CONTRACT.md section 3.1).
