<?php

declare(strict_types=1);

/**
 * The PHPStan notice never recommends Pest's PHPStan plugin to a project on Pest 4: every
 * pestphp/pest-plugin-phpstan version requires Pest 5 (https://packagist.org/packages/pestphp/pest-plugin-phpstan,
 * 5.0.0 to 5.3.1 require `pestphp/pest: ^5.0.0`). The installed version in composer.lock decides, else the
 * lowest major the constraint names; an unreadable major gets a neutral line.
 *
 * Requirements R8. Skills-gaps row 314 (orchestrator ruling on S12c: never recommend a package that cannot
 * install on the project's Pest major). Builder-written under G3.
 */

/**
 * A package on Larastan with the given Pest constraint, and optionally a composer.lock pinning a Pest version.
 */
function pestMajorPackage(string $dir, string $constraint, ?string $locked = null): void
{
    $composer = json_decode((string) file_get_contents($dir.'/composer.json'), true);
    $composer['require-dev'] = array_merge($composer['require-dev'] ?? [], ['larastan/larastan' => '^3.0', 'pestphp/pest' => $constraint]);
    file_put_contents($dir.'/composer.json', json_encode($composer, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");

    if ($locked !== null) {
        file_put_contents($dir.'/composer.lock', json_encode(['packages' => [], 'packages-dev' => [['name' => 'pestphp/pest', 'version' => $locked]]], JSON_PRETTY_PRINT)."\n");
    }
}

/**
 * The printed lines (not diff lines) naming the plugin.
 *
 * @return list<string>
 */
function pestMajorLines(string $output): array
{
    return array_values(array_filter(
        preg_split('/\R/', $output) ?: [],
        static fn (string $line): bool => $line !== '' && preg_match('/^[+\-@ ]/', $line) !== 1 && str_contains($line, 'pestphp/pest-plugin-phpstan'),
    ));
}

it('tells a Pest 4 package the plugin needs Pest 5, never to require it', function (string $constraint, ?string $locked) {
    $dir = $this->project('package');
    pestMajorPackage($dir, $constraint, $locked);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);
    $lines = pestMajorLines($output);

    expect($code)->toBe(0)
        ->and($lines)->toHaveCount(1)
        ->and($lines[0])->toContain('needs Pest 5')
        ->and($lines[0])->toContain('tests')
        ->and($lines[0])->not->toContain('require pestphp/pest-plugin-phpstan');
})->with([
    'constraint ^4.7' => ['^4.7', null],
    'constraint ^4.0|^5.0, no lock (lowest major)' => ['^4.0|^5.0', null],
    'lock on v4.7.1 under ^4.0|^5.0' => ['^4.0|^5.0', 'v4.7.1'],
])->group('R8');

it('tells a Pest 5 package to require the plugin', function (string $constraint, ?string $locked) {
    $dir = $this->project('package');
    pestMajorPackage($dir, $constraint, $locked);

    [, $output] = $this->setupRun($dir, ['--yes' => true]);
    $lines = pestMajorLines($output);

    expect($lines)->toHaveCount(1)
        ->and($lines[0])->toContain('require pestphp/pest-plugin-phpstan (Pest 5)');
})->with([
    'constraint ^5.0, no lock' => ['^5.0', null],
    'lock on v5.1.0 under ^4.0|^5.0' => ['^4.0|^5.0', 'v5.1.0'],
])->group('R8');

it('gives a neutral line when the Pest major cannot be read', function (string $constraint) {
    $dir = $this->project('package');
    pestMajorPackage($dir, $constraint);

    [, $output] = $this->setupRun($dir, ['--yes' => true]);
    $lines = pestMajorLines($output);

    expect($lines)->toHaveCount(1)
        ->and($lines[0])->toContain('Pest version is unknown')
        ->and($lines[0])->toContain('tests')
        ->and($lines[0])->not->toContain('needs Pest 5')
        ->and($lines[0])->not->toContain('require pestphp/pest-plugin-phpstan');
})->with([
    'a wildcard' => ['*'],
    'a branch alias' => ['dev-main'],
])->group('R8');

it('names an older Pest major as it is, never as Pest 4', function () {
    $dir = $this->project('package');
    pestMajorPackage($dir, '^3.0');

    [, $output] = $this->setupRun($dir, ['--yes' => true]);
    $lines = pestMajorLines($output);

    expect($lines)->toHaveCount(1)
        ->and($lines[0])->toContain('Pest 3')
        ->and($lines[0])->not->toContain('Pest 4')
        ->and($lines[0])->not->toContain('require pestphp/pest-plugin-phpstan');
})->group('R8');
