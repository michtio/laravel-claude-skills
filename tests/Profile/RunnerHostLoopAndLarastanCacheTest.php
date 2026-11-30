<?php

declare(strict_types=1);

/**
 * The runner guideline says how a zsh host loop splits a variable, and what to do on a stale Larastan result cache.
 *
 * Requirement R63 (AC119, AC120). Skills-gaps row 427: a host loop
 * `for e in "mariadb host 3306" ...; do set -- $e` does not word-split in zsh, so a script got
 * one argument; call the script once per value with literal arguments, or split explicitly
 * with `${=e}`. Row 428: `phpstan analyse` stopped with `Undefined constant
 * "Larastan\Larastan\LARAVEL_VERSION"` because the result cache was stale after a Larastan
 * update; `vendor/bin/phpstan clear-result-cache`, once, through the runner, fixed it.
 * Contract: tests/S12m/CONTRACT.md, section 5.
 */

const RUNNER_HOST_LOOP_GUIDELINE = '.ai/guidelines/claude-skills-runner.md';

/**
 * The guideline lines that match a pattern.
 *
 * @return list<string>
 */
function runnerHostLoopLines(string $guideline, string $pattern): array
{
    return array_values(array_filter(
        preg_split('/\R/', $guideline) ?: [],
        static fn (string $line): bool => preg_match($pattern, $line) === 1,
    ));
}

it('tells a DDEV project that a zsh host loop splits a variable only with ${=var} or literal arguments', function (string $fixture) {
    $dir = $this->project($fixture, ddev: true);

    $this->setupRun($dir, ['--yes' => true]);
    $lines = runnerHostLoopLines((string) $this->read($dir, RUNNER_HOST_LOOP_GUIDELINE), '/\$\{=/');

    expect($lines)->toHaveCount(1)
        ->and($lines[0])->toContain('zsh')
        ->and(preg_match('/\bloop\b|\bset -- \$/i', $lines[0]))->toBe(1)
        ->and(preg_match('/\bliteral\b/i', $lines[0]))->toBe(1)
        ->and(preg_match('/\b(once per|one call per|each)\b/i', $lines[0]))->toBe(1);
})->with(['app', 'package'])->group('R63', 'AC119');

it('tells the project to clear a stale Larastan result cache once before calling the analyzer broken', function (string $fixture, bool $ddev, string $command) {
    $dir = $this->project($fixture, ddev: $ddev);

    $this->setupRun($dir, ['--yes' => true]);
    $lines = runnerHostLoopLines((string) $this->read($dir, RUNNER_HOST_LOOP_GUIDELINE), '/clear-result-cache/');

    expect($lines)->toHaveCount(1)
        ->and($lines[0])->toContain($command)
        ->and($lines[0])->toContain('LARAVEL_VERSION')
        ->and(preg_match('/\bonce\b/i', $lines[0]))->toBe(1)
        ->and(preg_match('/\bbroken\b/i', $lines[0]))->toBe(1);

    if (! $ddev) {
        expect($lines[0])->not->toContain('ddev exec');
    }
})->with([
    'app on DDEV' => ['app', true, 'ddev exec vendor/bin/phpstan clear-result-cache'],
    'package on DDEV' => ['package', true, 'ddev exec vendor/bin/phpstan clear-result-cache'],
    'package on the host' => ['package', false, 'vendor/bin/phpstan clear-result-cache'],
])->group('R63', 'AC120');
