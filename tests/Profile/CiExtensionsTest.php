<?php

declare(strict_types=1);

/**
 * PHP extensions for CI from the profile: a suite that needs an extension (redis, gd) gets it in the setup-owned
 * workflow's `setup-php` step without a hand edit of the workflow. R101, AC206 (Pest groups). Gaps row 543.
 * Contract: tests/S12v/CONTRACT.md.
 *
 * API sketch (the names this file locks):
 *   - the profile key `laravel.ci_extensions`, a list of extension names (the criterion's example is
 *     `"ci_extensions": ["redis"]`);
 *   - the written workflow's `shivammathur/setup-php@v2` step gets `with.extensions`, the action's own input: a
 *     comma separated string of the names (`redis`, or `redis, gd`); read here as a split on commas, so the
 *     separator spacing and the order of the names are the builder's;
 *   - no key: the step has no `extensions` line at all (the workflow stays byte-for-byte what it was).
 *
 * Not pinned: validation of a bad value (the criteria do not say), the settings output line, docs/profile.md.
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;
use Symfony\Component\Yaml\Yaml;

/**
 * The `with` map of the written workflow's setup-php step.
 *
 * @return array<string, mixed>
 */
function ciExtensionsSetupPhpWith(string $dir): array
{
    $workflow = Yaml::parse((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW));

    foreach (array_values($workflow['jobs'])[0]['steps'] as $step) {
        if (str_starts_with((string) ($step['uses'] ?? ''), 'shivammathur/setup-php@')) {
            return is_array($step['with'] ?? null) ? $step['with'] : [];
        }
    }

    return [];
}

/**
 * The extension names of that step, split on commas and trimmed.
 *
 * @return list<string>
 */
function ciExtensionsNames(string $dir): array
{
    $value = ciExtensionsSetupPhpWith($dir)['extensions'] ?? '';

    return array_values(array_filter(array_map('trim', explode(',', (string) $value)), static fn (string $name): bool => $name !== ''));
}

it('lists redis under extensions in the setup-php step when the profile lists redis', function (string $fixture) {
    $dir = $this->project($fixture);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_extensions' => ['redis']]]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect(ciExtensionsNames($dir))->toBe(['redis'])
        ->and(ciExtensionsSetupPhpWith($dir))->toHaveKey('php-version')
        ->and($code)->toBe(0);
})->with([
    'an app (one PHP version)' => ['app'],
    'a package (a PHP matrix)' => ['package'],
])->group('R101', 'AC206');

it('lists every extension of the profile, each once, in the setup-php step', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_extensions' => ['redis', 'gd']]]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);
    $names = ciExtensionsNames($dir);
    sort($names);

    expect($names)->toBe(['gd', 'redis'])
        ->and($code)->toBe(0);
})->group('R101', 'AC206');

it('writes no extensions line in the setup-php step when the profile has no ci_extensions', function (string $fixture) {
    $dir = $this->project($fixture);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);
    $workflow = (string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW);

    expect($workflow)->toContain('shivammathur/setup-php@v2')
        ->and($workflow)->not->toContain('extensions')
        ->and(ciExtensionsSetupPhpWith($dir))->not->toHaveKey('extensions')
        ->and($code)->toBe(0);
})->with([
    'an app' => ['app'],
    'a package' => ['package'],
])->group('R101', 'AC206');

it('treats ci_extensions as a known option, not an unknown key', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_extensions' => ['redis']]]);

    [, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect(ciExtensionsNames($dir))->toBe(['redis'])
        ->and($output)->not->toContain('Ignoring unknown profile key: laravel.ci_extensions');
})->group('R101', 'AC206');

it('keeps --check clean with the extensions in place', function () {
    $dir = $this->applied('app', ['version' => 1, 'laravel' => ['ci' => true, 'ci_extensions' => ['redis']]]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(ciExtensionsNames($dir))->toBe(['redis'])
        ->and($output)->toContain('No changes.')
        ->and($code)->toBe(0);
})->group('R101', 'AC206');

it('plans the workflow again, not as a hand edit, when the profile adds ci_extensions', function () {
    $dir = $this->applied('app', ['version' => 1, 'laravel' => ['ci' => true]]);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_extensions' => ['redis']]]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toMatch('/extensions:\s*[\x27\"]?redis/')
        ->and($this->diffPaths($output))->toContain(ProfileTestCase::WORKFLOW)
        ->and($output)->not->toContain('edited by hand')
        ->and($code)->toBe(1);
})->group('R101', 'AC206');
