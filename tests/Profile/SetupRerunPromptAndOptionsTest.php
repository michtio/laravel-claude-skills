<?php

declare(strict_types=1);

/**
 * On a rerun a yes at the prompt leaves the project's changed and deleted files as `--yes` does, `--replace` writes
 * nothing and points to `--restore`, the development database pin exception says why it rewrites, `--restore` of a
 * path the setup does not own says so, and `laravel.setup_skip` covers the `--pack-learnings` writes.
 *
 * Requirement R133, with the 2026-12-12 readings: (1) a yes at the prompt applies the same held-back plan;
 * (3) on a rerun `--replace` writes nothing; (4) R86's development database pin keeps its exception and says so;
 * (5) `laravel.setup_skip` covers every write path.
 */

use Michtio\LaravelClaudeSkills\Tests\Support\OwnProjectFiles;
use Michtio\LaravelClaudeSkills\Tests\Support\SetupRerunProject;

it('leaves a deleted hook and an edited script at a yes on a rerun, and applies the other changes', function () {
    $project = SetupRerunProject::install($this);
    $dir = $project['dir'];
    unlink($dir.'/'.SetupRerunProject::HOOK);
    $steps = SetupRerunProject::dropStep($dir);
    // A profile change the setup owns, so the rerun has something to ask about.
    SetupRerunProject::rewriteProfile($dir, ['test_pins' => ['CACHE_STORE' => 'file']]);

    $this->artisan('claude-skills:setup', ['--path' => $dir])
        ->expectsOutputToContain('Left as it is: '.SetupRerunProject::HOOK)
        ->expectsOutputToContain('Left as it is: composer.json')
        ->expectsConfirmation('Apply these changes?', 'yes')
        ->assertExitCode(0);

    expect(is_file($dir.'/'.SetupRerunProject::HOOK))->toBeFalse('a yes at the prompt created the deleted hook again')
        ->and(SetupRerunProject::scripts($dir))->toBe($steps)
        ->and(OwnProjectFiles::pinned((string) file_get_contents($dir.'/phpunit.xml'), 'CACHE_STORE'))->toBe(['env:file']);
})->group('R133');

it('writes nothing for an edited file that --replace names on a rerun and points to --restore', function () {
    $project = SetupRerunProject::install($this);
    $steps = SetupRerunProject::dropStep($project['dir']);

    [$code, $output] = OwnProjectFiles::run($project['dir'], ['--yes', '--replace=composer.json']);

    expect(SetupRerunProject::scripts($project['dir']))->toBe($steps)
        ->and($output)->toContain('--replace=composer.json: the setup ran here before')
        ->and($output)->toContain('rerun with --restore=composer.json')
        ->and($code)->toBe(0);
})->group('R133');

it('says why it rewrites an edited PHPUnit file whose test database pin names the development database on a rerun', function () {
    $project = SetupRerunProject::install($this);
    $dir = $project['dir'];
    $phpunit = (string) file_get_contents($dir.'/phpunit.xml');
    $edited = preg_replace('#(<(env|server) name="DB_DATABASE" value=")[^"]*(")#', '${1}shop${3}', $phpunit, -1, $count);
    expect($count)->toBeGreaterThan(0);
    file_put_contents($dir.'/phpunit.xml', $edited);

    [$code, $output] = OwnProjectFiles::run($dir, ['--yes']);

    expect(OwnProjectFiles::pinned((string) file_get_contents($dir.'/phpunit.xml'), 'DB_DATABASE'))->not->toContain('env:shop')
        ->and($output)->toContain('phpunit.xml: the project changed it since the setup wrote it, but its test database pin names the development database')
        ->and($code)->toBe(0);
})->group('R133', 'R86');

it('says the setup does not own a path that --restore names outside its files', function () {
    $project = SetupRerunProject::install($this);

    [$code, $output] = OwnProjectFiles::run($project['dir'], ['--yes', '--restore=README.md']);

    expect($output)->toContain('--restore=README.md: the setup does not own that path')
        ->and($code)->toBe(0);
})->group('R133');

it('leaves a file that laravel.setup_skip names when --pack-learnings would write it', function (string $skipped, string $written, string $needle) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['setup_skip' => [$skipped]]]);
    $before = is_file($dir.'/'.$skipped) ? (string) file_get_contents($dir.'/'.$skipped) : null;

    [$code, $output] = $this->setupRun($dir, ['--yes' => true, '--pack-learnings' => 'report']);

    expect(is_file($dir.'/'.$skipped) ? (string) file_get_contents($dir.'/'.$skipped) : null)->toBe($before)
        ->and((string) file_get_contents($dir.'/'.$written))->toContain($needle)
        ->and($output)->toContain('laravel.setup_skip names '.$skipped.', so --pack-learnings leaves it')
        ->and($output)->not->toContain('laravel.setup_skip names '.$skipped.', which the setup does not write')
        ->and($code)->toBe(0);
})->with([
    'the ignore file' => ['.gitignore', '.ai/skills-profile.json', '"pack_learnings": "report"'],
    'the profile' => ['.ai/skills-profile.json', '.gitignore', '.ai/pack-learnings.jsonl'],
])->group('R133');
