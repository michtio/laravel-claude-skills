# Gate contract: building from a static HTML reference, and its marker helper

Slice S13 of the laravel-layer spec. R124 and R125 (AC229 and AC230).

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer.

Run, from the repo root:

```
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate -p 'test_building_from_a_static_reference.py'
ddev exec vendor/bin/pest tests/Context/StaticReferenceMarkerHelperTest.php
ddev exec vendor/bin/pest --group=AC230
sh scripts/check.sh
python3 scripts/agent_budget.py
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
```

Run the last command last, on a committed tree with no edit during the run. Each text rule counts when ONE line (a paragraph, a bullet or a table row) of the reference carries it by its operative words; the wording around them is the builder's. All matching is case-insensitive.

## API sketch (the names this gate locks)

- Reference: `resources/boost/skills/laravel-gated-build/references/building-from-a-static-reference.md`, linked from `resources/boost/skills/laravel-gated-build/SKILL.md` by a line that holds `references/building-from-a-static-reference.md`.
- Helper, the one fenced PHP block of the reference (a fence opened with ```` ```php ````; no other `php` fence in the file), copied by the Pest test verbatim into a temp file and loaded with `require`:
  - The block is a complete PHP file: it starts with `<?php`, declares `namespace App\Providers;` and defines the class `App\Providers\PrototypeMarkerServiceProvider`, a Laravel service provider (`Illuminate\Support\ServiceProvider`) the app owns. It uses nothing from this package.
  - The test registers it with `app()->register(\App\Providers\PrototypeMarkerServiceProvider::class)` on a Testbench app, with no other set-up.
  - It registers the Blade directive `@marker(<component>, <variant>)`. Both arguments are PHP expressions (literals or variables). `<variant>` is optional.
  - Outside production, the directive prints an attribute string to put inside an opening tag: `data-component="<component>"` and, when a variant is given, `data-variant="<variant>"`, separated by a space. Whitespace around the attributes is the builder's. With no variant, `data-variant` is not printed at all.
  - Values are escaped as `e()` escapes them (`a"b<c>` becomes `a&quot;b&lt;c&gt;`), so a value never breaks out of the attribute.
  - In production the directive prints nothing: neither `data-component` nor `data-variant` is in the rendered output. Production is `app()->environment('production')` and nothing else; every other environment (`local`, `testing`, `staging`) prints the markers.
  - The environment is read when the view renders, not when it compiles: the same template string rendered once outside production and once in production, in one app, gives markers and then none.

## 1. Tests, criteria and red reasons

### `tests/gate/test_building_from_a_static_reference.py` (R124, AC229), 14 tests

| Test | A line of the reference holds | Red reason today |
|---|---|---|
| the reference file exists | (file) | `building-from-a-static-reference.md` is missing |
| the skill routes to it | `references/building-from-a-static-reference.md` (in `SKILL.md`) | no line of SKILL.md names it |
| screens and states | `screen`, `state`, `route` | no line states it |
| components and variants | `component`, `variant`, `Blade`, `Livewire`, `Inertia`, `Vue` | same |
| the project's own stack | `as the project uses` (or `the project's`), `Blade`, `Livewire`, `Inertia`, `Vue` | same |
| data shapes | `data-record`, `data-field`, `migration`, `model`, `factor*` | same |
| synthetic seed data from samples | `synthetic`, `seed`, `sample` | same |
| texts | `text`, `translation file`, `language` | same |
| tokens | `token`, `Tailwind`, `theme`, `per theme` | same |
| prototype-only notes | `prototype-only`, `note`, `never built` (or `not built`) | same |
| the helper | `data-component`, `data-variant`, `copy`, `dev dependenc*`, `production` | same |
| exactly one PHP block | (file) | zero `php` fences |
| no dash, neutral wording | (file) | the reference is missing; then red on an em dash or a vendor or extraction-tool term from a short fixed list in the test (a browser driver, the extraction script and its parity check, its design file) |
| the deny-list check passes | `scripts/check_deny_list.py` exits 0, asked once the reference exists | the reference is missing; then red when it names a deny-listed term (the check skips without `internal-docs/deny-list.txt`) |

### `tests/Context/StaticReferenceMarkerHelperTest.php` (R125, AC230), Pest, group `R125`, `AC230`

Plain Testbench (`Orchestra\Testbench\TestCase`), no database.

| Test | Asserts | Red reason today |
|---|---|---|
| the reference holds exactly one PHP block | one `php` fence | the reference is missing |
| markers outside production, one dataset row per environment `local`, `testing`, `staging` | `data-component="order-card"` and `data-variant="compact"` in the render of `<div @marker($component, $variant)>x</div>` | the reference is missing |
| nothing in production | neither `data-component` nor `data-variant` in the same render with `production` | same |
| literal arguments | `@marker('order-card', 'compact')` prints both | same |
| no variant | `@marker('order-card')` prints `data-component="order-card"` and no `data-variant` | same |
| escapes values | `a"b<c>` prints as `a&quot;b&lt;c&gt;` | same |
| read at render | same template string, local then production, in one app | same |

## 2. Constraints from locked tests

1. Neutral names: `tests/gate/test_skill_content_hygiene.py` bars field-test project names from the published tree; `scripts/check_deny_list.py` applies the deny list where it exists.
2. `tests/gate/test_s9b_project_files.py` pins the pack's `## [Unreleased]` heading in `CHANGELOG.md`; the slice's entry goes there.
3. The gated-build docs are read by earlier gates as every Markdown file of the skill (`tests/gate/gated_build_docs.py`): a new reference is read too, so it must not contradict their pins.

## 3. Open

- The helper's API is a Blade directive in a provider class (names above), chosen by the gate writer because the criteria give none; the builder writes the reference to match.
- Where the Pest test lives: `tests/Context/` is an existing suite of `phpunit.xml.dist`; a new directory would need a suite entry, and the gate may not edit `phpunit.xml.dist`.
- The neutral-wording list is a short fixed set of generic terms (browser driver, extraction script, parity check, design file); the tool's own name and the team name are not written in the pack's tests, so the git-ignored deny list (`scripts/check_deny_list.py`) is what catches them, where it exists.
- The CHANGELOG entry has no acceptance criterion and no test; it is for the reviewer.
