<?php

declare(strict_types=1);

/**
 * The setup's phpstan.neon analyzes a package's tests with Pest support: Pest's PHPStan plugin
 * (pestphp/pest-plugin-phpstan) is included when the package requires it, and the setup says so when the tests
 * are analyzed without it. Requirements R8. Gaps row 314 (a package's first gate; orchestrator ruling on S12c, the
 * gate writer's choice of the plugin, pending the owner).
 * Contract: tests/S12c/CONTRACT.md, section 5.
 *
 * Output lines are read one by one; a line that starts with `+`, `-`, `@` or a space belongs to a diff (the
 * written phpstan.neon names the plugin's extension in its own text), so only the other lines count as
 * something the setup printed.
 */

use Symfony\Component\Yaml\Yaml;

/**
 * The plugin's extension, as the written phpstan.neon includes it.
 */
const PEST_AWARE_PHPSTAN_INCLUDE = 'vendor/pestphp/pest-plugin-phpstan/extension.neon';

/**
 * Add packages to composer.json's require-dev.
 *
 * @param array<string, string> $packages
 */
function pestAwarePhpstanRequire(string $dir, array $packages): void
{
    $composer = json_decode((string) file_get_contents($dir.'/composer.json'), true);
    $composer['require-dev'] = array_merge($composer['require-dev'] ?? [], $packages);
    file_put_contents($dir.'/composer.json', json_encode($composer, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");
}

/**
 * The written phpstan.neon, parsed.
 *
 * @return array<string, mixed>
 */
function pestAwarePhpstanConfig(string $dir): array
{
    return Yaml::parse((string) file_get_contents($dir.'/phpstan.neon'));
}

/**
 * The printed lines of an output (not diff lines) naming the plugin.
 *
 * @return list<string>
 */
function pestAwarePhpstanPluginLines(string $output): array
{
    $found = [];

    foreach (preg_split('/\R/', $output) ?: [] as $line) {
        if ($line === '' || preg_match('/^[+\-@ ]/', $line) === 1) {
            continue;
        }

        if (str_contains($line, 'pestphp/pest-plugin-phpstan')) {
            $found[] = $line;
        }
    }

    return $found;
}

/**
 * A Pest package on Larastan, with extra dev packages.
 *
 * @param array<string, string> $extra
 */
function pestAwarePhpstanPackage(string $dir, array $extra = []): void
{
    pestAwarePhpstanRequire($dir, ['larastan/larastan' => '^3.0', 'pestphp/pest' => '^5.0'] + $extra);
}

// 1. The plugin required: included after Larastan and the pack
// =========================================================================

it('includes the Pest PHPStan plugin after Larastan and the pack when the package requires it', function () {
    $dir = $this->project('package');
    pestAwarePhpstanPackage($dir, ['pestphp/pest-plugin-phpstan' => '^5.3']);

    [$code] = $this->setupRun($dir, ['--yes' => true]);
    $config = pestAwarePhpstanConfig($dir);

    expect($config['includes'] ?? null)->toBe([
        'vendor/larastan/larastan/extension.neon',
        'vendor/michtio/laravel-claude-skills/extension.neon',
        PEST_AWARE_PHPSTAN_INCLUDE,
    ])
        ->and($code)->toBe(0)
        ->and($config['parameters']['paths'])->toBe(['src', 'tests']);
})->group('R8');

it('writes no includes block when phpstan/extension-installer is required with the plugin', function () {
    $dir = $this->project('package');
    pestAwarePhpstanPackage($dir, ['pestphp/pest-plugin-phpstan' => '^5.3', 'phpstan/extension-installer' => '^1.4']);

    $this->setupRun($dir, ['--yes' => true]);
    $raw = (string) file_get_contents($dir.'/phpstan.neon');

    expect(pestAwarePhpstanConfig($dir))->not->toHaveKey('includes')
        ->and($raw)->not->toContain('extension.neon');
})->group('R8');

it('plans phpstan.neon again when the plugin is added after the setup wrote it', function () {
    $dir = $this->project('package');
    pestAwarePhpstanPackage($dir);
    $this->setupRun($dir, ['--yes' => true]);
    pestAwarePhpstanRequire($dir, ['pestphp/pest-plugin-phpstan' => '^5.3']);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain('+    - '.PEST_AWARE_PHPSTAN_INCLUDE)
        // The setup's manifest is planned with every owned file it rewrites.
        ->and(array_values(array_diff($this->diffPaths($output), ['.ai/claude-skills-setup.json'])))->toBe(['phpstan.neon'])
        ->and($code)->toBe(1)
        ->and($output)->not->toContain('edited by hand');
})->group('R8');

it('keeps a rerun with the plugin included at No changes, exit 0', function () {
    $dir = $this->project('package');
    pestAwarePhpstanPackage($dir, ['pestphp/pest-plugin-phpstan' => '^5.3']);
    $this->setupRun($dir, ['--yes' => true]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(0)
        ->and($output)->toContain('No changes');
})->group('R8');

// 2. The plugin missing while tests are analyzed: one printed line
// =========================================================================

it('says once that the tests are analyzed without Pest support when the plugin is missing', function (string $run) {
    $dir = $this->project('package');
    pestAwarePhpstanPackage($dir);

    if ($run === '--check on a set-up package') {
        $this->setupRun($dir, ['--yes' => true]);
    }

    [$code, $output] = $this->setupRun($dir, $run === 'first --yes' ? ['--yes' => true] : ['--check' => true]);
    $lines = pestAwarePhpstanPluginLines($output);

    expect($lines)->toHaveCount(1)
        ->and($lines[0] ?? '')->toContain('tests')
        ->and($code)->toBe(0)
        ->and(pestAwarePhpstanConfig($dir)['parameters']['paths'])->toBe(['src', 'tests']);

    if ($run === '--check on a set-up package') {
        expect($output)->toContain('No changes');
    }
})->with(['first --yes', '--check on a set-up package'])->group('R8');

it('prints no plugin line when the plugin is required', function () {
    $dir = $this->project('package');
    pestAwarePhpstanPackage($dir, ['pestphp/pest-plugin-phpstan' => '^5.3']);

    [, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect(pestAwarePhpstanPluginLines($output))->toBe([]);
})->group('R8');

it('prints no plugin line for an app, whose phpstan.neon does not analyse tests', function () {
    $dir = $this->project('app');
    pestAwarePhpstanRequire($dir, ['larastan/larastan' => '^3.0']);
    mkdir($dir.'/app');

    [, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect(pestAwarePhpstanPluginLines($output))->toBe([])
        ->and(pestAwarePhpstanConfig($dir)['parameters']['paths'])->not->toContain('tests');
})->group('R8');
