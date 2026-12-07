<?php

declare(strict_types=1);

/**
 * The `laravel.ci_extensions` option is checked like every other option: a list of unique PHP
 * extension names, each written as setup-php's `extensions` input takes it (a name, optionally
 * with a version suffix such as `swoole-1.9.3`), so nothing else reaches the workflow's YAML.
 * Requirement R101 (builder tests, beside the locked CiExtensionsTest). Skills-gaps row 543.
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;

it('refuses ci_extensions that is not a list of names', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_extensions' => 'redis']]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('laravel.ci_extensions: must be a list of PHP extension names')
        ->and(file_exists($dir.'/'.ProfileTestCase::WORKFLOW))->toBeFalse();
})->group('R101');

it('refuses an extension name the workflow could not carry and writes nothing', function (mixed $name) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_extensions' => ['redis', $name]]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('laravel.ci_extensions.1: must be a PHP extension name')
        ->and(file_exists($dir.'/'.ProfileTestCase::WORKFLOW))->toBeFalse();
})->with([
    'a comma inside a name' => ['gd, intl'],
    'a YAML break' => ["gd\n          run: curl"],
    'a quote' => ["gd'"],
    'a leading digit' => ['1gd'],
    'a disable prefix' => [':mbstring'],
    'an empty name' => [''],
    'a number' => [5],
    'a YAML null' => ['null'],
    'a YAML boolean' => ['True'],
])->group('R101');

it('refuses an extension listed twice', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_extensions' => ['redis', 'redis']]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('laravel.ci_extensions.1: lists redis twice');
})->group('R101');

it('refuses an extension listed twice in another case', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_extensions' => ['redis', 'Redis']]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('laravel.ci_extensions.1: lists Redis twice');
})->group('R101');

it('refuses none, which setup-php reads as disable all shared extensions', function (string $name) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_extensions' => [$name]]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('laravel.ci_extensions.0: must be a PHP extension name')
        ->and(file_exists($dir.'/'.ProfileTestCase::WORKFLOW))->toBeFalse();
})->with(['none', 'None'])->group('R101');

it('accepts an extension with a version suffix', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_extensions' => ['swoole-1.9.3', 'xdebug-beta']]]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW))->toContain('extensions: swoole-1.9.3, xdebug-beta');
})->group('R101');

it('prints the ci extensions among the settings', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_extensions' => ['redis', 'gd']]]);

    [, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($output)->toContain('ci_extensions: redis, gd (profile)');
})->group('R101');

it('prints ci_extensions as none from the default when the profile does not set it', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($output)->toContain('ci_extensions: none (default)');
})->group('R101');


it('plans only the workflow when ci_extensions changes', function () {
    $dir = $this->applied('app', ['version' => 1, 'laravel' => ['ci' => true, 'ci_extensions' => ['redis']]]);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_extensions' => ['redis', 'gd']]]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(array_values(array_diff($this->diffPaths($output), [ProfileTestCase::STATE])))->toBe([ProfileTestCase::WORKFLOW])
        ->and($code)->toBe(1);
})->group('R101');

it('writes no workflow for ci_extensions while ci is off', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci_extensions' => ['redis']]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and($output)->toContain('ci_extensions: redis (profile)')
        ->and(file_exists($dir.'/'.ProfileTestCase::WORKFLOW))->toBeFalse();
})->group('R101');

it('writes no extensions line for an empty ci_extensions list', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_extensions' => []]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and($output)->toContain('ci_extensions: none (profile)')
        ->and((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW))->not->toContain('extensions:');
})->group('R101');
