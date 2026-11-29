<?php

declare(strict_types=1);

/**
 * The DDEV runner guideline says how to pass several paths held in a variable through `ddev exec`.
 *
 * Requirement R57 (AC107). Skills-gaps row 416: an agent shell running zsh does not split a
 * variable holding several paths into words, so `ddev exec vendor/bin/pint $F` passes them as
 * one argument. Written out, or as one string in double quotes, `ddev exec "vendor/bin/pint $F"`,
 * the container's bash splits them.
 * Contract: tests/S12l/CONTRACT.md, section 5.
 */

const RUNNER_PATH_LIST_GUIDELINE = '.ai/guidelines/claude-skills-runner.md';

/**
 * The guideline lines about several paths held in a shell variable.
 *
 * @return list<string>
 */
function runnerPathListLines(string $guideline): array
{
    return array_values(array_filter(
        preg_split('/\R/', $guideline) ?: [],
        static fn (string $line): bool => preg_match('/\b(several|multiple) paths\b|\bpath list\b|\blist of paths\b/i', $line) === 1
            && preg_match('/\bvariable\b/i', $line) === 1,
    ));
}

it('tells a DDEV project how to pass several paths held in a variable under zsh', function (string $fixture) {
    $dir = $this->project($fixture, ddev: true);

    $this->setupRun($dir, ['--yes' => true]);
    $lines = runnerPathListLines((string) $this->read($dir, RUNNER_PATH_LIST_GUIDELINE));

    expect($lines)->toHaveCount(1)
        ->and($lines[0])->toContain('zsh')
        ->and($lines[0])->toContain('one argument')
        ->and($lines[0])->toContain('ddev exec "vendor/bin/pint $F"')
        ->and(preg_match('/\b(does not|doesn\'t|never|not) (word-)?split\b/i', $lines[0]))->toBe(1);
})->with(['app', 'package'])->group('R57');
