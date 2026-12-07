<?php

declare(strict_types=1);

/**
 * The runner guideline of a package says how a local full run gets an app key.
 *
 * Requirement R78 (AC159). Skills-gaps row 459: a package's full suite needs `APP_KEY` in the environment (CI writes
 * one per job), but a package has no `.env` and neither the PHPUnit file nor the DDEV web environment sets one, so a
 * plain local run failed dozens of unrelated tests with MissingAppKeyException.
 * Contract: tests/S12p/CONTRACT.md, section 5.
 */

const RUNNER_APP_KEY_GUIDELINE = '.ai/guidelines/claude-skills-runner.md';

/**
 * The guideline lines that match a pattern.
 *
 * @return list<string>
 */
function runnerAppKeyLines(string $guideline, string $pattern): array
{
    return array_values(array_filter(
        preg_split('/\R/', $guideline) ?: [],
        static fn (string $line): bool => preg_match($pattern, $line) === 1,
    ));
}

it('tells a package how a local full run gets a throwaway app key', function (bool $ddev) {
    $dir = $this->project('package', ddev: $ddev);

    $this->setupRun($dir, ['--yes' => true]);
    $lines = runnerAppKeyLines((string) $this->read($dir, RUNNER_APP_KEY_GUIDELINE), '/MissingAppKeyException/');

    expect($lines)->toHaveCount(1)
        ->and(str_contains($lines[0], 'APP_KEY=base64:'))->toBeTrue()
        ->and(str_contains($lines[0], 'openssl rand -base64 32'))->toBeTrue()
        ->and(preg_match('/\bthrowaway\b/i', $lines[0]))->toBe(1)
        ->and(preg_match('/\bnever\b[^.;]{0,40}\bcommit/i', $lines[0]))->toBe(1);
})->with([
    'package on DDEV' => [true],
    'package on the host' => [false],
])->group('R78', 'AC159');
