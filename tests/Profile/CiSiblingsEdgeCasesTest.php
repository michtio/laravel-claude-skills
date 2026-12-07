<?php

declare(strict_types=1);

/**
 * Edge cases of `laravel.ci_siblings` and `laravel.suite_budget` the gate leaves open: a lowercase `github_` secret
 * name, a path with a shell character and a path deeper than `../<dir>` are refused, an empty token secret (a pull request from a fork) clones
 * without the header, a partial `suite_budget` keeps the default of the field it leaves out, and both keys are printed
 * among the options. R127, R130.
 */

use Michtio\LaravelClaudeSkills\Tests\Support\CiSiblingsWorkflow as Workflow;

it('refuses a token_secret that starts with github_ in any case', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_siblings' => [
        ['repository' => 'example/sibling-package', 'path' => '../sibling-package', 'token_secret' => 'github_pat'],
    ]]]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('laravel.ci_siblings.0.token_secret');
})->group('R127');

it('refuses a path with a shell character', function (string $path) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_siblings' => [
        ['repository' => 'example/sibling-package', 'path' => $path],
    ]]]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('laravel.ci_siblings.0.path');
})->with([
    'a dollar sign' => ['../$HOME'],
    'a backtick' => ['../a`id`'],
    'a semicolon' => ['../a;id'],
    'a climb back in' => ['../a/../b'],
    'a hidden directory' => ['../.sibling'],
])->group('R127');

it('refuses a path deeper than one directory next to the checkout', function (string $path) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_siblings' => [
        ['repository' => 'example/sibling-package', 'path' => $path],
    ]]]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('laravel.ci_siblings.0.path');
})->with([
    'two parents' => ['../../sibling-package'],
    'a nested directory' => ['../shared/package'],
    'two parents and a nested directory' => ['../../a/b'],
])->group('R127');

it('refuses the same sibling path twice in another case', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_siblings' => [
        ['repository' => 'example/sibling-package', 'path' => '../shared'],
        ['repository' => 'example/other-sibling', 'path' => '../Shared'],
    ]]]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('laravel.ci_siblings.1');
})->group('R127');

it('clones without the token header when the secret is empty, and names the secret when that clone fails', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_siblings' => [
        ['repository' => 'example/sibling-package', 'path' => '../sibling-package', 'token_secret' => 'SIBLINGS_TOKEN'],
    ]]]);

    $this->setupRun($dir, ['--yes' => true]);
    $steps = Workflow::steps($dir);
    $run = Workflow::run($steps[Workflow::indexOfRun($steps, 'https://github.com/example/sibling-package')]);
    $plain = array_values(array_filter(
        preg_split('/\R/', $run) ?: [],
        static fn (string $line): bool => str_starts_with(trim($line), 'git clone '),
    ));

    $guarded = (string) preg_replace('/^.*?if \[ -n "\$SIBLING_TOKEN" \]; then(.*?)\n\s*fi\n.*$/s', '$1', $run);

    expect($run)->toContain('if [ -n "$SIBLING_TOKEN" ]')
        ->and($guarded)->toContain('::add-mask::')
        ->and($guarded)->toContain('GIT_CONFIG_VALUE_0="AUTHORIZATION: basic $auth"')
        ->and($guarded)->not->toContain('git clone')
        ->and($run)->not->toContain('git -c')
        ->and($run)->toMatch('/::error::[^\n]*SIBLINGS_TOKEN/')
        ->and($plain)->toHaveCount(1);
})->group('R127');

it('prints the siblings and the suite budget among the options, a left-out budget field at its default', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => [
        'ci' => true,
        'ci_siblings' => [['repository' => 'example/sibling-package', 'path' => '../sibling-package']],
        'suite_budget' => ['tests' => 1500],
    ]]);

    [, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain('ci_siblings: example/sibling-package at ../sibling-package (profile)')
        ->and($output)->toContain('suite_budget: 1500 tests, 300 seconds (profile)');

    $defaults = $this->project('app');
    [, $defaultOutput] = $this->setupRun($defaults, ['--check' => true]);

    expect($defaultOutput)->toContain('ci_siblings: none (default)')
        ->and($defaultOutput)->toContain('suite_budget: 1000 tests, 300 seconds (default)');
})->group('R130');
