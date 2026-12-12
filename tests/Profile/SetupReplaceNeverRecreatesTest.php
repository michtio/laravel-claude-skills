<?php

declare(strict_types=1);

/**
 * `--replace` writes over a file the project changed but never creates a file the project deleted: only `--restore`
 * (or `--restore-all`) does, and the run says so.
 *
 * Requirement R133 (`--restore=<path>` and `--restore-all` put the setup's version back).
 */

use Michtio\LaravelClaudeSkills\Tests\Support\OwnProjectFiles;
use Michtio\LaravelClaudeSkills\Tests\Support\SetupRerunProject;

it('leaves a deleted setup file deleted under --yes --replace and points to --restore', function () {
    $project = SetupRerunProject::install($this);
    unlink($project['dir'].'/'.SetupRerunProject::HOOK);

    [$code, $output] = OwnProjectFiles::run($project['dir'], ['--yes', '--replace='.SetupRerunProject::HOOK]);

    expect(is_file($project['dir'].'/'.SetupRerunProject::HOOK))->toBeFalse('--replace created the deleted hook again')
        ->and($output)->toContain('--replace never creates a deleted file again; rerun with --yes --restore='.SetupRerunProject::HOOK)
        ->and($code)->toBe(0);
})->group('R133');
