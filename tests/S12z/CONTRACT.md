# Gate contract: field learnings (sibling repositories in CI, suite budget, foreground runs, review-fix test placement, setup cost, small agent rules)

Slice S12z of the laravel-layer spec. R126 to R132 (AC231 to AC243), from gaps rows 588 to 591 and the small rows of R132.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer.

Run, from the repo root:

```
ddev exec vendor/bin/pest --group=AC232 --group=AC233 --group=AC234 --group=AC235 --group=AC239
python3 -m unittest discover -s tests/gate -p 'test_builder_procedure_citations_and_stale_skills_copy.py'
python3 -m unittest discover -s tests/gate -p 'test_subagents_and_test_runs_run_in_the_foreground.py'
python3 -m unittest discover -s tests/gate -p 'test_review_fix_tests_belong_in_feature_files.py'
python3 -m unittest discover -s tests/gate -p 'test_consolidation_and_speed_slice_and_per_test_setup_cost.py'
python3 -m unittest discover -s tests/gate -p 'test_gate_writer_ddev_syntax_format_line_and_artifacts.py'
python3 -m unittest discover -s tests/gate -p 'test_builder_fix_round_tests_key_fixtures_pushes_and_artifacts.py'
python3 -m unittest discover -s tests/gate -p 'test_reviewers_path_lists_in_variables_and_failing_checks_on_the_base.py'
ddev exec vendor/bin/pest
sh scripts/check.sh
python3 scripts/agent_budget.py
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run. Each text rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words; the wording around them is the builder's. All matching is case-insensitive.

## API sketch (the names this gate locks)

- Profile key `laravel.ci_siblings`: a list of objects with `repository` (`<owner>/<name>`), `path` (`../<dir>`), optional `ref` and optional `token_secret`. With `ci` true the setup-owned workflow gets, between the checkout step and the `composer install` step, one clone step per sibling (or one for all): its `run` script holds `https://github.com/<repository>` and the path, tests that the path exists before cloning (`[ -d <path> ] ||`, `if [ ! -e <path> ]` or `test -d <path>`), and names the ref when there is one. The token (`token_secret`) reaches the step as `${{ secrets.<name> }}` in that step's `env`, and nowhere else (no other step, not the job `env`, not the clone url, not the `run` script). No key: no clone step.
- Profile key `laravel.suite_budget`: an object of positive integers `tests` and `seconds`, a known key, printed among the options (one output line holds `suite_budget`, the tests and the seconds).
- Field paths of a refusal (the house form of `laravel.ci_services.1`): a value that is not a list: `laravel.ci_siblings`; an entry that is not an object, lacks `repository` or `path`, or has an unknown field: `laravel.ci_siblings.<index>` and the field's name in the output; a bad value: `laravel.ci_siblings.<index>.<field>`; a duplicate path: `laravel.ci_siblings.1` (the second entry). For `suite_budget`: `laravel.suite_budget` (not an object; with an unknown field, plus that field's name) and `laravel.suite_budget.tests` or `.seconds` (not a positive integer).
- Gate support file: `tests/Support/CiSiblingsWorkflow.php` (class `Michtio\LaravelClaudeSkills\Tests\Support\CiSiblingsWorkflow`, a final reader of the written workflow), locked with the gate.
- No new class, command or option in `src/`. Where the text lands:
  - R126: the builder's citations and the stale-copy line in `agents/laravel-builder.md`; the wrap-up lines in `builder-procedures.md` (`## Wrap-up...`).
  - R128: `agents/laravel-builder.md`, `agents/laravel-reviewer-deep.md`, the gated-build docs (every Markdown file of `resources/boost/skills/laravel-gated-build/` plus `docs/outside-builders.md`), one line each.
  - R129: the builder's rules (`agents/laravel-builder.md` or `builder-procedures.md`), `agents/laravel-reviewer.md`, `agents/laravel-reviewer-deep.md`.
  - R130: the gated-build docs (call for the slice, scope, assertion count, gate amendment), the builder's rules (the Open report), `docs/profile.md` (options table row for `suite_budget`).
  - R131: `agents/laravel-review-checker.md` (its `## Lenses` section), `agents/laravel-reviewer.md`, `agents/laravel-reviewer-deep.md`.
  - R132: `agents/laravel-gate-writer.md` (AC241), the builder's rules (AC242), both reviewers (AC243).

## 1. Tests, criteria and red reasons

Counts: 4 Pest files (92 cases), 7 Python files (36 tests).

### `tests/Profile/CiSiblingsWorkflowTest.php` (R127, AC232 and AC233), 9 cases

All red today for one reason: the workflow has no clone step (`no step of the workflow runs a script that holds https://github.com/example/sibling-package`, or the same as `toBeTrue` message).

