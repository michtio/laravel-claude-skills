<?php

declare(strict_types=1);

/**
 * Which repositories are applications for the release-line default: a repository is an application when its
 * composer.json `type` is `project` or it has an `artisan` file (a Laravel app skeleton); everything else, a
 * composer.json without `type` included (Composer's default type is `library`), gets release lines.
 *
 * Requirement R44 (AC81). Gaps row 397; orchestrator ruling 2026-11-29 on the S12j gate's open question 1 (decisions
 * log), overruling the gate's default that a missing `type` stays an application.
 * Contract: tests/S12j/CONTRACT.md, section 9.
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;
use Symfony\Component\Yaml\Yaml;

/**
 * The push branches of the workflow the setup wrote in a project.
 *
 * @return list<string>
 */
function appDetectionPushed(string $dir): array
{
    $workflow = Yaml::parse((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW));
    $on = $workflow['on'] ?? $workflow[true];

    return $on['push']['branches'];
}

/**
 * Rewrite the project's composer.json: drop Testbench, then set `type` (null removes the key).
 */
function appDetectionComposer(string $dir, ?string $type): void
{
    $composer = json_decode((string) file_get_contents($dir.'/composer.json'), true);
    unset($composer['require-dev']['orchestra/testbench'], $composer['type']);

    if ($type !== null) {
        $composer = ['type' => $type] + $composer;
    }

    file_put_contents($dir.'/composer.json', json_encode($composer, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");
}

/**
 * Remove a directory tree.
 */
function appDetectionRemoveTree(string $path): void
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

it('gives release lines to every repository that is not a project and has no artisan file', function (string $fixture, ?string $type, array $expected) {
    $dir = $this->project($fixture);
    appDetectionRemoveTree($dir.'/workbench');
    appDetectionComposer($dir, $type);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect(appDetectionPushed($dir))->toBe($expected)
        ->and($code)->toBe(0);
})->with([
    'no type, no artisan' => ['package', null, ['develop', 'v1']],
    'type laravel-package, no artisan' => ['package', 'laravel-package', ['develop', 'v1']],
    'type project, no artisan' => ['package', 'project', ['develop', 'uat', 'production']],
    'no type, an artisan file' => ['app', null, ['develop', 'uat', 'production']],
])->group('R44', 'AC81');
