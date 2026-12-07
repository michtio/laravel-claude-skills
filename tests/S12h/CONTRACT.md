# Gate contract: group flags, sibling worktrees, staging, draft plans, lock keys and store doubles (pack side)

Slice S12h of the laravel-layer spec, pack side: the findings a package's gate, build and deep review and a second package's index ruling logged as rows 381 and 383 to 390 of the git-ignored `internal-docs/skills-gaps.md`. Rows 382 and 391 belong to another slice and are not gated here. New requirements R37 (planner, gate writer, builder group flags; the sibling worktree), R38 (builder staging and Spec gate, deep reviewer grep) and R39 (pitfalls and testing notes) with AC54 to AC62 (PRD, decisions log 2026-11-29). The rulings below are the orchestrator's, pending the owner; where the gate writer had to choose, the contract says so.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes each row in `skills-gaps.md` with the commit that fixed it (status cell edited in place, the file never rewritten).

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_group_flags_and_sibling_worktrees.py'
python3 -m unittest discover -s tests/gate -p 'test_builder_staging_draft_plans_and_arch_grep.py'
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_secondary_index_locks_ipv6_buckets_and_store_doubles.py'
sh scripts/check.sh
ddev exec vendor/bin/pest
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run (`test_benchmark` compares the checkout before and after). The Python files carry AC54 to AC62 in their class docstrings.

## 1. Triage and design choice

Nine rows, nine pack changes, folded into eleven lines; none is closed as a learning only.

| Row | Requirement | Design (smallest change that would have prevented the miss) |
|---|---|---|
| 381 | R39, AC60 | Pitfall paragraph in concurrency.md after S12g's gap-lock paragraph: a locking read through a secondary index whose columns the same transaction's write changes (a burn that nulls an indexed column) can deadlock two lockers of one range on InnoDB; read the candidate ids unlocked, lock them by primary key (`whereKey($ids)->...->lockForUpdate()`), recheck the predicate, and trust a new lock index only after several racer runs |
| 383 | R37, AC54, AC55 | One line each in the planner (step 5), the gate writer (step 5, with `--list-tests` on the plan's literal gate command) and the builder: a gate on several groups is one `--group=` flag per id, because Pest 4 on PHPUnit 12 reads a comma list as one group name; a testing note with the symptom (`No tests found`); a scan of shipped Pest commands for comma lists (none today: green by design, red when one is added). The row's spec-skill half is outside this pack: the planner is the pack's plan writer |
| 384 | R37, AC56 | Gate writer line after the DDEV worktree line (step 6): a relative Composer path repository resolves from the worktree's own path, so the sibling is made reachable at the same relative path inside the mount (a link for the probe), removed after |
| 385 | R39, AC62 | Testing note: `ArrayStore` has no `add()` (`Repository::add()` falls back to `get` then `put`) and its `increment()` on a missing key sets no expiry (as Redis `INCRBY`); a subclass with an atomic `add()` that drops the key once stages the counter-expired race in-process, pinning the fixed window's `touch` step without Redis; moving the clock back stages a future window start |
| 386 | R39, AC61 | Pitfall bullet in single-use-and-counters.md (Pitfall 5, after the several-buckets bullet): a per-IP throttle bucketing IPv6 by /64 unwraps IPv4-mapped (`::ffff:0:0/96`) and NAT64 (`64:ff9b::/96`) addresses to their IPv4 first, with a test row per form |
| 387 | R39, AC62 | Testing note after the existing counting-hash note (row 345, which already says the contract gets `hash.driver`): bind a counting decorator as `hash.driver` and `forgetInstance()` the singleton consumer that captured the old hasher |
| 388 | R38, AC57 | Builder bullet after Commits: `git rm` and `git mv` stage at once, so delete and rename with plain `rm` and `mv`, stage at commit time with `git add -A -- <paths>`, check `git diff --cached --name-status` |
| 389 | R38, AC58 | Builder Spec gate bullet (amended, section 10): a brief pointing at a draft plan block is refused and the builder says so instead of building; a review follow-up of an approved slice is briefed against that approved slice's block (and the approved PRD's rulings) and cites it; the standard is not relaxed |
| 390 | R38, AC59 | Deep reviewer: the architecture-test check greps `(^|[^_[:alnum:]])arch\(` (or `\barch\(`) and names `array_search(` as the false positive; the bare `` `arch(` `` substring goes |

Stack evidence, pinned framework (`vendor/laravel/framework`, v13.44.1): `Illuminate/Cache/ArrayStore.php` has no `add()` and `increment()` (line 129) calls `forever()` on a missing key; `Illuminate/Cache/Repository.php` `add()` (line 500) calls the store's `add` only when `method_exists`, else `get` then `put`; `Illuminate/Hashing/HashServiceProvider.php` binds `hash.driver` as `$app['hash']->driver()` (line 21), and `Illuminate/Foundation/Application.php` aliases `Illuminate\Contracts\Hashing\Hasher` to `hash.driver` (line 1668); `Illuminate/Container/Container.php` `forgetInstance()` (line 1739).

