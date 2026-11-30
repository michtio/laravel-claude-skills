<?php

declare(strict_types=1);

/**
 * The orphaned-runs line of the runner guideline also names `docker top`, since `ddev exec ps` can miss the run.
 *
 * Requirement R84 (AC187); AC133 stays green (tests/Profile/RunnerOrphanedRunsTest.php pins the same one line).
 * Skills-gaps row 470: a full-suite `ddev exec ... vendor/bin/pest` moved to the background and then stopped kept
 * running inside the web container; `ddev exec ps` did not list it, `docker top ddev-<project>-web` did, and the
 * leftover run dropped tables under the next run on the same test database until it was killed as root.
 * Contract: tests/S12q/CONTRACT.md, section 5.
 */

const RUNNER_DOCKER_TOP_GUIDELINE = '.ai/guidelines/claude-skills-runner.md';

/**
 * The guideline lines that match a pattern.
 *
 * @return list<string>
 */
function runnerDockerTopLines(string $guideline, string $pattern): array
{
    return array_values(array_filter(
        preg_split('/\R/', $guideline) ?: [],
        static fn (string $line): bool => preg_match($pattern, $line) === 1,
    ));
}

it('tells a DDEV project to check docker top and kill leftovers as root, with the project name filled in', function (string $fixture) {
    $dir = $this->project($fixture, ddev: true);

    $this->setupRun($dir, ['--yes' => true]);
    $lines = runnerDockerTopLines((string) $this->read($dir, RUNNER_DOCKER_TOP_GUIDELINE), '/\borphan/i');

    // The fixtures name their DDEV project `fixture` (tests/Setup/TestCase.php).
    expect($lines)->toHaveCount(1)
        ->and($lines[0])->toContain('docker top')
        ->and($lines[0])->toContain('ddev-fixture-web')
        ->and($lines[0])->not->toContain('<project>')
        ->and($lines[0])->toContain('-eo args')
        ->and(preg_match('/\bcan miss\b/i', $lines[0]))->toBe(1)
        ->and($lines[0])->toContain('docker exec -u root')
        ->and($lines[0])->toContain('pkill');
})->with(['app', 'package'])->group('R84', 'AC187');
