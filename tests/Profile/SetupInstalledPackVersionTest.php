<?php

declare(strict_types=1);

use Illuminate\Support\Facades\Http;

/**
 * Every setup run prints one line naming the installed pack version and the two commands that move the skills forward.
 *
 * Requirement R83 (AC186). Skills-gaps row 469: the vendor copy of the pack moves only on a Composer update, so a setup
 * rerun alone never delivers a new pack to the skills Boost installed. The version comes from
 * `vendor/composer/installed.json` with no network call: for a branch install (`dev-<branch>`) the line also names
 * the source reference, for a tagged version only the version. It names `composer update michtio/laravel-claude-skills`
 * and `boost:update` in the runner's form.
 * Contract: tests/S12q/CONTRACT.md, section 5.
 */

const PACK_VERSION_NAME = 'michtio/laravel-claude-skills';

const PACK_VERSION_REFERENCE = '4f9c2ab7d1e08c36a5b9f0e2d7c14a8b3e6f5d90';

/**
 * Write a `vendor/composer/installed.json` that holds the pack at a version.
 */
function packVersionInstalled(string $dir, string $version): void
{
    @mkdir($dir.'/vendor/composer', 0777, true);
    file_put_contents($dir.'/vendor/composer/installed.json', json_encode([
        'packages' => [
            [
                'name' => 'laravel/boost',
                'version' => '2.10.4',
                'version_normalized' => '2.10.4.0',
                'source' => ['type' => 'git', 'url' => 'https://github.com/laravel/boost.git', 'reference' => 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'],
            ],
            [
                'name' => PACK_VERSION_NAME,
                'version' => $version,
                'version_normalized' => str_starts_with($version, 'dev-') ? $version : $version.'.0',
                'source' => ['type' => 'git', 'url' => 'https://github.com/'.PACK_VERSION_NAME.'.git', 'reference' => PACK_VERSION_REFERENCE],
                'dist' => ['type' => 'zip', 'url' => 'https://api.github.com/repos/'.PACK_VERSION_NAME.'/zipball/'.PACK_VERSION_REFERENCE, 'reference' => PACK_VERSION_REFERENCE],
                'type' => 'library',
            ],
        ],
        'dev' => true,
        'dev-package-names' => [],
    ], JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES));
}

/**
 * The output lines that name the update command for the pack.
 *
 * @return list<string>
 */
function packVersionLines(string $output): array
{
    return array_values(array_filter(
        preg_split('/\R/', $output) ?: [],
        static fn (string $line): bool => str_contains($line, 'composer update '.PACK_VERSION_NAME),
    ));
}

it('names the branch version, its source reference and both commands on one line, with no network call', function (string $version) {
    Http::fake();
    $dir = $this->project('app');
    packVersionInstalled($dir, $version);

    [, $output] = $this->setupRun($dir, ['--yes' => true]);
    $lines = packVersionLines($output);

    expect($lines)->toHaveCount(1)
        ->and($lines[0])->toContain($version)
        ->and(str_contains($lines[0], PACK_VERSION_REFERENCE) || str_contains($lines[0], substr(PACK_VERSION_REFERENCE, 0, 7)))->toBeTrue()
        ->and($lines[0])->toContain('composer update '.PACK_VERSION_NAME)
        ->and($lines[0])->toContain('php artisan boost:update');
    Http::assertNothingSent();
})->with([
    'a branch' => ['dev-develop'],
    'a feature branch' => ['dev-feature/field-learnings'],
])->group('R83', 'AC186');

it('names the version without a reference for a tagged install', function () {
    Http::fake();
    $dir = $this->project('app');
    packVersionInstalled($dir, '1.2.0');

    [, $output] = $this->setupRun($dir, ['--yes' => true]);
    $lines = packVersionLines($output);

    expect($lines)->toHaveCount(1)
        ->and($lines[0])->toContain('1.2.0')
        ->and($lines[0])->not->toContain(PACK_VERSION_REFERENCE)
        ->and($lines[0])->not->toContain(substr(PACK_VERSION_REFERENCE, 0, 7))
        ->and($lines[0])->toContain('composer update '.PACK_VERSION_NAME)
        ->and($lines[0])->toContain('boost:update');
    Http::assertNothingSent();
})->group('R83', 'AC186');

it('names boost:update in the project\'s runner form on the version line', function (string $fixture, bool $ddev, string $form) {
    $dir = $this->project($fixture, ddev: $ddev);
    packVersionInstalled($dir, 'dev-develop');

    [, $output] = $this->setupRun($dir, ['--check' => true]);
    $lines = packVersionLines($output);

    expect($lines)->toHaveCount(1)
        ->and(preg_match($form, $lines[0]))->toBe(1);
})->with([
    'host app' => ['app', false, '/\bphp artisan boost:update\b/'],
    'ddev app' => ['app', true, '/\bddev artisan boost:update\b/'],
    'host package' => ['package', false, '/\benv APP_DEBUG=true php vendor\/bin\/testbench boost:update\b/'],
    'ddev package' => ['package', true, '/\bddev exec (env )?((APP_DEBUG=true|APP_ENV=local) )*php vendor\/bin\/testbench boost:update\b/'],
])->group('R83', 'AC186');
