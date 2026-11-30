# Gate contract: field learnings from two packages' S5, S13 and S20 rounds (S20 review included) and the pack's setup rerun

Slice S12p of the laravel-layer spec. Gaps rows 449 to 461: eight pitfall items, four gate writer rules, a builder procedures line, an orchestrator line and a runner guideline line. New requirements R74 to R78 with AC148 to AC162 (PRD, decisions log 2026-11-30). Every choice below is the orchestrator's, pending Michael.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes rows 449 to 461 in `skills-gaps.md` with the commit that fixed them (status cell edited in place, the file never rewritten).

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_pitfalls_method_injection_package_auth_racers_event_facts_and_traces.py'
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_dependency_reds_old_input_and_claim_reverts.py'
python3 -m unittest discover -s tests/gate -p 'test_builder_grep_f_and_setup_rerun_manifest.py'
ddev exec vendor/bin/pest tests/Profile/RunnerAppKeyTest.php tests/Profile/RunnerOneRunPerDatabaseTest.php tests/Profile/RunnerOrphanedRunsTest.php tests/Profile/RunnerHostLoopAndLarastanCacheTest.php tests/Profile/RunnerPathListTest.php tests/Profile/RunnerQuotingTest.php
sh scripts/check.sh
ddev exec vendor/bin/pest
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run (`test_benchmark` compares the checkout before and after), and with no scratch worktree inside the checkout.

## 1. Triage: one decision per row

| Row | Decision | Where the rule lives | Builder bytes |
|---|---|---|---|
| 449 | Pitfall item, folded into the constructor-capture neighbourhood | `package-authoring.md`: the first line naming `Event::fake` and a constructor is today the singleton bullet (Pitfall 6); extend it with the controller case, or move the controller case ahead of it (R74, AC148) | 0 |
| 450 | Pitfall item | suggested `package-authoring.md`, a new pitfall (R74, AC149) | 0 |
| 451 | Builder procedures line | `builder-procedures.md`, next to the mutation script line (R76, AC157) | 0 |
| 452 | Orchestrator rule | gated-build `references/orchestrator.md`, suggested new `## Setup runs` section (R77, AC158) | 0 |
| 453 | Gate writer rule | `## Test design` (R75, AC154) | 0 |
| 454 | Gate writer line extended, not copied | the form-post enumeration line AC103 pins (R75, AC155) | 0 |
| 455 | Pitfall item | suggested `testing.md` `## Concurrency gates in a package` (R74, AC150) | 0 |
| 456 | Pitfall item | suggested `sessions.md`, a new pitfall (R74, AC151) | 0 |
| 457 | Pitfall item and gate writer rule | `single-use-and-counters.md` Pitfall 6 (R74, AC152); gate writer, near the single-use interleave line (R75, AC156) | 0 |
| 458 | Pitfall item | suggested `testing.md`, near the `#[\SensitiveParameter]` reflection line (R74, AC153) | 0 |
| 460 | Corrects row 456's capture (one instance bound at boot, listened to as that object, never scoped; a frame per watch; more than one report fails closed), adds a pitfall item (the proved value re-checked inside the lock) and a gate writer rule (an Octane-clone sandbox test) | `sessions.md`, the row 456 line (AC151) and a new item (R74, AC160); gate writer `## Test design` (R75, AC161) | 0 |
| 461 | Pitfall item | suggested `package-authoring.md`, a new pitfall on listener-fed state under Octane (R74, AC162) | 0 |
| 459 | Runner guideline line, packages only (an app has its `.env`) | `RunnerGuidelinePlanner` (R78, AC159) | 0 |

No builder text: its startup stays 42625 of AC125's 43008.

## 2. Pitfalls (`tests/gate/test_pitfalls_method_injection_package_auth_racers_event_facts_and_traces.py`, R74)

Each case reads the first line over the laravel-pitfalls references in file order that matches its leading patterns, then asserts the rest; the reference keeps its Gap line and its `internal-docs/pitfall-sources.md` section cites the row.

