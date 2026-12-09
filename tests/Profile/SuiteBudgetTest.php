<?php

declare(strict_types=1);

/**
 * The profile's `laravel.suite_budget`: when the full suite passes it, the gated-build docs call for a
 * consolidation-and-speed slice. The setup accepts and validates the key, prints it among the options and
 * docs/profile.md documents it with its default. R130, AC239 (Pest groups). Contract: tests/S12z/CONTRACT.md.
 *
 * API sketch (the names this file locks):
 *   - the profile key `laravel.suite_budget`, an object with positive integers `tests` and `seconds`;
 *   - a known key: never named as `Ignoring unknown profile key: laravel.suite_budget`;
 *   - printed among the options: one output line holds `suite_budget`, the tests and the seconds, on every run;
 *   - a bad value is refused with its field path: `laravel.suite_budget` (not an object, an unknown field) or
 *     `laravel.suite_budget.tests` and `laravel.suite_budget.seconds` (not a positive integer), and nothing is written;
 *   - docs/profile.md: the options table has a `suite_budget` row that names `tests`, `seconds` and the default 1000
 *     and 300.
 *
 * Not pinned: a missing `tests` or `seconds` (the criteria do not say), a float such as 1500.0, the plan output.
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;

it('takes suite_budget as a known key and prints it among the options', function (array $options) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['suite_budget' => ['tests' => 1500, 'seconds' => 600]]]);

    [$code, $output] = $this->setupRun($dir, $options);
    $lines = array_values(array_filter(
        preg_split('/\R/', $output) ?: [],
        static fn (string $line): bool => str_contains($line, 'suite_budget') && str_contains($line, '1500') && str_contains($line, '600'),
    ));

    expect($lines)->not->toBeEmpty('no output line holds suite_budget, 1500 and 600');
    expect($output)->not->toContain('Ignoring unknown profile key: laravel.suite_budget');
    expect($output)->not->toContain('Invalid profile');
    expect($code)->toBeIn([0, 1]);
})->with([
    'a run that applies' => [['--yes' => true]],
    'a check run' => [['--check' => true]],
])->group('R130', 'AC239');

it('refuses an invalid suite_budget with its field path and writes nothing', function (mixed $budget, array $needles) {
    $dir = $this->project('app', ddev: true);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['suite_budget' => $budget]]);
    $before = $this->snapshot($dir);

    foreach ([['--check' => true], ['--yes' => true]] as $options) {
        [$code, $output] = $this->setupRun($dir, $options);

        expect($code)->toBe(1)
            ->and($output)->toContain('Invalid profile .ai/skills-profile.json');

        foreach ($needles as $needle) {
            expect($output)->toContain($needle);
        }

        expect($output)->not->toContain('Applied');
        expect($output)->not->toContain('No changes');
        expect($this->snapshot($dir))->toBe($before);
        expect(file_exists($dir.'/'.ProfileTestCase::STATE))->toBeFalse();
    }
})->with([
    'a string' => ['big', ['laravel.suite_budget']],
    'a number' => [1500, ['laravel.suite_budget']],
    'a list' => [[1500, 600], ['laravel.suite_budget']],
    'a boolean' => [true, ['laravel.suite_budget']],
    'an unknown field' => [['tests' => 1500, 'seconds' => 600, 'minutes' => 10], ['laravel.suite_budget', 'minutes']],
    'tests of zero' => [['tests' => 0, 'seconds' => 600], ['laravel.suite_budget.tests']],
    'tests below zero' => [['tests' => -5, 'seconds' => 600], ['laravel.suite_budget.tests']],
    'tests as a string' => [['tests' => '1500', 'seconds' => 600], ['laravel.suite_budget.tests']],
    'tests as a fraction' => [['tests' => 1.5, 'seconds' => 600], ['laravel.suite_budget.tests']],
    'tests as a boolean' => [['tests' => true, 'seconds' => 600], ['laravel.suite_budget.tests']],
    'tests as a list' => [['tests' => [1500], 'seconds' => 600], ['laravel.suite_budget.tests']],
    'seconds of zero' => [['tests' => 1500, 'seconds' => 0], ['laravel.suite_budget.seconds']],
    'seconds below zero' => [['tests' => 1500, 'seconds' => -1], ['laravel.suite_budget.seconds']],
    'seconds as a string' => [['tests' => 1500, 'seconds' => '600'], ['laravel.suite_budget.seconds']],
    'seconds as a fraction' => [['tests' => 1500, 'seconds' => 0.5], ['laravel.suite_budget.seconds']],
    'seconds as a boolean' => [['tests' => 1500, 'seconds' => false], ['laravel.suite_budget.seconds']],
])->group('R130', 'AC239');

it('documents suite_budget and its default in the options table of docs/profile.md', function () {
    $docs = (string) file_get_contents(__DIR__.'/../../docs/profile.md');
    $rows = array_values(array_filter(
        preg_split('/\R/', $docs) ?: [],
        static fn (string $line): bool => str_starts_with($line, '| `suite_budget`'),
    ));

    expect($rows)->toHaveCount(1, 'the options table has no row for suite_budget');

    foreach (['`tests`', '`seconds`', '1000', '300'] as $needle) {
        expect($rows[0])->toContain($needle);
    }
})->group('R130', 'AC239');
