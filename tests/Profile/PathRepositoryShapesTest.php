<?php

declare(strict_types=1);

/**
 * The path-repository advisory beyond the gate's list shape: Composer also accepts `repositories` as an object keyed
 * by name, with `"packagist.org": false` disabling a repository, and the advisory is a line, never a failure, so a
 * `--check` run with nothing else to change still exits 0. Requirement R29.
 */

/**
 * Write composer.json `repositories` as given (a list or a keyed object).
 *
 * @param array<int|string, mixed> $repositories
 */
function pathShapesRepositories(string $dir, array $repositories): void
{
    $composer = json_decode((string) file_get_contents($dir.'/composer.json'), true);
    $composer['repositories'] = $repositories;
    file_put_contents($dir.'/composer.json', json_encode($composer, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");
}

/**
 * The output lines that name a path repository.
 *
 * @return list<string>
 */
function pathShapesLines(string $output): array
{
    return array_values(array_filter(
        preg_split('/\R/', $output) ?: [],
        static fn (string $line): bool => preg_match('/path repositor/i', $line) === 1,
    ));
}

it('names a path repository in a keyed repositories object and skips a disabled entry', function () {
    $dir = $this->project('package');
    pathShapesRepositories($dir, [
        'sibling' => ['type' => 'path', 'url' => '../sibling-package'],
        'packagist.org' => false,
        'broken' => ['type' => 'path'],
    ]);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);
    $lines = pathShapesLines($output);

    expect($lines)->toHaveCount(1)
        ->and($lines[0])->toContain('../sibling-package')
        ->toContain('docs/profile.md')
        ->and($code)->toBe(0);
})->group('R29');

it('still prints the path repository line on a --check rerun, which exits 0 with nothing else to change', function () {
    $dir = $this->project('package');
    pathShapesRepositories($dir, [['type' => 'path', 'url' => '../sibling-package']]);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);
    $this->setupRun($dir, ['--yes' => true]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(pathShapesLines($output))->toHaveCount(1)
        ->and($output)->toContain('No changes.')
        ->and($code)->toBe(0);
})->group('R29');