## 2. Group flags and sibling worktrees (`tests/gate/test_group_flags_and_sibling_worktrees.py`)

A rule counts only when one line of the named file carries all its operative words (tests/SkillContent/CONTRACT.md section 1). The group-flag words, shared by items 1 to 4: `--group`, `comma`, `one group` or `single group`, and `repeat...`, `one --group= per`, `per id` or `each id`.

1. AC54, row 383, agents/laravel-planner.md: a line with the group-flag words.
2. AC54, row 383, agents/laravel-gate-writer.md: a line with the group-flag words, which also says `--list-tests` and `plan`.
3. AC54, row 383, agents/laravel-builder.md: a line with the group-flag words.
4. AC55, row 383, testing.md: a line with the group-flag words and `PHPUnit 12` or `Pest 4`, which also says `No tests found`; the `## testing` source section cites row 383.
5. AC55, row 383: no shipped file (`agents/*.md`, `resources/**/*.md`, `resources/**/*.php`, `docs/**/*.md`, `README.md`, `src/**/*.php`, `src/**/*.stub`, `src/**/*.md`) has a line matching `pest[^`\n]*--group[= ]['"]?[^\s`'",]+,` (a Pest command with a comma list in one `--group` flag, inside one code span); the scan asserts it found at least one shipped Pest command with `--group` (today the planner and testing.md). A paired dataset checks the pattern: three comma commands caught, repeated flags and prose naming `--group=R3,R4` without a pest command in the same span passed. Green by design.
6. AC56, row 384, agents/laravel-gate-writer.md: a line with `worktree`, `path repositor...`, `relative`, `sibling`, `symlink` or `link` and `remov...`, which also says `mount`.

## 3. Builder and deep reviewer (`tests/gate/test_builder_staging_draft_plans_and_arch_grep.py`)

1. AC57, row 388, agents/laravel-builder.md: a line with `git rm`, `git mv`, `stag...`, `plain rm` (or `bare`, `ordinary`; backtick optional), `git add -A -- ` (or `--all`), which also says `git diff --cached --name-status` and `mv`.
2. AC58, row 389 (amended, section 10), the `## Spec gate` section of agents/laravel-builder.md: a line with `draft`, `plan block`, `brief` and `refuse...`, which also says `follow-up`, `approved slice`, `cite(s)` and `instead of building`; and no line of the section says `stand(s) in`.
3. AC59, row 390, agents/laravel-reviewer-deep.md: a line with `architecture test(s)`, `grep` and the literal `(^|[^_[:alnum:]])arch\(` or `\barch\(`, which also says `array_search(`; and the file has no `` `arch(` `` (a backticked bare substring).

## 4. Pitfalls and testing notes (`tests/gate/test_pitfalls_secondary_index_locks_ipv6_buckets_and_store_doubles.py`)

A pitfall counts when one line of a `laravel-pitfalls` reference carries it (the first such line over the references in file order), the reference keeps its Gap line, and its `## <stem>` section of the git-ignored `internal-docs/pitfall-sources.md` cites the row, checked where `internal-docs/` exists. A testing note goes in `references/testing.md` under the same rules (`## testing`).

1. AC60, row 381, any pitfall reference: a line with `secondary index`, `deadlock`, `primary key`, `whereKey(` and `lockForUpdate()`, which also says `unlocked` (or `without a lock`), `racer` and `several`, `repeated`, `many` or `multiple runs`.
2. AC61, row 386, any pitfall reference: a line with `IPv6`, `/64`, `::ffff:` and `64:ff9b::`, which also says `IPv4-mapped`, `NAT64`, `bucket...` and `unwrap`, `map(s/ped) back` or `extract`.
3. AC62, row 385, testing.md: a line with `ArrayStore`, `add()`, `subclass`, `increment` and `no expiry`, `no TTL`, `without an expiry` or `forever`, which also says `touch`, `in-process` or `without Redis`, and `future`.
4. AC62, row 387, testing.md: a line with `Hasher`, `hash.driver`, `decorat...` and `forgetInstance(`, which also says `singleton`.

## 5. Constraints

First-match pins on the same words (a pin takes the first line that matches its patterns and then asks it for more, or checks the source section of that line's file). The probe placed every line as below and the gate suite stayed green apart from the cases section 7 names.

- Pitfalls, reference order for `pitfall()`: authorization, command-trust, concurrency, docs-claims, edge-validation, environments, idempotency, package-authoring, pii-logs, population, queued-payloads, sessions, single-use-and-counters, testing, transactions. A line in an earlier file that matches an older pin moves that pin's source check to the earlier file's section.
- Row 381 line in concurrency.md (it precedes edge-validation.md and single-use-and-counters.md), `test_pitfalls_cache_and_concurrency.py` and others: keep out of it `REPEATABLE READ` together with `gap lock` and `deadlock` (row 151), `1213` (row 154), `plain read` (row 154), `attempts` with `retr` (row 151), `alone`, `not the fix`, `does not stop` with `index` and `deadlock` (row 154), `insert first` (row 287), `interleav` (rows 111, 141) and `Postgres` (row 101, `whereKey` + `Postgres` + `MySQL` in edge-validation.md). The probe's paragraph says "a gap the waiting locker already holds", never "gap lock".
- Row 386 bullet in single-use-and-counters.md: keep `fixed order` out of it (row 159: several buckets, fixed order).
- Rows 385 and 387 notes in testing.md (also scanned by `pitfall()`): keep out `every store` (row 286), `racer` (rows 130, 290), `Hash::partialMock` (row 345: keep the existing counting-hash note the first match, the probe's row 387 line goes after it), `per call` (row 201), and `provider` or `register` with `false` (row 60); keep `interleav` out (rows 111, 141).
- Row 383 testing note: place it after the existing `--list-tests --group=AC8` note (rows 162 and 163 take the first line with `--group=` and `word|filter|description`, and with `--list-tests` and `--group`; no follow-up asks, but keep them on the shipped lines). In the bad example keep no `pest` command in the same code span as the comma list, or the AC55 scan catches it: the probe writes `(`--group=R3,R4`)` as its own span.
- Planner: `test_readable_test_names.py` (row 162) takes the first line with `--group=` and `word|filter|description` and asserts the slice-named filter example is gone; the probe appended the row 383 sentence to step 5.
- Gate writer: the S12g DDEV worktree line (row 376) is the first with `DDEV`, `worktree`, `mount` and `own vendor/`; keep the row 384 line after it, or keep `own vendor/` out of it. Keep `passability` and `src` out of the row 384 line (`test_gate_writer_briefs_and_proofs.py`: the first line with `passability`, `worktree` and `src`), and `auto mode` (S12f row 370). The probe put it right after the DDEV worktree line, and the row 383 line as a sub-bullet under step 5.
- Builder: `test_s9c_builder.py` (row 55) takes the first line with `nothing is staged` (or `stage nothing`) and `git commit -- ` and asks for the order `git add -- `, `git diff --cached --name-only`, `git commit -- ` and `deletion`: keep the row 388 bullet after the Commits bullet, or keep one of those two phrases out of it (the probe's bullet has neither). Row 56 reads only the Revert-to-prove section. `test_s8.py` needs `refuse to start` somewhere in the builder: keep it.
- Deep reviewer: `test_s9.py` needs `architecture tests` and `(pest|architecture tests?)[^.]{0,300}isolat` in the file: the probe kept "a Pest run, so only when the suite is isolated" on the same line, with no period between.
- Every Illuminate name a skill or agent adds must exist in the pinned framework (`scripts/laravel_source.py`): the probe's `whereKey()`, `lockForUpdate()`, `Repository::add()`, `increment()`, `forgetInstance()`, `app()->instance()` and `travelTo()` passed `sh scripts/check.sh`.
- The agent files stay under the 48 KB startup budget (`agent_budget.py`): the builder is at 41.2 KB before this slice; the probe's three builder bullets add about 1 KB.
- Shipped text names no private project (`test_skill_content_hygiene.py`): generic examples only (a claim, an indexed `subject` column, `CountingHasher`).
- No em dashes in shipped text.

## 6. Open

- Row 389: ruled (section 10): no relaxation; a brief against a draft plan block is refused.
- Row 383: the comma rule goes in the planner, gate writer and builder, plus the testing note. Default: no reviewer line (reviewers rerun the command the hand-back names; a comma list there answers "No tests found", which the reruns already report as a failed rerun).
- Row 383: the spec-driven-development skill's plan gate lines live outside this pack. Default: no change here; the owner's spec skill has no comma list today (checked by grep).
- Row 384: the link is the probe's, never committed. Default: no shipped `.gitignore` or DDEV mount change.
- Row 386: NAT64 unwrap covers the well-known prefix `64:ff9b::/96` only. Default: no network-specific prefixes (`64:ff9b:1::/48` or an operator's own) in the line.
- Row 387: the existing counting-hash note (row 345) stays; the new line adds the decorator case for a class you cannot change. Default: two lines, not a merge.

## 7. Proofs

- Red on develop (e38d98f) plus the gate commits, each on its own assertion: 12 Python cases fail (5, 3 and 4 per file) with `no single paragraph or bullet states: ...`, `laravel-pitfalls/references/testing.md has no paragraph or bullet that states: ...` and `no laravel-pitfalls reference has a paragraph or bullet that states: ...`, never on an import or a missing file. Two cases are green by design (AC55's pattern dataset and its scan of shipped commands).
- Passable, proven in a scratch worktree (`git worktree add --detach` in the session scratchpad, the checkout untouched): with the three gate files and the git-ignored pitfall-sources.md and deny-list.txt copied in, one candidate line per rule (the planner sentence, two gate writer lines, three builder bullets, the deep reviewer line, three testing.md notes, a concurrency.md paragraph, a single-use-and-counters.md bullet) and three source rows (concurrency citing 381; single-use-and-counters citing 386; testing citing 383, 385 and 387), all 14 cases went green and `sh scripts/check.sh` passed (symbols, agent budget, facts, lexical, deny list). The gate suite minus the five files that start a DDEV project (test_s3, test_s8_round3, test_branches_docs_and_gated_build_reset, test_s7, test_s1) under that mutation: 1056 run, 9 failures, 1 error, 2 skipped, every one from the worktree itself (no vendor/ in the worktree, DDEV refuses a second project for the main checkout's name) in test_runnable_install_blocks, test_s6b, test_s7_round2, test_s9b_ddev (one failure and the FreshPackageOnMysql setUpClass error) and test_s9d1_tools, the same files as tests/S12g/CONTRACT.md section 7, none on agent or skill text. The worktree was removed (`git worktree list` shows the checkout only).
- Static analysis: the gate has no PHP file; the three Python files import only the standard library and `skill_content`.
- Format: none (no Python formatter in this repo; no Pint or other formatter for Python in vendor/bin or the composer scripts).
- Secret scan, one path per call: `ddev exec gitleaks dir --no-banner <file>` on each gate file and this contract.

## 8. Suite on the gate tip

`sh scripts/check.sh` passes. `ddev exec vendor/bin/pest`: 840 passed, 0 failed. `env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate`, run on the committed gate tip (bbbb3e4, this contract untracked and unchanged) with no edit during the run: 1120 run, 12 failures, 3 skipped: exactly the 12 new cases of sections 2 to 4 (5, 3 and 4), nothing else.

## 9. Gate commits

One commit per file, subjects `test(gate): S12h <path>`: 90aee51 (tests/gate/test_group_flags_and_sibling_worktrees.py), 6804842 (tests/gate/test_builder_staging_draft_plans_and_arch_grep.py), bbbb3e4 (tests/gate/test_pitfalls_secondary_index_locks_ipv6_buckets_and_store_doubles.py), then this contract. The lock check may run as one loop over the union of these commits and paths (tests/S12c/CONTRACT.md section 3.1).

## 10. Amendment: row 389 ruling (orchestrator, pending the owner)

The ruling on section 6's first question: the standard is not relaxed. The builder's Spec gate keeps "refuse without an approved plan block"; a review follow-up of an approved slice is briefed against that approved slice's block (and the approved PRD's rulings) and cites it; a brief pointing at a draft plan block is refused, and the builder says so instead of building. R38 and AC58 are amended in the PRD (decisions log 2026-11-29, S12h gate amendment).

Amendment mode, only the AC58 case and the module docstring line that described it, one commit: tests/gate/test_builder_staging_draft_plans_and_arch_grep.py, 11 insertions, 10 deletions (`git diff --stat 6804842 ca7300d -- tests/gate/test_builder_staging_draft_plans_and_arch_grep.py`), commit ca7300d. The lock for that file moves to ca7300d; the other two gate files stay locked at 90aee51 and bbbb3e4.

Red on the amended gate tip, on its own assertion: `no single paragraph or bullet states: a brief pointing at a draft plan block is refused, and the builder says so instead of building; a review follow-up is briefed against the approved slice's block and cites it`.

Passable, proven in a scratch worktree: with one Spec gate bullet ("**Draft plan.** A brief pointing at a draft plan block is refused: write no code and say so on the hand-back instead of building; a review follow-up of an approved slice is briefed against that approved slice's block (and the approved PRD's rulings) and cites it."), placed right after the "Refuse to start without one" bullet, the AC58 case went green, and test_s8, test_s9c_builder, test_readable_test_names and test_lock_loops_and_builder_handoffs stayed green. The worktree was removed.

Constraints for the rewritten line: one line of the `## Spec gate` section carries `draft`, `plan block`, `brief`, `refuse` (or `refused`), `follow-up`, `approved slice`, `cite`/`cites` and `instead of building`; no line in that section says `stand in` or `stands in`; keep `refuse to start` in the file (test_s8).
