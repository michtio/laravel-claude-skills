<?php

declare(strict_types=1);

/**
 * `--check` passes a project whose own versions of the setup's files are at least as strict.
 *
 * Requirement R86, AC190. Given the project's stricter versions (a `.gitleaks.toml` with two extra rules, a commit
 * hook that rejects a message that is not a Conventional Commit, a `scripts.test` that holds the setup's steps in
 * order with extra steps between them, a test database other than the development one), `--check` exits 0; given a
 * hook that accepts `fixed stuff`, it fails naming the hook. The check runs after one `--yes` run, so every other
 * file the setup owns is in place and the only open question is the four project files.
 * Contract: tests/S12r/CONTRACT.md, section 3.
 */

use Michtio\LaravelClaudeSkills\Tests\Support\OwnProjectFiles;

/**
 * The `app` fixture with the project's own files (hook and scripts as given), the setup applied once with --yes.
 *
 * @param list<string> $steps
 */
function checkStricterProject($test, array $steps, string $hook): string
{
    $dir = $test->project('app');
    OwnProjectFiles::install($dir, $steps, $hook, OwnProjectFiles::OWN_TEST_DATABASE);
    [$code] = OwnProjectFiles::run($dir, ['--yes']);
    expect($code)->toBe(0);

    return $dir;
}

it('passes --check for stricter project versions of the four files', function () {
    $dir = checkStricterProject($this, OwnProjectFiles::stepsComplete(), OwnProjectFiles::strictHook());

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    // The files are the project's own, kept through the --yes run: a setup that replaced them would also pass.
    expect(file_get_contents($dir.'/.gitleaks.toml'))->toBe(OwnProjectFiles::gitleaksToml())
        ->and(file_get_contents($dir.'/.githooks/commit-msg'))->toBe(OwnProjectFiles::strictHook())
        ->and(json_decode((string) file_get_contents($dir.'/composer.json'), true)['scripts']['test'])->toBe(OwnProjectFiles::stepsComplete())
        ->and(OwnProjectFiles::pinned((string) file_get_contents($dir.'/phpunit.xml'), 'DB_DATABASE'))->toBe(['env:'.OwnProjectFiles::OWN_TEST_DATABASE, 'server:'.OwnProjectFiles::OWN_TEST_DATABASE])
        ->and($code)->toBe(0)
        ->and($output)->toContain('No changes');
})->group('R86', 'AC190');

it('passes --check after the setup has added the one gate step a project\'s scripts.test lacked', function () {
    $dir = checkStricterProject($this, OwnProjectFiles::stepsMissingOne(), OwnProjectFiles::strictHook());

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(file_get_contents($dir.'/.githooks/commit-msg'))->toBe(OwnProjectFiles::strictHook())
        ->and(array_values(array_intersect(json_decode((string) file_get_contents($dir.'/composer.json'), true)['scripts']['test'], OwnProjectFiles::EXTRA_STEPS)))->toBe(OwnProjectFiles::EXTRA_STEPS)
        ->and($code)->toBe(0)
        ->and($output)->toContain('No changes')
        ->and(OwnProjectFiles::inOrder(OwnProjectFiles::SETUP_STEPS, json_decode((string) file_get_contents($dir.'/composer.json'), true)['scripts']['test']))->toBeTrue();
})->group('R86', 'AC190');

it('fails --check naming the commit hook when the project\'s hook accepts a message that is not a Conventional Commit', function () {
    $dir = checkStricterProject($this, OwnProjectFiles::stepsComplete(), OwnProjectFiles::permissiveHook());
    $hook = (string) file_get_contents($dir.'/.githooks/commit-msg');

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    // The hook is the project's: the setup kept it through the --yes run and reports it; it never rewrote it.
    expect($hook)->toBe(OwnProjectFiles::permissiveHook())
        ->and(OwnProjectFiles::hookAccepts($dir, '.githooks/commit-msg', 'fixed stuff'))->toBeTrue()
        ->and($code)->toBe(1)
        ->and($output)->toContain('.githooks/commit-msg');
})->group('R86', 'AC190');

it('passes --check for the commit hook the setup wrote itself, although it accepts fixed stuff', function () {
    $dir = $this->project('app');
    [$code] = $this->setupRun($dir, ['--yes' => true]);

    [$checkCode, $output] = $this->setupRun($dir, ['--check' => true]);

    // Paired with the permissive project hook above: only a hook the project owns is judged on what it accepts.
    expect($code)->toBe(0)
        ->and(OwnProjectFiles::hookAccepts($dir, '.githooks/commit-msg', 'fixed stuff'))->toBeTrue()
        ->and($checkCode)->toBe(0)
        ->and($output)->toContain('No changes');
})->group('R86', 'AC190');