1. AC148 (row 449): leading `Event::fake` and `constructor`; also inject... `method(s)`, never ... `constructor`, `swap(s)`, `resolv...`, `Octane`.
2. AC149 (row 450): leading `AuthenticationException` and `redirectTo`; also `guard(s)`, `auth:`, `registration`, `request time`, `route('login')` or login ... route, `never`, `401`, `url.intended`, only when ... exists/registered or `Route::has(`.
3. AC150 (row 455): leading `NotificationSending` and `racer(s)`; also `sync`, `report(s)`, credential/token/code, `oldest first`, `newest`, `burn(s)` or `hide(s)`.
4. AC151 (rows 456 and 460): leading `armed` and `listener`; also only ... `event(s)`, instance ... `boot` (either order), `object`, never ... `scoped` (or `#[Scoped]`), `clear...`, `kind(s)`, `origin(s)`, `stack` or `frame(s)`, never ... `closure`, `last event`, `Event::fake(`, `more than one`, `safe answer` or `fail(s) closed`. Row 456's own recipe (a `#[Scoped]` class fed by a class-string listener) is what row 460 found broken under Octane, so the line must refuse a scoped service.
5. AC152 (row 457): leading `revert...` and `matched rows`; also `PostgreSQL`, `MySQL` or `MariaDB`, `changed rows`, `same value` or `same step`, `affected-row`, `together` or `both`, `never`.
6. AC153 (row 458): leading `exception_ignore_args` or `exception_string_param_max_len`, and `trace(s)`; also `getTraceAsString()`, `in force` or `while`, `afterEach`, `restor...`, `SensitiveParameter`, `mutation`, `red`, `never` or `not`.
7. AC160 (row 460): leading `inside the lock` and `proved`/`proves`/`proven`; also `address`, `compar...`, not just/only ... `flag`, `chang...`, `never` or `refus...`.
8. AC162 (row 461): leading `CurrentApplication` and `class-string`; also `Octane`, `clone(s)`, `dispatcher`, `base app`, `facade(s)`, never ... `scoped`, instance ... `boot`, `without installing` or `without Octane`. Source row 461.

Security decisions pinned as phrases: AC149 (condition: the package's own sign-in route only when it exists; default: JSON 401; refusal: never the app's `login` route), AC151 (condition: a fact reported only on an event; default: the safe answer when nothing or more than one report was captured; refusal: never a scoped service, never a closure per call, never the last event), AC160 (condition: a change between the proof and the lock; check: compare the proved value, not only the flag; refusal: never verified), AC153 (condition: render while the settings are in force; default: restore in `afterEach`; refusal: `never` or `not`).

Red on develop (b8252f2), all eight: AC148 `pitfall-sources.md `## package-authoring` has no source line citing skills-gaps row 449` (the first match is the singleton bullet, which also fails four of its five patterns: inject ... methods, never ... constructor, swap, Octane; without internal-docs/ the red is `Regex didn't match: '(?i)\binject\w*\b[^.;]{0,60}\bmethods?\b'`); AC149 to AC153, AC160 and AC162 `no laravel-pitfalls reference has a paragraph or bullet that states: ...`.

## 3. Gate writer (`tests/gate/test_gate_writer_dependency_reds_old_input_and_claim_reverts.py`, R75)

1. AC154 (row 453): first line with `dependency` and `previous`; also `sha`, `red`, `green`, `contract`, `red on develop`, only ... old/previous.
2. AC155 (row 454): the line AC103 takes (`form`, `enumerat`, `flash`); also `_old_input`, `posted`, `equal` / `same values` / `same fields`, `same address`, `not a leak`. Extends that line; a second copy fails because the first match is the old line. Security decision pinned: condition (what is posted), default (equal fields or the same address), why (not a leak).
3. AC156 (row 457): first line with `revert` and `affected.row`; also `PostgreSQL`, `MySQL`, `changed rows`, `matched rows`, `together` or `both`, `engine`, `never`.
4. AC161 (row 460): first line with `Octane` and `clone`; also `listener(s)`, `action` or `read(s)`, `rebind...`, `first request`, `without installing` or `without Octane`.

Red on develop: AC154, AC156 and AC161 `no single paragraph or bullet states: ...`; AC155 `Regex didn't match: '_old_input' not found in '- A form-post enumeration comparison ...'`.

## 4. Builder procedures and orchestrator (`tests/gate/test_builder_grep_f_and_setup_rerun_manifest.py`, R76, R77)

