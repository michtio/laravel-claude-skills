# Gate contract: front-end gates in the agents

Slice S12s of the laravel-layer spec. R89 (AC194) and R90 (AC195), added 2026-12-01 from a field finding on a first Inertia and Vue build: the gate writer wrote Pest only, so a front-end slice had no locked gate, and nothing told the builder or the reviewers that a Vitest file is a gate file like a Pest one.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate file below or the test configuration; it may add its own tests, each failing first. A change to the gate file goes back to the gate writer.

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_vitest_gates_and_lock_checks.py'
python3 scripts/agent_budget.py
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run (`test_benchmark` compares the checkout before and after).

## 1. Tests, criteria and red reasons

All in `tests/gate/test_vitest_gates_and_lock_checks.py`. Each rule counts when ONE line carries it by its operative words (the builder's rules: a line of `agents/laravel-builder.md` or of `references/builder-procedures.md`, through the shared `builder_rules` helper).

| AC | Req | Test | Red reason on develop |
|---|---|---|---|
| AC194 | R89 | `test_a_front_end_slice_gets_vitest_tests_with_vue_test_utils_for_components` | `no single paragraph or bullet states: a slice whose layers include resources/js/** has its gate written as Vitest tests (with @vue/test-utils for Vue components)` |
| AC194 | R89 | `test_each_vitest_test_is_run_red_for_the_right_reason_through_the_runner` | `no single paragraph or bullet states: each Vitest test is run red for the right reason through the runner` |
| AC194 | R89 | `test_the_vitest_tests_are_committed_alone_as_the_gate_commit` | `no single paragraph or bullet states: the Vitest tests are committed alone as the gate commit` |
| AC194 | R89 | `test_a_slice_spanning_back_end_and_front_end_gets_pest_and_vitest_in_one_gate_commit` | `no single paragraph or bullet states: a slice spanning back end and front end gets Pest and Vitest tests in one gate commit` |
| AC195 | R90 | `test_the_builders_lock_check_covers_vitest_gate_files_the_same_as_pest_ones` | `no single paragraph or bullet states: the builder's lock check covers Vitest gate files the same as Pest ones` |
| AC195 | R90 | `test_the_builders_revert_to_prove_covers_vitest_gate_files_the_same_as_pest_ones` | `no single paragraph or bullet states: the builder's revert-to-prove covers Vitest gate files ...` |
| AC195 | R90 | `test_the_vitest_lock_rule_is_reachable_from_the_builders_agent_file` | `Regex didn't match: '\bVitest\b' not found in '- **On demand.** Before a lock-check loop ...'` (the pointer line names no Vitest trigger) |
| AC195 | R90 | `test_the_reviewer_lock_checks_vitest_gate_files_the_same_as_pest_ones` | `no single paragraph or bullet states: laravel-reviewer: the lock check covers Vitest gate files ...` |
| AC195 | R90 | `test_the_deep_reviewer_lock_checks_vitest_gate_files_the_same_as_pest_ones` | `no single paragraph or bullet states: laravel-reviewer-deep: the lock check covers Vitest gate files ...` |
| AC195 | R90 | `test_a_later_commit_that_edits_a_vitest_file_fails_the_lock_check_naming_that_file` | the same builder-rule line as the lock-check test above (precondition), then the behavior (below) |
| AC195 | R90 | `test_an_uncommitted_edit_to_a_vitest_file_fails_the_working_tree_form_naming_that_file` | same precondition |
| R89, R90 | | `test_the_builder_startup_stays_within_the_limit_the_earlier_budget_gate_pins` | green by design today (43002 of 43008) |
| R89, R90 | | `test_the_gate_writer_startup_keeps_a_kilobyte_free_under_the_budget` | green by design today (41154 of 48128) |

## 2. What each rule needs

1. **Gate writer (AC194).** One or two lines of `agents/laravel-gate-writer.md`:
   - a line with `resources/js` and `Vitest` that also names `@vue/test-utils` and `Vue`;
   - a line with `Vitest` and `red for the right reason` that also says `runner`;
   - a line with `Vitest`, `gate commit` and `alone`, with `committed ... alone` (or `alone ... gate commit`) within one clause;
   - a line with `Pest`, `Vitest`, `back end`, `front end` (`backend` and `frontend` count) and `one gate commit`.
   One bullet may carry all four. The gate writer has no reference to defer to: the text goes inline.
2. **Builder (AC195).**
   - A line with `Vitest`, `lock check` (or `lock-check`), `Pest` and one of `same`, `like`, `alike`, `as well as`, `too`, `equally`.
   - A line with `Vitest`, `revert`, `Pest` and the same sameness word. One line may carry both (for example "the lock check and the revert-to-prove cover Vitest gate files the same as Pest ones").
   - Reachability: the agent file itself has a line with `Vitest` and a lock check, or the line that names `builder-procedures.md` names `Vitest` as a trigger, so the builder reads the reference for a front-end slice.
3. **Reviewers (AC195).** In each of `agents/laravel-reviewer.md` and `agents/laravel-reviewer-deep.md`, a line with `Vitest`, `lock check` (or `lock-check`), `Pest` and a sameness word.
4. **Behavior (AC195).** In a temporary git repository (never the checkout): a gate commit holds `tests/Feature/GreetingTest.php`, `resources/js/components/Greeting.spec.ts` and `resources/js/lib/format.test.ts`. The procedure is the builder's: its two command forms, taken verbatim from its rules (`git diff --quiet <gate commit> HEAD -- <gate files>` and `git diff --quiet <gate commit> -- <gate files>`), with the gate files taken from `git show --name-status --no-renames --format= <gate commit>`, each written as a literal pathspec `:(literal)<path>`, one command per file, reported as ``Lock check: `<command>` -> <exit>``.
   - A later commit edits one Vitest file (once the `.spec.ts`, once the `.test.ts`): both forms exit 1 for that file and the report line names its path; the other two gate files exit 0 in both forms.
   - An uncommitted edit to the `.spec.ts`: the working-tree form exits 1 and names it; the committed form exits 0; the untouched Vitest file exits 0.

## 3. Where the text goes (startup budgets)

`scripts/agent_budget.py` counts the agent file plus its preloaded skills.

| Agent | Startup now | Limit | Free |
|---|---|---|---|
| `laravel-builder` | 43002 | 43008 (`test_builder_on_demand_procedures.py`, AC125); 45056 (AC68) | 6 bytes |
| `laravel-gate-writer` | 41154 | 48128 (48 KB less 1 KB, AC69) | 6974 bytes |
| `laravel-reviewer` | 33169 | 48128 | 14959 bytes |
| `laravel-reviewer-deep` | 33211 | 48128 | 14917 bytes |

- **Builder.** The rule's text goes into `resources/boost/skills/laravel-gated-build/references/builder-procedures.md` (a new section, or lines in the Lock-check and Revert-to-prove sections), which costs no startup. The agent file may gain only a Vitest trigger on its On demand line (the reachability test above); that costs bytes the builder must win back by shortening other agent text in the same change, or AC125 turns red. The other 6 bytes of room are not a budget for a new rule.
- **Gate writer.** Inline in the agent file; two to four lines, well under 6974 bytes.
- **Reviewers.** Inline in each agent file.

## 4. Constraints

- First-match pins: every `line_in` here takes the first line matching all its patterns, and the patterns all include `Vitest`, which no agent line carries today, so no earlier pin's first match moves. A new line must not make an earlier gate take it as its first match: earlier gates pin lines by patterns without `Vitest`, and the new lines carry no pair those gates lead with (`union` plus `loop` plus `summary line`, `bash 3.2`, `frozen`, `view:clear`).
- The lock-check command forms and the `--name-status --no-renames` listing stay as the builder's rules give them (the behavior cases read them from the text and fail if either form disappears).
- The existing gate commit rules (single-file gate commits, `test(gate): <slice id> <path>` subjects, the `:(literal)` pathspec) stay.
- Shipped text: US spelling, no em dashes, no private project or package name.
- A new reference section must not break `test_builder_on_demand_procedures.py` (its section headings and word-for-word moves stay).

## 5. Not testable as written, or tested more loosely than the text

1. AC194 and AC195 are agent text: key facts and operative words, never exact wording.
2. R89 "run each red for the right reason through the runner": the rule is read from the text (`red for the right reason`, `runner`); no Vitest run is made, and no runner command (`npm run test`, `npx vitest run`) is pinned. The setup wiring of `npm run test` is S12t.
3. R90 "the same as Pest ones": the revert-to-prove text is read for the sameness, and no Vitest red-line format is pinned (the Pest exit rules are not extended to Vitest here: a gap for the owner to rule on).
4. The behavior cases run the existing lock-check forms, which are generic over any path, so they are green by design once the builder's text covers Vitest; their precondition (the builder's lock-check line) is what is red today. Mutation that turns them red: narrow the builder's `<gate files>` listing to Pest paths in the text, or change a command form so it no longer exits 1 on an edit (for example `git diff --quiet <gate commit> HEAD --` without the pathspec).
5. The two startup tests are green by design today; they pin the limits of earlier gates (AC125, AC69) so a rule that overflows fails inside this gate.

