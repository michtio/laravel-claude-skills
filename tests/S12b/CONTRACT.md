# Gate contract: install blocks that run as written, and the CI credential's precedence

Slice S12b of the laravel-layer spec, pack side: row 311 of the git-ignored `internal-docs/skills-gaps.md` (a package's S12 scaffold), the open question from S12a on `COMPOSER_AUTH` versus shivammathur/setup-php, and the two old open rows S11-1 and 180. No new requirement: the rows are field findings against R4 and R8 (the setup and its docs), R11 (the CI workflow) and R15 (agent rules). The rulings below are the orchestrator's, pending the owner.

The gate is written before the builder starts. The builder implements to this contract and never edits the gate files below or the test configuration; it may add its own tests, each failing first. A change to a gate file goes back to the gate writer. The builder closes each row in `skills-gaps.md` with the commit that fixed it, or with this contract's section for a row that needs no pack change.

Run, from the repo root:

```
python3 -m unittest discover -s tests/gate -p 'test_runnable_install_blocks.py'
ddev exec vendor/bin/pest tests/Profile/ComposerAuthPrecedenceTest.php
sh scripts/check.sh
env -u GIT_OPTIONAL_LOCKS python3 -m unittest discover -s tests/gate
ddev exec vendor/bin/pest
```

## 1. How content is read

The install blocks are the ones `tests/gate/test_first_install_docs.py` reads (tests/S12a/CONTRACT.md section 1): the fenced `sh` blocks of README.md's `### An app` and `### A Testbench package` sections that run `claude-skills:setup`, named "app on DDEV" (a line starts with `ddev `), "app on the host" and "package". The new gate imports that module's helpers, so both gates read the same blocks. Every S12a constraint stays: no block line may start with `#` (the section split of `test_s9b_docs.py` and `test_s9d1_docs.py`), and the first `claude-skills:setup` of a section must come before its first `boost:install`.

## 2. Row 311 (3): the VCS repository before the require (`VcsRepositoryBeforeTheRequire`)

Each of the three install blocks has a line adding the pack's VCS repository, before its `composer require --dev` line:

- in the two DDEV blocks, a line starting `ddev composer config repositories.<name> vcs https://github.com/michtio/laravel-claude-skills`;
- in the host block, the same without `ddev ` (it starts `composer config`).

Both argument forms Composer documents count: `repositories.<name> vcs <url>` and `repositories.<name> '{"type": "vcs", "url": "<url>"}'` (https://getcomposer.org/doc/03-cli.md#modifying-repositories). The row suggests `repositories.laravel-claude-skills`; the name is not pinned. Running it twice is harmless (`composer config` sets the same key). As in S12a section 2, when `git tag --list` lists a tag the check passes without the line: after the first release the README drops the repository block.

The `### Requiring the unreleased pack` section is not an install block and is not pinned; giving the same command there is the builder's choice.

## 3. Row 311 (1): `--yes` on every applying setup line (`SetupLinesCarryYes`)

The gate writer chose the first of the ruling's two options: the blocks carry `--yes`. A block meant to run unattended must not stop on a prompt, and a second agent-shell copy of each block would double the blocks every later gate reads.

1. In each install block, every line holding `claude-skills:setup` without `--check` holds `--yes` as a word, and there are at least two such lines (the two setup runs).
2. No line of README.md's `## Install` section (to the next level-2 heading) says ``add `--yes` ``: today's sentence in `### Boost without prompts` ("from an agent shell, which has no TTY, add `--yes` to both setup runs") contradicts blocks that already carry it. The builder rewords it, for example: the blocks pass `--yes`; drop it to review the plan and confirm at the prompt; without a TTY a run without it writes nothing and exits 2. The new wording is not pinned beyond this.

`--check` lines are not pinned either way.

## 4. Row 311 (2): the doubled workbench import fixed inside the package block (`WorkbenchImportLineInThePackageBlock`, `WorkbenchImportLineRuns`)

Text:

1. The package block has a line naming both `workbench/app/Models/User.php` and `workbench/database/seeders/DatabaseSeeder.php` and matching `Workbench\\+Workbench` (the doubled namespace, at any escape level).
2. It starts with `ddev exec `, like the rest of the block.
3. It sits after the `workbench:install` line and before the block's last `claude-skills:setup ... --check` line.

Run (the line itself is executed, against the two files as `workbench:install --basic --devtool` writes them, each with `use Workbench\Workbench\Database\Factories\UserFactory;`; the fixture mirrors `firstInstallWorkbench()` in tests/Profile/FirstInstallSetupTest.php):

4. As written, through DDEV (skipped without `ddev` on the PATH): the line with `--dir /var/www/html/<temp dir>` inserted after `ddev exec`, run by `sh -c` from the repo root, against a package root made under the repo (DDEV mounts the repo at /var/www/html). Exit 0; both files then equal the same files with `use Workbench\Database\Factories\UserFactory;`, every other byte unchanged; a second run exits 0 and changes nothing.
5. The host form (README's prose: "On the host, drop `ddev exec`"): the line with its leading `ddev exec ` removed, and a `--raw -- ` that follows it, run by this host's `sh -c` from the package root. The same three assertions.

Why both runs matter, from the probe (ddev v1.25.6, macOS host):

- `ddev exec` joins its arguments into one string and hands it to `bash -c` in the container, double-quoting only the arguments that hold a space, a tab, a newline, `"` or `#` (`quoteArgs`, https://github.com/ddev/ddev/blob/v1.25.6/cmd/ddev/cmd/exec.go#L110-L131). An argument without spaces is parsed by the shell a second time, so `'s/Workbench\\Workbench\\/Workbench\\/'` reaches sed as `s/Workbench\Workbench\/Workbench\/` and fails ("unterminated `s' command"). `ddev exec --raw -- ...` passes the arguments as they are (`opts.RawCmd = args`, same file, L78-L91).
- `sed -i 's/.../.../' files` is GNU syntax. macOS's BSD sed reads the expression as the backup suffix and fails ("sed: orkbench/app/Models/User.php: No such file or directory"), so the host form of a `sed -i` line breaks on a Mac. On a Linux host it passes, so this case is host-dependent by nature: it reports what a reader on that host would get.

Probe results with the mutation of section 8: `ddev exec sed -i '...' files` failed both runs; `ddev exec --raw -- sed -i '...' files` passed through DDEV and failed the host form on macOS; `ddev exec --raw -- perl -pi -e 's/Workbench\\Workbench\\/Workbench\\/' workbench/app/Models/User.php workbench/database/seeders/DatabaseSeeder.php` passed all six cases. The form is the builder's; that last line is one that passes.

The prose after the block (the sentence naming the doubled import and `--check`) may stay; S12a's `DoubledWorkbenchImport` still reads it. If the builder uses `--raw --`, the host sentence should say to drop `ddev exec --raw --` (not pinned; the host-form case already strips it).

## 5. `COMPOSER_AUTH` versus setup-php (`tests/Profile/ComposerAuthPrecedenceTest.php`)

Finding: the step-level `COMPOSER_AUTH: ${{ secrets.COMPOSER_AUTH }}` the S12a workflow puts on `composer install` wins over the token setup-php writes. The workflow needs no change; the gate pins the shape that keeps the secret winning.

What setup-php does (2.40.0, the latest release and the workflow's `@v2` on 2026-11-29; https://github.com/shivammathur/setup-php/tree/2.40.0):

- The `github-token` input defaults to `${{ github.token }}` (`action.yml:30-32`). `setEnv()` copies it into `GITHUB_TOKEN` unless that env is already set (`src/install.ts:58`: `process.env['GITHUB_TOKEN'] ??= await utils.getInput('github-token', false)`).
- `set_composer_auth_helper()` (`src/scripts/tools/add_tools.sh:91-122`) takes `token="${COMPOSER_TOKEN:-$GITHUB_TOKEN}"`, writes `COMPOSER_AUTH_JSON` whole into `$composer_home/auth.json` when set (`:93-99`), adds `http-basic` for `repo.packagist.com` from `PACKAGIST_TOKEN`, and adds `"github-oauth": {"github.com": "<token>"}` (`:116`), merged into the same file by `update_auth_json()` (`:52-68`). `$composer_home` is `$HOME/.composer` (`:2`).
- README, "GitHub Composer Authentication" and "Manual Composer Authentication": by default it uses the workflow's `GITHUB_TOKEN`; `github-token` takes a PAT instead; `COMPOSER_TOKEN` and `GITHUB_TOKEN` env are deprecated for that input; `COMPOSER_AUTH_JSON` is for other hosts (https://github.com/shivammathur/setup-php/blob/2.40.0/README.md#github-composer-authentication).

So every run of the generated workflow has a global auth.json holding `github-oauth.github.com` = the job's own repository-scoped token, which cannot read another private repository.

What Composer does (2.11.3, the latest release on 2026-11-29; https://github.com/composer/composer/tree/2.11.3):

- `Factory::createConfig()` merges the global `auth.json` (`src/Composer/Factory.php:210-218`), then `loadComposerAuthEnv()` (`:221`). `createComposer()` merges the project's `auth.json` (`:341-347`), then loads `COMPOSER_AUTH` again, "over the local auth.json + composer.json config" (`:350-351`). `loadComposerAuthEnv()` returns early on an unset or empty variable (`:690-695`), so an empty secret (a fork's pull request) is no error.
- `Config::merge()` merges `github-oauth`, `http-basic`, `bearer` and the other auth keys per host with `array_merge`, the later source on top (`src/Composer/Config.php:205-207`).
- So a secret of the documented shape `{"github-oauth": {"github.com": "<token>"}}` replaces setup-php's `github.com` token at config level, with no warning.
- The one way a credential could still beat it: another method for the same host. `BaseIO::loadConfiguration()` applies `github-oauth` first, then `http-basic`, then `bearer`, each through `checkAndSetAuthentication()`, which overwrites with a warning (`src/Composer/IO/BaseIO.php:95-111`, `:116-180`). setup-php itself writes `github-oauth` only for github.com; an `http-basic` or `bearer` entry for github.com could only come from `COMPOSER_AUTH_JSON` or from a step that writes Composer credentials. (The reverse holds too: a secret written as `http-basic` for github.com beats setup-php's `github-oauth`, with a warning.)
- The docs give the variable and the four stores but state no precedence (https://getcomposer.org/doc/03-cli.md#composer-auth, https://getcomposer.org/doc/articles/authentication-for-private-packages.md); the order above is from the source.

Not chosen: passing the secret to setup-php's `github-token`. The secret is a JSON object (S12a section 6), not a token, and `github-token` only feeds `github-oauth.github.com`, so it would cover fewer cases than `COMPOSER_AUTH` and still lose to nothing.

Pinned (an app and a package, `ci` and `ci_composer_auth` true, after a `--yes` run):

1. No job `env` and no step `env` holds `COMPOSER_AUTH_JSON`.
2. No step's `run` matches `auth\.json|github-oauth|http-basic|bearer` or `composer config ... --global` / `-g` (a step writing Composer credentials).
3. Exactly one step's `run` starts with `composer install`, and its `env` is exactly `{COMPOSER_AUTH: ${{ secrets.COMPOSER_AUTH }}}`.

Green by design on develop (the workflow already has this shape). Proven able to fail: with `COMPOSER_AUTH_JSON: ${{ secrets.OTHER_AUTH }}` added to the setup-php step, both cases fail on `step 1 env COMPOSER_AUTH_JSON`; with a final step `composer config --global http-basic.github.com x y`, both fail on `step 8 run writes a Composer credential`.

Builder: no workflow change. Optionally one sentence in `WorkflowPlanner`'s docblock or docs/profile.md that the step secret wins over setup-php's token (not pinned).

## 6. Row S11-1: no pack change (already fixed)

The row: fixture `.claude/skills` links are relative, so a runner that copies a fixture to a temp folder breaks them, and `deep-static-evidence` cannot see the register. The fix it asks for is in the runner since S11:

- `scripts/release_evals.py` `copy_keeping_links()` (from 369c114, hardened in 78bf69d, S11 review round 1) replaces every link that leaves the fixture with a copy of its target and keeps inner links; `prepare_cwd()` uses it for every case with `setup`, and the other `copy_cwd` cases use `shutil.copytree` with links followed. `deep-static-evidence` (`evals/behavior-sets/review-debug.json:76-84`) has `copy_cwd` and `setup`, so it takes the first path.
- Row 269 records the same defect from the S11 build and is closed "fixed 5f91186" (the CONTRACT-S9 wording). Its gate, `tests/gate/test_s11_eval_tools.py` `SetupCopyKeepsWorkingLinks`, passes on develop 342c1b2 (run for this contract).

The row's proposed fix differs (an absolute link to the pack's skills); review round 1 rejected that because a run could write through it into the live checkout (row 269). Builder: close S11-1 as fixed by 369c114 and 78bf69d, duplicate of row 269.

## 7. Row 180: no pack change, by the approved spec and the challenge's purpose

The row asks step 7 of `agents/laravel-reviewer-deep.md` to allow `Challenge: none (confirmed independently)` when the orchestrator and a checker reached the same finding by separate traces. Not a pack change:

1. R15 (prd.md, approved 2026-11-27) requires "a challenge as a fresh agent call, refuted only with a citation", and research.md:108 records the fresh challenger "who must cite to refute" as a validated decision. The existing exceptions (`agents/laravel-reviewer-deep.md:92`, `:96`) cover findings that cannot be refuted (none, or deterministic: a lock check exit, an avoid verdict, a static check line). Two agreeing traces are not that kind of evidence: they are confirmations, and the challenger's job is an attempt to refute. Adding the exception is a scope change, which goes to the PRD first and only the owner rules on it.
2. The deep reviewer cannot check the condition. It is a subagent; the orchestrator's trace happens outside it and reaches it only as a claim in the brief, so the exception would let a brief switch off the challenge.
3. The cost in the field came from the stand-in, not from step 7: `laravel-review-checker` was not in the agent list (row 118 (a), the same review shape), so the security lens ran as `general-purpose`. That is an install matter (the plugin; README `### After the install`), not a challenge rule.

Builder: close row 180 as "no pack change: S12b contract section 7", unless the owner rules otherwise.

## 8. Proofs

- Red on develop (342c1b2): the six Python cases fail on their missing line (10 failures with sub-tests): no VCS line in each of the three blocks; setup lines without `--yes` in each block; the `add --yes` sentence in `### Boost without prompts`; no workbench line (text case, and both run cases on their first assertion). `ComposerAuthPrecedenceTest` passes by design (section 5) and fails under the two planner mutations named there.
- Passable: with backed-up copies of `README.md` and `src/Setup/Planners/WorkflowPlanner.php`, a README mutation (the `ddev composer config repositories.laravel-claude-skills vcs https://github.com/michtio/laravel-claude-skills` line before each DDEV require and the plain one before the host require, `--yes` on the six applying setup lines, the `--raw -- perl -pi -e` line of section 4 after `pint workbench`, and the `### Boost without prompts` sentence reworded) turned every new case green. Under it `scripts/check.sh` passed; the whole Pest suite passed (791 tests); the whole unittest suite (1010 tests, 3 skipped) failed only `test_benchmark` `test_the_runs_leave_the_package_checkout_unchanged`, because this contract was written into the checkout while that run compared `git status` before and after; rerun alone it passed (24 tests). On the gate branch without the mutation: check.sh passes, Pest passes (791 tests), and the unittest suite fails exactly the 10 cases of the red set above. Files restored, each `cmp` clean, `git status` showing only the gate files.
