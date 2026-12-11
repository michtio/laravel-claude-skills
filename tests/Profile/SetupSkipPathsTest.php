<?php

declare(strict_types=1);

/**
 * `laravel.setup_skip` lists paths the setup never writes.
 *
 * Requirement R133, AC245 (its second clause). Given a profile whose `laravel.setup_skip` names a path, the setup
 * writes every other file it would write and never writes that path, on the first run and on a rerun, and the manifest
 * does not record it, since the setup never wrote it. The key is a known one: the setup does not report it as an
 * unknown profile key. Contract: tests/S12aa/CONTRACT.md. The project fixture is tests/Support/SetupRerunProject.php.
 *
 * Not pinned (the criteria say nothing): what the setup prints about a skipped path, how an invalid value is refused,
 * and whether `--restore` of a skipped path writes it.
 */

use Michtio\LaravelClaudeSkills\Tests\Support\OwnProjectFiles;
use Michtio\LaravelClaudeSkills\Tests\Support\SetupRerunProject;

it('never writes a path named in laravel.setup_skip, on the first run or on a rerun, and writes the rest', function (string $path) {
    $project = SetupRerunProject::install($this, ['setup_skip' => [$path]]);

    expect(is_file($project['dir'].'/'.$path))->toBeFalse($path.' was written on the first run')
        ->and(is_file($project['dir'].'/.githooks/gitleaks-check'))->toBeTrue('the setup wrote nothing else')
        ->and(array_key_exists($path, SetupRerunProject::manifest($project['dir'])))->toBeFalse('the manifest records '.$path);

    [$code] = OwnProjectFiles::run($project['dir'], ['--yes']);

    expect(is_file($project['dir'].'/'.$path))->toBeFalse($path.' was written on the rerun')
        ->and($code)->toBe(0);
})->with([
    'the DDEV hook' => [SetupRerunProject::HOOK],
    'the commit hook' => ['.githooks/commit-msg'],
    'the CI workflow' => ['.github/workflows/claude-skills-gate.yml'],
])->group('R133', 'AC245');

it('writes a path again once it leaves laravel.setup_skip', function () {
    $project = SetupRerunProject::install($this, ['setup_skip' => [SetupRerunProject::HOOK]]);
    expect(is_file($project['dir'].'/'.SetupRerunProject::HOOK))->toBeFalse('the hook was written although laravel.setup_skip names it');

    SetupRerunProject::rewriteProfile($project['dir']);
    [$code] = OwnProjectFiles::run($project['dir'], ['--yes']);

    expect(is_file($project['dir'].'/'.SetupRerunProject::HOOK))->toBeTrue('the path is still skipped')
        ->and($code)->toBe(0);
})->group('R133', 'AC245');

it('takes laravel.setup_skip as a known profile key', function () {
    $project = SetupRerunProject::install($this, ['setup_skip' => ['.githooks/commit-msg']]);

    [$code, $output] = OwnProjectFiles::run($project['dir'], ['--yes']);

    expect($output)->not->toContain('Ignoring unknown profile key: laravel.setup_skip')
        ->and($code)->toBe(0);
})->group('R133', 'AC245');