| Test | Group |
|---|---|
| clones the sibling into its path before composer install and skips the clone when the path exists (dataset: app, package) | AC232 |
| writes a clone step only when the profile lists a sibling | AC232 |
| clones every listed sibling into its own path before composer install | AC232 |
| plans no change on a rerun and no hand edit when the profile adds the sibling | AC232 |
| checks out the ref and reads the token from the named secret in the clone step only | AC233 |
| puts no token in the clone url | AC233 |
| reads no secret and names no ref when the sibling has neither a token_secret nor a ref | AC233 |
| keeps COMPOSER_AUTH in the install step and the sibling token in the clone step | AC233 |

### `tests/Profile/CiSiblingsValidationTest.php` (R127, AC234), 59 cases

| Test | Red reason today |
|---|---|
| refuses an invalid ci_siblings with its field path and writes nothing (50 rows) | `To contain: Invalid profile .ai/skills-profile.json`: the key is ignored |
| accepts a valid ci_siblings and never names it as an unknown profile key (8 rows) | `Expecting ... not to contain 'Ignoring unknown profile key: laravel.ci_siblings'` |
| accepts two siblings with different paths | same |

Every anchored value has a trailing-newline row. Not pinned: a path with a shell metacharacter other than space and quote, a lowercase `github_` prefix, an empty list.

### `tests/Profile/CiSiblingsAdvisoryAndDocsTest.php` (R127, AC235), 5 cases

| Test | Red reason today |
|---|---|
| stops naming a listed sibling in the path repository advisory and still names an unlisted one (app, package) | `Failed asserting that two arrays are identical`: the advisory line for `../sibling-package` is still printed |
| names a path repository that no ci_siblings entry lists, one entry per path | same |
| documents ci_siblings in the options table of docs/profile.md | `the options table has no row for ci_siblings` |
| documents ci_siblings in the CI workflow section of docs/profile.md | `the CI workflow section has no line that names ci_siblings and the clone` |

### `tests/Profile/SuiteBudgetTest.php` (R130, AC239), 19 cases

| Test | Red reason today |
|---|---|
| takes suite_budget as a known key and prints it among the options (--yes, --check) | `no output line holds suite_budget, 1500 and 600` |
| refuses an invalid suite_budget with its field path and writes nothing (16 rows) | `To contain: Invalid profile .ai/skills-profile.json` |
| documents suite_budget and its default in the options table of docs/profile.md | `the options table has no row for suite_budget` |

