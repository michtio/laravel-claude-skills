<?php

declare(strict_types=1);

/**
 * The setup merges its gate steps into an existing `scripts.test`: the project's steps stay in their order, and each
 * missing setup step goes after the setup steps already there.
 *
 * Requirements R9 and R86 (amended 2026-12-01): existing steps are kept in their order; the setup adds only its
 * missing gate steps.
 */

use Michtio\LaravelClaudeSkills\Setup\Planners\ComposerScriptPlanner;

it('merges each missing setup step after the setup steps already present', function (array $own, array $merged) {
    $steps = ['@php artisan config:clear --ansi', 'pint --test', 'pest', 'bash .githooks/gitleaks-check'];

    expect(ComposerScriptPlanner::merge($own, $steps))->toBe($merged);
})->with([
    'nothing yet' => [[], ['@php artisan config:clear --ansi', 'pint --test', 'pest', 'bash .githooks/gitleaks-check']],
    'the first step goes first' => [['pest', 'npm test'], ['@php artisan config:clear --ansi', 'pint --test', 'pest', 'bash .githooks/gitleaks-check', 'npm test']],
    'steps of its own out of the setup order' => [['pest', 'pint --test'], ['@php artisan config:clear --ansi', 'pest', 'pint --test', 'bash .githooks/gitleaks-check']],
    'all present' => [['@php artisan config:clear --ansi', 'a', 'pint --test', 'pest', 'bash .githooks/gitleaks-check', 'b'], ['@php artisan config:clear --ansi', 'a', 'pint --test', 'pest', 'bash .githooks/gitleaks-check', 'b']],
])->group('R9', 'R86');

it('counts a step as present by its tool, flags and runner prefix ignored', function (string $own) {
    $steps = ['@php artisan config:clear --ansi', 'pint --test', 'pest', 'bash .githooks/gitleaks-check'];

    expect(ComposerScriptPlanner::merge([$own], $steps))->not->toContain('pest')
        ->and(ComposerScriptPlanner::merge([$own], $steps))->toContain($own);
})->with([
    'a flag' => ['pest --parallel'],
    'the vendor binary' => ['vendor/bin/pest'],
    'the vendor binary with flags' => ['./vendor/bin/pest --parallel --coverage'],
    'through php' => ['@php vendor/bin/pest --compact'],
])->group('R9', 'R86');

it('still adds a step whose tool differs', function (string $own, array $expected) {
    $steps = ['@php artisan config:clear --ansi', 'pint --test', 'pest', 'bash .githooks/gitleaks-check'];

    expect(ComposerScriptPlanner::merge([$own], $steps))->toContain(...$expected);
})->with([
    'pest-like name' => ['pestle', ['pest']],
    'another artisan command' => ['@php artisan test', ['@php artisan config:clear --ansi', 'pest']],
    'another script run by bash' => ['bash scripts/other.sh', ['bash .githooks/gitleaks-check']],
])->group('R9', 'R86');

it('reads the tool of a step', function (string $step, string $tool) {
    expect(ComposerScriptPlanner::tool($step))->toBe($tool);
})->with([
    ['pest', 'pest'],
    ['vendor/bin/pest --parallel', 'pest'],
    ['@php vendor/bin/testbench package:test --ansi', 'testbench package:test'],
    ['phpstan analyse --no-progress', 'phpstan analyse'],
    ['@php artisan test --parallel', 'artisan test'],
    ['composer pint', 'pint'],
    ['npm run lint', 'npm'],
    ['', ''],
])->group('R9', 'R86');

it('refuses a scripts.test that is neither a command nor a list of commands, writing nothing', function () {
    $dir = $this->project('app');
    $composer = json_decode((string) file_get_contents($dir.'/composer.json'), true);
    $composer['scripts'] = ['test' => ['first' => 'pest', 'second' => ['nested']]];
    file_put_contents($dir.'/composer.json', json_encode($composer, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");
    $before = (string) file_get_contents($dir.'/composer.json');

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('composer.json scripts.test is neither a command nor a list of commands')
        ->and(file_get_contents($dir.'/composer.json'))->toBe($before)
        ->and(is_file($dir.'/.githooks/commit-msg'))->toBeFalse();
})->group('R86');