1. AC157 (row 451): first line of `builder-procedures.md` with `grep -F`; also `cmp`, `restor...`, `report(s/ed)`, `never`, `regex`, `count` or `grep -c`. A second case asserts `agents/laravel-builder.md` carries no `grep -F` (green on develop; it guards AC125's budget, not the criterion).
2. AC158 (row 452): first line over gated-build SKILL.md, then `references/*.md` in name order without `as-builder.md` and `builder-procedures.md`, with `rerun` and `manifest`, in a reference SKILL.md names (orchestrator.md is named); also `.ai/claude-skills-setup.json`, `first setup`, decision or ruling, `without`.

Red on develop: AC157 `no single paragraph or bullet states: builder-procedures.md: ...`; AC158 `no line of laravel-gated-build (SKILL.md or an orchestrator reference it names) states: ...`.

## 5. Runner guideline (`tests/Profile/RunnerAppKeyTest.php`, R78)

AC159 (row 459): for the `package` fixture on DDEV and on the host, after `claude-skills:setup --yes`, exactly one line of `.ai/guidelines/claude-skills-runner.md` contains `MissingAppKeyException`; it contains `APP_KEY=base64:`, `openssl rand -base64 32`, `throwaway`, and never ... commit. Red on develop: `Failed asserting that actual size 0 matches expected size 1.` in both cases.

## 6. Constraints

- Every existing locked pin stays green. No amendment.
- Gate writer first-match pins: AC103 (`form`, `enumerat`, `flash`) takes the line AC155 extends. The AC154 and AC156 lines must not take an earlier pin's first match (the probe of section 8 placed AC154 at the end of `## Test design` and AC156 right after the single-use interleave line, and every gate writer file stayed green).
- Pitfall first-match pins: AC134 (`per-request` with `controller`) stays on Pitfall 8; the AC148 text must not carry `per-request`. Single-use Pitfall 6's first paragraph carries `matched rows` without `revert`; keep it so, or AC152 takes it.
- Orchestrator: AC123 (`checkout` plus `resum...`), AC124 (`sibling` plus `consumer`), AC132 (`brief` plus `per-engine`) and AC145 (`brief` plus `return type`) take the first match over the same file list; the AC158 line carries none of those pairs.
- Runner guideline: the AC159 line carries no `orphan` (AC133), no `variable` (R57), no `metacharacter`/`pipe`, no `${=`, no `clear-result-cache` and no "one suite run per test database". No new Pest description names PHPStan (`test_s3.py` filters on it). testing.md's app-key line (a key never goes into `phpunit.xml`) stays as it is.
- Budgets: the builder adds nothing (AC125); every agent under 48 KB (gate writer 36386 before this slice).
- Spelling: US (`behavior`, never `behaviour`); test_s9b_project_files and test_s9c_owner_rules scan the agent files.
- Sources: each new pitfall's section in the git-ignored `internal-docs/pitfall-sources.md` cites its row (449, 450, 455, 456, 457, 458). Shipped text: no private project or package name, generic examples, no em dashes; the symbol check resolves every Illuminate symbol named (`AuthenticationException`, `Route::has`, `Scoped`, `NotificationSending`); `CurrentApplication::set()` is laravel/octane's, not the framework's, so it needs a `scripts/data/symbol-allow.tsv` line (the probe added one).

## 7. Open (orchestrator defaults, pending Michael)

1. Row 449 lands where the first `Event::fake` plus constructor line already is (the singleton capture bullet), not as a second copy in Pitfall 8.
2. Row 452 goes to the orchestrator reference only, not the README setup section.
3. Row 457 is split: the pitfall extends single-use Pitfall 6, the gate writer gets the engine rule.
4. Row 459 is a runner guideline line for packages (a throwaway key per run, never a committed key), not a setup-owned `APP_KEY` pin in the PHPUnit file: testing.md already rules a key out of the PHPUnit file, and a fixed key from a public package would be a committed secret in every repo. An app is not covered: its `.env` holds the key.
5. Row 451 lives only in builder-procedures.md, not the gate writer (whose mutation line already has the `cmp` restore check).
6. Rows 460 and 461 are in this slice (the coordinator renumbered the duplicate 456 to 461 mid-slice); row 456's AC151 pins the corrected recipe, not the scoped one the row first gave.

## 8. Proofs

- Red on develop (b8252f2) with the gate files in place: 15 Python cases (AC148 to AC158, AC160 to AC162) and 2 Pest cases (AC159), each on its leading assertion, never an import or a missing file, as in sections 2 to 5. The builder-agent guard case is green on develop by design.
- Passable, proven in a scratch worktree of the branch inside the project mount (`git worktree add --detach internal-docs/s12p-wt`, git-ignored, removed afterwards) with the git-ignored `pitfall-sources.md`, `deny-list.txt` and `spikes/` copied in and `vendor/` copied: a probe of every line of section 1 plus a source row per pitfall item. Results: the three new Python gate files green; the runner Pest files plus RunnerGuidelinePublishingTest and RunnerGuidelineAdvisoryTest 24 passed; the full Pest suite 879 passed; with `CurrentApplication::set()` allow-listed; `sh scripts/check.sh` all gates passed; the full gate suite in the worktree (`env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate`, probe committed, no edit during the run) 1218 run, 4 failures, 3 skipped, all four from the worktree itself as in S12j to S12o (test_runnable_install_blocks, test_s6b, test_s7_round2, test_s9b_ddev); a first probe that wrote `behaviour` in the gate writer also failed test_s9b_project_files and test_s9c_owner_rules (section 6, Spelling). The worktree was removed before the checkout's project-wide runs.
- Format: none (no Python formatter, no Pint in this repo); PHPStan's `paths` cover `src` only.

## 9. Gate commits

One commit per file, subjects `test(gate): S12p <path>`: a4127b8 (tests/gate/test_pitfalls_method_injection_package_auth_racers_event_facts_and_traces.py), c7d1639 (tests/gate/test_gate_writer_dependency_reds_old_input_and_claim_reverts.py), 1cc64bb (tests/gate/test_builder_grep_f_and_setup_rerun_manifest.py), 4b243f6 (tests/Profile/RunnerAppKeyTest.php), then this contract.