## 6. Proofs

- Red on develop (86fb41c) with the gate file in place: 11 of 13 cases, each on its own assertion, never an import error (listed in section 1). The 2 startup cases are green by design.
- Passable, proven by a throwaway implementation in a scratch copy outside the checkout (a `git clone` of the checkout with the gate file copied in; the checkout stayed clean): two lines in the gate writer, a new section in `builder-procedures.md` plus a `Vitest` trigger on the On demand line (trimmed so the builder stays at or under 43008 bytes), one line in each reviewer. The 13 cases are 13 of 13 green there. A first probe made the pointer line the only Vitest line in the agent file and an untrimmed pointer overflowed the builder's 43008-byte limit: the startup case went red (43022), which is how the 6-byte headroom in section 3 was found.
- The whole `python3 -m unittest discover -s tests/gate` in the scratch copy: 1254 tests (1241 plus the 13 new), the same 10 failures as an unmodified clone of develop with no gate file (1241 tests). Those 10 are environment, not this slice: nine need DDEV, network or a tool (`actionlint`, `skills.sh`) that a clone at another path cannot reach (`project root is already set to ...`), and `test_pest_phpstan_filter_is_green` needs the vendor tree. The suite on the real committed tree is the builder's final run.
- `sh scripts/check.sh`: all gates passed with the gate file in place.
- Format: none (no Python formatter, no Pint in this repo for these files).

## 7. Gate commits

One commit per file, subjects `test(gate): S12s <path>`: `tests/gate/test_vitest_gates_and_lock_checks.py`, then this contract.
