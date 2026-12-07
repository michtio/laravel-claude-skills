<?php

declare(strict_types=1);

/**
 * The runner guideline says one suite run per test database at a time.
 *
 * Requirement R73 (AC147). Skills-gaps row 447: a background three-engine run and a foreground MySQL run in one
 * scratch worktree shared the test database, so each dropped the other's tables (85 and 96 spurious failures).
 * Contract: tests/S12o/CONTRACT.md, section 5.
 */

const RUNNER_ONE_RUN_GUIDELINE = '.ai/guidelines/claude-skills-runner.md';

/**
 * The guideline lines that match a pattern.
 *
 * @return list<string>
 */
function runnerOneRunLines(string $guideline, string $pattern): array
{
    return array_values(array_filter(
        preg_split('/\R/', $guideline) ?: [],
        static fn (string $line): bool => preg_match($pattern, $line) === 1,
    ));
}

it('tells the project to run one suite per test database at a time', function (string $fixture, bool $ddev) {
    $dir = $this->project($fixture, ddev: $ddev);

    $this->setupRun($dir, ['--yes' => true]);
    $lines = runnerOneRunLines((string) $this->read($dir, RUNNER_ONE_RUN_GUIDELINE), '/\bone suite run per test database\b/i');

    expect($lines)->toHaveCount(1)
        ->and(preg_match('/\bbackground\b/i', $lines[0]))->toBe(1)
        ->and(preg_match('/\bforeground\b/i', $lines[0]))->toBe(1)
        ->and(preg_match('/\btables\b/i', $lines[0]))->toBe(1)
        ->and(preg_match('/\bworktrees?\b/i', $lines[0]))->toBe(1)
        ->and(preg_match('/\b(finished|completed)\b/i', $lines[0]))->toBe(1);
})->with([
    'app on DDEV' => ['app', true],
    'package on DDEV' => ['package', true],
    'package on the host' => ['package', false],
])->group('R73', 'AC147');
