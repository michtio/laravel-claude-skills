<?php

declare(strict_types=1);

/**
 * The setup merges into a project's own files and never replaces them.
 *
 * Requirements R9 (amended 2026-12-01) and R86, AC189. Field finding: the setup replaced a project's own
 * secret-scanning rules, gate script, commit hook and test database pin. Given a project with its own
 * `.gitleaks.toml` (two extra rules), commit hook, `scripts.test` (five extra steps) and a PHPUnit file pinning
 * `app_test`, `claude-skills:setup --yes` loses no line in any of the four and adds only its missing test steps.
 * Contract: tests/S12r/CONTRACT.md, section 2.
 *
 * The fixtures are tests/Support/OwnProjectFiles.php. The clause "it reports any missing rule ids" has no test:
 * the setup's own `.gitleaks.toml` declares no rule of its own (it extends gitleaks' defaults and allowlists two
 * paths), so there is no setup rule id a project file could lack (contract, section 7).
 */

use Michtio\LaravelClaudeSkills\Tests\Support\OwnProjectFiles;

/**
 * The `app` fixture with the project's four own files written (its `scripts.test` lacks the secret scan step), ready for the setup.
 */
function keepsProject($test): string
{
    $dir = $test->project('app');
    OwnProjectFiles::install($dir, OwnProjectFiles::stepsMissingOne(), OwnProjectFiles::strictHook(), OwnProjectFiles::OWN_TEST_DATABASE);

    return $dir;
}

it('keeps a project\'s own .gitleaks.toml byte for byte', function () {
    $dir = keepsProject($this);
    $before = (string) file_get_contents($dir.'/.gitleaks.toml');

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    $after = (string) file_get_contents($dir.'/.gitleaks.toml');

    expect($after)->toBe($before)
        ->and($code)->toBe(0)
        ->and($output)->not->toContain('Updated .gitleaks.toml');

    foreach (OwnProjectFiles::EXTRA_RULE_IDS as $id) {
        expect($after)->toContain('id = "'.$id.'"');
    }
})->group('R9', 'R86', 'AC189');

it('keeps a project\'s own commit hook byte for byte and still executable', function () {
    $dir = keepsProject($this);
    $before = (string) file_get_contents($dir.'/.githooks/commit-msg');

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect(file_get_contents($dir.'/.githooks/commit-msg'))->toBe($before)
        ->and(fileperms($dir.'/.githooks/commit-msg') & 0111)->not->toBe(0)
        ->and($code)->toBe(0)
        ->and($output)->not->toContain('Updated .githooks/commit-msg')
        ->and(OwnProjectFiles::hookAccepts($dir, '.githooks/commit-msg', 'fixed stuff'))->toBeFalse()
        ->and(OwnProjectFiles::hookAccepts($dir, '.githooks/commit-msg', 'fix: handle an empty cart'))->toBeTrue();
})->group('R9', 'R86', 'AC189');

it('keeps every step of a project\'s own scripts.test in its order and adds only the missing gate step', function () {
    $dir = keepsProject($this);
    $before = (string) file_get_contents($dir.'/composer.json');
    $own = OwnProjectFiles::stepsMissingOne();

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    $after = (string) file_get_contents($dir.'/composer.json');
    $steps = json_decode($after, true)['scripts']['test'];

    // The five extra steps and the setup's own three present steps are the project's, in the project's order;
    // the one step the project lacks (the secret scan) is the only addition, and the setup's steps stay in their order.
    expect(array_values(array_intersect($steps, OwnProjectFiles::EXTRA_STEPS)))->toBe(OwnProjectFiles::EXTRA_STEPS)
        ->and(OwnProjectFiles::inOrder($own, $steps))->toBeTrue()
        ->and(array_values(array_diff($steps, $own)))->toBe(['bash .githooks/gitleaks-check'])
        ->and(count($steps))->toBe(count($own) + 1)
        ->and(OwnProjectFiles::inOrder(OwnProjectFiles::SETUP_STEPS, $steps))->toBeTrue()
        ->and($code)->toBe(0)
        ->and(array_diff(OwnProjectFiles::linesWithoutTrailingComma($before), OwnProjectFiles::linesWithoutTrailingComma($after)))->toBe([]);
})->group('R9', 'R86', 'AC189');

it('keeps the test database a project\'s own PHPUnit file pins, in its env and its server twin', function () {
    $dir = keepsProject($this);
    $before = (string) file_get_contents($dir.'/phpunit.xml');

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    $after = (string) file_get_contents($dir.'/phpunit.xml');

    expect(OwnProjectFiles::pinned($after, 'DB_DATABASE'))->toBe(['env:'.OwnProjectFiles::OWN_TEST_DATABASE, 'server:'.OwnProjectFiles::OWN_TEST_DATABASE])
        ->and(array_diff(OwnProjectFiles::linesWithoutTrailingComma($before), OwnProjectFiles::linesWithoutTrailingComma($after)))->toBe([])
        ->and($code)->toBe(0);
})->group('R9', 'R86', 'AC189');