Not pinned: a `suite_budget` with only `tests` or only `seconds`, and a float such as 1500.0 (the validator's integer dialect counts a whole number).

### Python files (R126, R128 to R132), one command per file

| File | Tests | AC | Red today |
|---|---|---|---|
| `test_builder_procedure_citations_and_stale_skills_copy.py` | 4 | AC231 | 3 red (wrap-up line, wrap-up names a second hand-back line, stale-copy line); the citation test is green by design |
| `test_subagents_and_test_runs_run_in_the_foreground.py` | 3 | AC236 | all red: no line has `foreground`, a wait word, never end the turn or hand back, `still running` and `claude -p` |
| `test_review_fix_tests_belong_in_feature_files.py` | 3 | AC237 | all red: no line names `HardeningTest` and `ReviewFixesTest` |
| `test_consolidation_and_speed_slice_and_per_test_setup_cost.py` | 12 | AC238, AC240 | all red |
| `test_gate_writer_ddev_syntax_format_line_and_artifacts.py` | 4 | AC241 | all red |
| `test_builder_fix_round_tests_key_fixtures_pushes_and_artifacts.py` | 6 | AC242 | 4 red; the startup room and the budget check are green by design |
| `test_reviewers_path_lists_in_variables_and_failing_checks_on_the_base.py` | 4 | AC243 | all red |

Reading notes:
- AC231: a citation is `the reference's <name> section` in `agents/laravel-builder.md`; `<name>` must open a `## ` heading of `builder-procedures.md` (at least 5 citations are found today). The wrap-up section is the page's `## Wrap-up...` section: one line holds `hand-back`, `Checker:`, a lens word and `size` or `diff`, and the section names at least one more label of the builder's own `## Hand-back` block (for example `Manual checks:`). The stale-copy line is in `agents/laravel-builder.md` (the agent file only) and holds `stale`, `skills`, `missing`, `section`, `Composer`, `boost:install`, `stop` and `report`.
- AC236: one line holds `foreground`, a wait word, `subagent` or `test run`, `never`, `end the turn` (or its/your), `hand back`, `still running` and `claude -p`; once in the builder file, once in the deep reviewer file, once in the gated-build docs.
- AC237: the builder's rules (agent file plus `builder-procedures.md`) hold a line with `fix`, `review`, `round`, `feature (test) file`, `belongs`, `never`, `HardeningTest` and `ReviewFixesTest`; each reviewer file a line with `flag`, `new`, `test file`, `review`, `round` and both names.
- AC238: in the docs, one line holds `consolidation-and-speed` with `release branch` and `each`/`every`/`at the`; one `consolidation-and-speed` with `suite_budget`, `1000` and `300`; one `review-round`, `per-test setup`, `fixed sleeps`; one `assertion count` with `never` and a lowering word; one `locked gate file`, `gate amendment` and `only`. The builder's rules hold a line with `suite_budget` (or `budget`), `full suite`, `Open` and `report`.
- AC240: one line per rule in the review checker's `## Lenses` section and in each reviewer file: `per-test setup` (or `setup cost`), `wipe`, `RefreshDatabase` or `dropAllTables`, `per test`, and a "never touch the database" phrase; and `fixed sleeps`, `start delays`, `racer` or `concurrency`.
- AC241: gate writer lines: `php -l`, `syntax`, `DDEV`, `only` or `never`; `Format:`, `type check`, `linter`, `non-PHP`; `Open`, `earlier`, `locked test`, `pins`, `old text`, `move` or `rewrite`; `failure artifacts`, `screenshots`, `commit`, `never` or `no`.
- AC242: builder rules lines: `fix round`, `own tests`, `fail first`; `key-shaped`, `fixtures`, `pieces`, `run time`; `git status -sb`, `push`, `ahead`; `failure artifacts`, `screenshots`, `commit`, `never` or `no`. The startup stays at most 40960 bytes (2 KB under the 43008 byte cap), as the earlier room gate reads it; the budget check passes.
- AC243: each reviewer: `path list`, `variable`, `never`, `test runner`, `command`; and `base commit`, `failing check`, `blame`, `before`.

## 2. Constraints from locked tests

1. **Builder startup.** The builder stands at 40451 bytes of startup today (agent file plus the preloaded pitfalls SKILL.md), 509 bytes under the 40960 line that `tests/gate/test_builder_room_and_moved_procedures.py` and this gate hold, and `tests/gate/test_builder_on_demand_procedures.py` caps it at 43008. Only two rules of this slice must be in the agent file itself (the AC236 foreground line and the AC231 stale-copy line, about 450 bytes in a probe); the others (AC237, AC238's Open report, AC242) are read through the builder's rules, so they may live in `builder-procedures.md`. A section that moves to the page needs its pointer words kept (`test_builder_on_demand_procedures.py`, `test_builder_procedure_pointers.py`, `test_builder_room_and_moved_procedures.py`'s no-rule-dropped check).
2. **Gate writer room.** `tests/gate/test_builder_startup_headroom.py` keeps the gate writer 1 KB under 48 KB; it stands at 45945 bytes, so the four AC241 lines fit in about 2 KB.
3. **No bash 3.2 spelling in the builder file.** `tests/gate/test_builder_on_demand_procedures.py` fails on a line of `agents/laravel-builder.md` that matches `bash 3.2`.
4. **Neutral names.** The new lines name no field-test project or consumer (`tests/gate/test_skill_content_hygiene.py`), and no em dash anywhere.
5. **Profile::effective() is pinned.** `tests/Profile/S9bRound3Test.php` and `tests/Profile/CiComposerAuthTest.php` pin the key list of `Profile::effective()` and `ProfileValidator::OPTIONAL_DEFAULTS`. Read `ci_siblings` and `suite_budget` beside `effective()` (as `ci_extensions` is, `ProfileValidator::SEPARATE_OPTIONS`), or ask for an amendment ruling first; this gate does not authorize one.
6. **Gap and source lines.** The slice adds no pitfall reference line; the existing `Gap:` lines stay.
7. **CHANGELOG.** `tests/gate/test_s9b_project_files.py` pins the pack's own `## [Unreleased]` heading in `CHANGELOG.md`; each change gets its entry there in the pack's register (`skillpack-changelog`).
8. **Earlier path-repository tests.** `tests/Profile/PathRepositoryAdvisoryTest.php` and its siblings keep the advisory for every path repository `ci_siblings` does not list; only a listed path stops being named.

## 3. Open

- Contract path: the plan names `tests/S12z/CONTRACT.md`, so the contract sits there as in earlier rounds; the test files carry feature names and no slice id.
- "The gated-build docs" read as every Markdown file of `resources/boost/skills/laravel-gated-build/` (SKILL.md and its references, `builder-procedures.md` included) plus `docs/outside-builders.md`.
- AC231's first clause is green by design (every citation opens a heading today); it guards the citations against future drift. Mutation: rename a `## ` heading of `builder-procedures.md` that the builder cites.
- AC242's startup and budget tests repeat what the earlier room gate pins; they are green by design (mutation: add enough builder text to pass 40960 bytes).
- Field paths: the house form is read as `laravel.ci_siblings.<index>.<field>` for a bad value (`repository`, `path`, `token_secret`, `ref`); the criteria say only "the field path under `laravel.ci_siblings`".
- Spec gaps, not tested: a `path` with a shell metacharacter other than a space or a quote (`$`, a backtick, `;`) is neither required to be refused nor accepted by the criteria, so the step must quote the path in any case; a `suite_budget` with only one of `tests` and `seconds`; a lowercase `github_` secret name.
- The CHANGELOG entry and docs wording beyond the pinned rows have no test; they are for the reviewer.
- Text gates of this kind can only check that a line carries the operative words; whether the words say the right thing is for the reviewer.
