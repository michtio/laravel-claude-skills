<?php

declare(strict_types=1);

/**
 * A rerun leaves a PHPUnit file the project changed, except a test database pin that names the development database,
 * which is still changed under `--yes`: a suite that refreshes the database would wipe it.
 *
 * Requirements R133 (the rerun keeps the project's changes) and R86 (the development database pin is always changed).
 */

use Michtio\LaravelClaudeSkills\Tests\Support\OwnProjectFiles;
use Michtio\LaravelClaudeSkills\Tests\Support\SetupRerunProject;

it('still changes a pin that names the development database in a phpunit.xml the project changed', function () {
    $project = SetupRerunProject::install($this);
    $phpunit = (string) file_get_contents($project['dir'].'/phpunit.xml');
    $test = OwnProjectFiles::pinned($phpunit, 'DB_DATABASE');
    $edited = (string) preg_replace('/(name="DB_DATABASE" value=")[^"]*"/', '${1}shop"', $phpunit);
    file_put_contents($project['dir'].'/phpunit.xml', str_replace(SetupRerunProject::DROPPED_PIN, '', $edited));

    [$code] = OwnProjectFiles::run($project['dir'], ['--yes']);

    expect(OwnProjectFiles::pinned((string) file_get_contents($project['dir'].'/phpunit.xml'), 'DB_DATABASE'))->toBe($test)
        ->and($code)->toBe(0);
})->group('R133', 'R86');

it('leaves a phpunit.xml the project changed when no pin names the development database', function () {
    $project = SetupRerunProject::install($this);
    $edited = SetupRerunProject::dropPin($project['dir']);

    [$code, $output] = OwnProjectFiles::run($project['dir'], ['--yes']);

    expect(file_get_contents($project['dir'].'/phpunit.xml'))->toBe($edited)
        ->and($output)->toContain('Left as it is: phpunit.xml')
        ->and($code)->toBe(0);
})->group('R133');

it('says it leaves a development database pin when laravel.setup_skip names the PHPUnit file, and fails --check', function () {
    $project = SetupRerunProject::install($this);
    $edited = (string) preg_replace('/(name="DB_DATABASE" value=")[^"]*"/', '${1}shop"', (string) file_get_contents($project['dir'].'/phpunit.xml'));
    file_put_contents($project['dir'].'/phpunit.xml', $edited);
    SetupRerunProject::rewriteProfile($project['dir'], ['setup_skip' => ['phpunit.xml']]);

    [$code, $output] = OwnProjectFiles::run($project['dir'], ['--yes']);
    [$check] = OwnProjectFiles::run($project['dir'], ['--check']);

    expect(file_get_contents($project['dir'].'/phpunit.xml'))->toBe($edited)
        ->and($output)->toContain('laravel.setup_skip names phpunit.xml, so the setup leaves that pin')
        ->and($output)->not->toContain('The setup changes the pin')
        ->and($code)->toBe(0)
        ->and($check)->toBe(1);
})->group('R133', 'R86');
