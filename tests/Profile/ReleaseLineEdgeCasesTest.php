<?php

declare(strict_types=1);

/**
 * Release-line rulings beyond the gate: a Testbench package (orchestra/testbench and workbench/) is a package even
 * when its composer.json `type` is `project`, and a 0.x major, from composer.json `version` or from the highest tag,
 * gives the release line `v1`.
 *
 * Requirement R44; decisions log 2026-11-29 rulings (2) and (3).
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;
use Symfony\Component\Process\Process;
use Symfony\Component\Yaml\Yaml;

/**
 * The push branches of the workflow the setup wrote in a project.
 *
 * @return list<string>
 */
function releaseLineEdgePushed(string $dir): array
{
    $workflow = Yaml::parse((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW));
    $on = $workflow['on'] ?? $workflow[true];

    return $on['push']['branches'];
}

/**
 * Merge keys into the project's composer.json.
 *
 * @param array<string, mixed> $keys
 */
function releaseLineEdgeComposer(string $dir, array $keys): void
{
    $composer = json_decode((string) file_get_contents($dir.'/composer.json'), true);
    file_put_contents($dir.'/composer.json', json_encode($keys + $composer, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");
}

/**
 * Make the project a git repository with one empty commit carrying the given tags.
 *
 * @param list<string> $tags
 */
function releaseLineEdgeTagged(string $dir, array $tags): void
{
    $git = ['git', '-C', $dir, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.com', '-c', 'commit.gpgsign=false', '-c', 'tag.gpgsign=false'];
    (new Process([...$git, 'init', '-q', '-b', 'develop']))->mustRun();
    (new Process([...$git, 'commit', '-q', '--allow-empty', '-m', 'fixture commit']))->mustRun();

    foreach ($tags as $tag) {
        (new Process([...$git, 'tag', $tag]))->mustRun();
    }
}

it('gives a Testbench package release lines even when its composer type is project', function () {
    $dir = $this->project('package');
    releaseLineEdgeComposer($dir, ['type' => 'project']);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect(releaseLineEdgePushed($dir))->toBe(['develop', 'v1'])
        ->and($code)->toBe(0);
})->group('R44');

it('maps a 0.x major to the release line v1', function (array $composer, array $tags) {
    $dir = $this->project('package');
    releaseLineEdgeComposer($dir, $composer);
    if ($tags !== []) {
        releaseLineEdgeTagged($dir, $tags);
    }
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect(releaseLineEdgePushed($dir))->toBe(['develop', 'v1'])
        ->and($output)->toContain('branches: develop, v1 (default)')
        ->and($code)->toBe(0);
})->with([
    'a 0.x composer version' => [['version' => '0.4.2'], []],
    'only 0.x tags' => [[], ['v0.1.0', 'v0.9.3']],
])->group('R44');

it('ignores a calendar version or tag whose major is above 999', function (array $composer, array $tags, array $expected) {
    $dir = $this->project('package');
    releaseLineEdgeComposer($dir, $composer);
    if ($tags !== []) {
        releaseLineEdgeTagged($dir, $tags);
    }
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect(releaseLineEdgePushed($dir))->toBe($expected)
        ->and($code)->toBe(0);
})->with([
    'a calendar tag beside a release tag' => [[], ['v2.0.0', 'v2024.11.0'], ['develop', 'v2']],
    'only a calendar tag' => [[], ['2024.11.0'], ['develop', 'v1']],
    'a calendar composer version falls back to the tags' => [['version' => '2024.11.0'], ['v3.1.0'], ['develop', 'v3']],
])->group('R44');
