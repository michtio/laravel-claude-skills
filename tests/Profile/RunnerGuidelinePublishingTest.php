<?php

declare(strict_types=1);

/**
 * The package runner guideline warns that publishing through the Testbench command line writes into the
 * package itself when testbench.yaml sets `laravel: ./`.
 *
 * Requirements R4, R8. Skills-gaps row 323 (a package's S1 build: its install command run through `testbench` with `--force`
 * published onto the package's own config/package.php). Builder-written under G3 (S12c).
 */

use Michtio\LaravelClaudeSkills\Setup\Planners\RunnerGuidelinePlanner;

it('tells a package to test publishing in Pest, never through vendor/bin/testbench', function (bool $ddev) {
    $dir = $this->applied('package', ['version' => 1], ddev: $ddev);
    $lines = array_values(array_filter(
        preg_split('/\R/', (string) $this->read($dir, RunnerGuidelinePlanner::PATH)) ?: [],
        static fn (string $line): bool => str_starts_with($line, '- Publishing:'),
    ));

    expect($lines)->toHaveCount(1)
        ->and($lines[0])->toContain('laravel: ./')
        ->and($lines[0])->toContain('vendor:publish')
        ->and($lines[0])->toContain('Pest');
})->with(['host package' => [false], 'DDEV package' => [true]])->group('R4', 'R8');

it('gives an app no publishing line', function () {
    $dir = $this->applied('app', ['version' => 1], ddev: true);

    expect((string) $this->read($dir, RunnerGuidelinePlanner::PATH))->not->toContain('- Publishing:');
})->group('R4', 'R8');
