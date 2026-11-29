<?php

declare(strict_types=1);

/**
 * `claude-skills:setup` advises `boost:update` when Boost's composed CLAUDE.md or AGENTS.md
 * lacks the pack's current runner guideline, and never fails `--check` for it.
 *
 * Requirements R4, R8. Skills-gaps row 282, the guideline half: after a pack upgrade the
 * setup rewrote `.ai/guidelines/claude-skills-runner.md`, but CLAUDE.md kept Boost's older
 * composed copy until `boost:update` ran, and nothing said so. Boost composes a Markdown
 * guideline as written, trimmed (Laravel\Boost\Install\GuidelineComposer::guideline),
 * inside its `<laravel-boost-guidelines>` block. Builder-written under G3 (S11d).
 */

use Michtio\LaravelClaudeSkills\Setup\Planners\RunnerGuidelinePlanner;

/**
 * Write a file at the project root with Boost's guidelines block around the given body.
 */
function runnerAdvisoryBoostFile(string $dir, string $file, string $body): void
{
    file_put_contents($dir.'/'.$file, "# Project\n\n<laravel-boost-guidelines>\n=== foundation rules ===\n\nBoost text.\n\n=== .ai/claude-skills-runner rules ===\n\n".$body."\n\n</laravel-boost-guidelines>\n");
}

it('advises boost:update when the composed CLAUDE.md holds an older runner guideline, and --check still passes', function () {
    $dir = $this->applied('app', ['version' => 1], ddev: true);
    runnerAdvisoryBoostFile($dir, 'CLAUDE.md', "# Command runner: DDEV\n\nAn older copy.");

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(0)
        ->and($output)->toContain('No changes')
        ->and($output)->toContain('CLAUDE.md lacks the current runner guideline ('.RunnerGuidelinePlanner::PATH.')')
        ->and($output)->toContain('ddev artisan boost:update');
})->group('R4', 'R8');

it('names AGENTS.md too when its composed guideline is stale', function () {
    $dir = $this->applied('package', ['version' => 1], ddev: true);
    runnerAdvisoryBoostFile($dir, 'AGENTS.md', 'An older copy.');

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(0)
        ->and($output)->toContain('AGENTS.md lacks the current runner guideline')
        ->and($output)->toMatch('/ddev exec (env )?((APP_DEBUG=true|APP_ENV=local) )*php vendor\/bin\/testbench boost:update/');
})->group('R4', 'R8');

it('gives no advisory when the composed block holds the current runner guideline', function () {
    $dir = $this->applied('app', ['version' => 1], ddev: true);
    runnerAdvisoryBoostFile($dir, 'CLAUDE.md', trim((string) $this->read($dir, RunnerGuidelinePlanner::PATH)));

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(0)
        ->and($output)->not->toContain('lacks the current runner guideline');
})->group('R4', 'R8');

it('does not read a CLAUDE.md without Boost\'s block', function () {
    $dir = $this->applied('app', ['version' => 1], ddev: true);
    file_put_contents($dir.'/CLAUDE.md', "# Project notes\n\nNo Boost here.\n");

    [, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->not->toContain('lacks the current runner guideline');
})->group('R4', 'R8');

it('gives no advisory to a host application, which has no runner guideline', function () {
    $dir = $this->applied('app', ['version' => 1]);
    runnerAdvisoryBoostFile($dir, 'CLAUDE.md', 'Anything.');

    [, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->not->toContain('lacks the current runner guideline');
})->group('R4', 'R8');
