<?php

declare(strict_types=1);

/**
 * The DDEV runner guideline says how to pass shell metacharacters through `ddev exec`.
 *
 * Requirements R4, R8. Skills-gaps row 214: `ddev exec vendor/bin/pest --filter='Location|Facade'`
 * fails with "Facade: command not found" (exit 127), because `ddev exec` hands its arguments to
 * `bash -c` in the container with the quotes gone, and the pipe splits the command. As one
 * double-quoted string, `ddev exec "vendor/bin/pest --filter='Location|Facade'"`, it runs.
 * Contract: tests/S11d/CONTRACT.md, section 10.
 */

const RUNNER_QUOTING_GUIDELINE = '.ai/guidelines/claude-skills-runner.md';

/**
 * The guideline lines that mention a shell metacharacter and double quotes.
 *
 * @return list<string>
 */
function runnerQuotingLines(string $guideline): array
{
    return array_values(array_filter(
        preg_split('/\R/', $guideline) ?: [],
        static fn (string $line): bool => preg_match('/metacharacter|pipe/i', $line) === 1 && preg_match('/double[- ]quoted|one quoted string/i', $line) === 1,
    ));
}

it('tells a DDEV project to put a command with shell metacharacters in one double-quoted string', function (string $fixture) {
    $dir = $this->project($fixture, ddev: true);

    $this->setupRun($dir, ['--yes' => true]);
    $lines = runnerQuotingLines((string) $this->read($dir, RUNNER_QUOTING_GUIDELINE));

    expect($lines)->toHaveCount(1)
        ->and($lines[0])->toContain('ddev exec "vendor/bin/pest --filter=\'A|B\'"');
})->with(['app', 'package'])->group('R4', 'R8');
