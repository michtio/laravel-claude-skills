<?php

declare(strict_types=1);

/**
 * Release lines for packages: a package works on `develop` and releases from `v<major>`, so the CI workflow of a
 * package pushes on `develop` and `v<major>` by default, while an application keeps `develop`, `uat` and
 * `production`.
 *
 * Requirement R44 (AC71 to AC76). Gaps row 397; owner ruling 2026-11-29 (decisions log): only applications and
 * websites, which get deployed, go through uat and production; packages, plugins and everything installed through a
 * package manager use `develop` into `v1`, `develop-v2` into `v2`, `develop-v3` into `v3`.
 * Contract: tests/S12j/CONTRACT.md, section 3.
 *
 * A package is a project the setup already treats as a Testbench package (orchestra/testbench required and a
 * workbench/ directory), or one whose composer.json `type` is set to anything but `project`. The major comes from
 * composer.json `version`, else from the highest version tag (`v2.1.0` or `2.1.0`, pre-releases included), else 1.
 * The profile's `laravel.branches` still replaces the default, for a package as for an application.
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;
use Symfony\Component\Process\Process;
use Symfony\Component\Yaml\Yaml;

/**
 * The push branches of the workflow the setup wrote in a project.
 *
 * @return list<string>
 */
function releaseLinesPushed(string $dir): array
{
    $workflow = Yaml::parse((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW));
    $on = $workflow['on'] ?? $workflow[true];

    return $on['push']['branches'];
}

/**
 * Run git in a project and fail the test when it fails.
 *
 * @param list<string> $arguments
 */
function releaseLinesGit(string $dir, array $arguments): void
{
    (new Process(['git', '-C', $dir, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.com', '-c', 'commit.gpgsign=false', '-c', 'tag.gpgsign=false', ...$arguments]))->mustRun();
}

/**
 * Make the project a git repository with one commit per tag group; each group's tags point at its commit.
 *
 * @param list<list<string>> $commits
 */
function releaseLinesTagged(string $dir, array $commits): void
{
    releaseLinesGit($dir, ['init', '-q', '-b', 'develop']);

    foreach ($commits as $index => $tags) {
        releaseLinesGit($dir, ['commit', '-q', '--allow-empty', '-m', 'fixture commit '.$index]);

        foreach ($tags as $tag) {
            releaseLinesGit($dir, ['tag', $tag]);
        }
    }
}

/**
 * Change the project's composer.json.
 *
 * @param callable(array<string, mixed>): array<string, mixed> $change
 */
function releaseLinesComposer(string $dir, callable $change): void
{
    $composer = json_decode((string) file_get_contents($dir.'/composer.json'), true);
    file_put_contents($dir.'/composer.json', json_encode($change($composer), JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");
}

/**
 * Remove a directory tree.
 */
function releaseLinesRemoveTree(string $path): void
{
    if (! is_dir($path)) {
        return;
    }

    $items = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($path, FilesystemIterator::SKIP_DOTS), RecursiveIteratorIterator::CHILD_FIRST);

    foreach ($items as $item) {
        $item->isDir() ? rmdir($item->getPathname()) : unlink($item->getPathname());
    }

    rmdir($path);
}

it('pushes a package on develop and v1 by default, prints that default and stays unchanged on a rerun', function (bool $ddev) {
    $dir = $this->project('package', ddev: $ddev);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect(releaseLinesPushed($dir))->toBe(['develop', 'v1'])
        ->and($code)->toBe(0)
        ->and($output)->toContain('branches: develop, v1 (default)');

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain('No changes')
        ->and($code)->toBe(0);
})->with([
    'host package' => [false],
    'ddev package' => [true],
])->group('R44', 'AC71');

it('takes the release line from the major of composer.json version, before any tag', function (string $version, array $tags, array $expected) {
    $dir = $this->project('package');
    releaseLinesComposer($dir, static fn (array $composer): array => ['version' => $version] + $composer);
    if ($tags !== []) {
        releaseLinesTagged($dir, [$tags]);
    }
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect(releaseLinesPushed($dir))->toBe($expected)
        ->and($code)->toBe(0);
})->with([
    'a 2.x version' => ['2.3.0', [], ['develop', 'v2']],
    'a 1.x pre-release' => ['1.0.0-beta.2', [], ['develop', 'v1']],
    'a two-digit major' => ['10.0.0', [], ['develop', 'v10']],
    'the version beats a tag of another major' => ['3.0.0', ['v2.0.0'], ['develop', 'v3']],
])->group('R44', 'AC72');

it('takes the release line from the highest version tag when composer.json has no version', function (array $commits, array $expected) {
    $dir = $this->project('package');
    releaseLinesTagged($dir, $commits);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect(releaseLinesPushed($dir))->toBe($expected)
        ->and($code)->toBe(0);
})->with([
    'a newer major tagged later' => [[['v1.4.0'], ['v2.0.0']], ['develop', 'v2']],
    'version order, not text order' => [[['v9.1.0', 'v10.0.0']], ['develop', 'v10']],
    'a tag without the v prefix' => [[['3.2.0']], ['develop', 'v3']],
    'a pre-release tag' => [[['v3.0.0-beta.1']], ['develop', 'v3']],
    'only a tag that is not a version' => [[['nightly']], ['develop', 'v1']],
])->group('R44', 'AC73');

it('treats every composer type but project as a package and keeps develop, uat and production for an app', function (string $fixture, string $type, array $expected) {
    $dir = $this->project($fixture);
    if ($fixture === 'package') {
        releaseLinesComposer($dir, static function (array $composer): array {
            unset($composer['require-dev']['orchestra/testbench']);

            return $composer;
        });
        releaseLinesRemoveTree($dir.'/workbench');
    }
    releaseLinesComposer($dir, static fn (array $composer): array => ['type' => $type] + $composer);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect(releaseLinesPushed($dir))->toBe($expected)
        ->and($code)->toBe(0);
})->with([
    'a library without Testbench' => ['package', 'library', ['develop', 'v1']],
    'a custom package type without Testbench' => ['package', 'symfony-bundle', ['develop', 'v1']],
    'an app (type project)' => ['app', 'project', ['develop', 'uat', 'production']],
])->group('R44', 'AC74');

it('accepts the work lines, release lines and environment branches, and still refuses main and master in any case', function () {
    $branches = ['develop', 'develop-v2', 'v2', 'staging', 'uat', 'production'];
    $dir = $this->project('package');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'branches' => $branches]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and($output)->not->toContain('Invalid profile')
        ->and(releaseLinesPushed($dir))->toBe($branches);

    foreach ([['develop', 'v1', 'main'], ['develop', 'v1', 'Master']] as $refused) {
        $other = $this->project('package');
        $this->writeProfile($other, ['version' => 1, 'laravel' => ['ci' => true, 'branches' => $refused]]);

        [$code, $output] = $this->setupRun($other, ['--yes' => true]);

        expect($code)->toBe(1)
            ->and($output)->toContain('Invalid profile .ai/skills-profile.json: laravel.branches.2')
            ->and(file_exists($other.'/'.ProfileTestCase::WORKFLOW))->toBeFalse();
    }
})->group('R44', 'AC75');

it('pushes a package on the branches its profile lists instead of the default', function () {
    $dir = $this->project('package');
    releaseLinesComposer($dir, static fn (array $composer): array => ['version' => '1.4.0'] + $composer);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'branches' => ['develop-v2', 'v2']]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect(releaseLinesPushed($dir))->toBe(['develop-v2', 'v2'])
        ->and($code)->toBe(0)
        ->and($output)->toContain('branches: develop-v2, v2 (profile)');
})->group('R44', 'AC76');
