<?php

declare(strict_types=1);

/**
 * The runner guideline says to look for orphaned test runs in the container after stopping a background `ddev exec`.
 *
 * Requirement R68 (AC133). Skills-gaps row 435: stopping a host task that runs `ddev exec vendor/bin/pest` kills the
 * host-side `ddev exec` client but not pest inside the web container; the orphaned run kept using the shared test
 * database, so the next run failed with "table already exists" until the orphan was killed and the database
 * recreated.
 * Contract: tests/S12n/CONTRACT.md, section 5.
 */

const RUNNER_ORPHAN_GUIDELINE = '.ai/guidelines/claude-skills-runner.md';

/**
 * The guideline lines that match a pattern.
 *
 * @return list<string>
 */
function runnerOrphanLines(string $guideline, string $pattern): array
{
    return array_values(array_filter(
        preg_split('/\R/', $guideline) ?: [],
        static fn (string $line): bool => preg_match($pattern, $line) === 1,
    ));
}

it('tells a DDEV project to kill orphaned test runs in the container after stopping a background ddev exec', function (string $fixture) {
    $dir = $this->project($fixture, ddev: true);

    $this->setupRun($dir, ['--yes' => true]);
    $lines = runnerOrphanLines((string) $this->read($dir, RUNNER_ORPHAN_GUIDELINE), '/\borphan/i');

    expect($lines)->toHaveCount(1)
        ->and($lines[0])->toContain('ddev exec "ps -eo pid,args"')
        ->and(preg_match('/\bbackground\b/i', $lines[0]))->toBe(1)
        ->and(preg_match('/\bstop/i', $lines[0]))->toBe(1)
        ->and(preg_match('/\bpest\b/', $lines[0]))->toBe(1)
        ->and(preg_match('/\bkill\b/i', $lines[0]))->toBe(1)
        ->and(preg_match('/\bnext run\b/i', $lines[0]))->toBe(1);
})->with(['app', 'package'])->group('R68', 'AC133');
