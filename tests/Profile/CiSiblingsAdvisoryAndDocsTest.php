<?php

declare(strict_types=1);

/**
 * A sibling that `laravel.ci_siblings` lists is cloned by the workflow, so the path-repository advisory stops naming
 * it; a path repository the key does not list is still named. docs/profile.md documents the key in the options table
 * and in the CI workflow section. R127, AC235 (Pest groups). Contract: tests/S12z/CONTRACT.md.
 *
 * Pinned: with `laravel.ci` true, an output line that says `path repositor...` and holds `../sibling-package` is gone
 * when that path is listed in `ci_siblings`, and the line for `../other-sibling` is still there with docs/profile.md.
 * The wording around those words is the builder's. Docs: the options table has a `ci_siblings` row that names the
 * four fields; the `## CI workflow` section has a line with `ci_siblings` and `clone`.
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;

/**
 * Write the project's composer.json path repositories.
 *
 * @param list<string> $urls
 */
function ciSiblingsAdvisoryPathRepositories(string $dir, array $urls): void
{
    $composer = json_decode((string) file_get_contents($dir.'/composer.json'), true);
    $composer['repositories'] = array_map(
        static fn (string $url): array => ['type' => 'path', 'url' => $url, 'options' => ['symlink' => true]],
        $urls,
    );
    file_put_contents($dir.'/composer.json', json_encode($composer, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");
}

/**
 * The output lines that mention a path repository and hold $needle.
 *
 * @return list<string>
 */
function ciSiblingsAdvisoryLines(string $output, string $needle): array
{
    return array_values(array_filter(
        preg_split('/\R/', $output) ?: [],
        static fn (string $line): bool => preg_match('/path repositor/i', $line) === 1 && str_contains($line, $needle),
    ));
}

/**
 * The text of docs/profile.md.
 */
function ciSiblingsAdvisoryDocs(): string
{
    return (string) file_get_contents(__DIR__.'/../../docs/profile.md');
}

it('stops naming a listed sibling in the path repository advisory and still names an unlisted one', function (string $fixture) {
    $dir = $this->project($fixture);
    ciSiblingsAdvisoryPathRepositories($dir, ['../sibling-package', '../other-sibling']);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => [
        'ci' => true,
        'ci_siblings' => [['repository' => 'example/sibling-package', 'path' => '../sibling-package']],
    ]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect(ciSiblingsAdvisoryLines($output, '../sibling-package'))->toBe([])
        ->and(ciSiblingsAdvisoryLines($output, '../other-sibling'))->not->toBeEmpty('no path repository line names ../other-sibling')
        ->and($output)->not->toContain('Ignoring unknown profile key: laravel.ci_siblings')
        ->and($code)->toBe(0);

    foreach (ciSiblingsAdvisoryLines($output, '../other-sibling') as $line) {
        expect($line)->toContain('docs/profile.md');
    }
})->with([
    'an app' => ['app'],
    'a package' => ['package'],
])->group('R127', 'AC235');

it('names a path repository that no ci_siblings entry lists, one entry per path', function () {
    $dir = $this->project('app');
    ciSiblingsAdvisoryPathRepositories($dir, ['../sibling-package', '../other-sibling']);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => [
        'ci' => true,
        'ci_siblings' => [
            ['repository' => 'example/sibling-package', 'path' => '../sibling-package'],
            ['repository' => 'example/other-sibling', 'path' => '../other-sibling'],
        ],
    ]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect(ciSiblingsAdvisoryLines($output, '../sibling-package'))->toBe([])
        ->and(ciSiblingsAdvisoryLines($output, '../other-sibling'))->toBe([])
        ->and($code)->toBe(0);
})->group('R127', 'AC235');

it('documents ci_siblings in the options table of docs/profile.md', function () {
    $rows = array_values(array_filter(
        preg_split('/\R/', ciSiblingsAdvisoryDocs()) ?: [],
        static fn (string $line): bool => str_starts_with($line, '| `ci_siblings`'),
    ));

    expect($rows)->toHaveCount(1, 'the options table has no row for ci_siblings');

    foreach (['repository', 'path', 'ref', 'token_secret'] as $field) {
        expect($rows[0])->toContain('`'.$field.'`');
    }
})->group('R127', 'AC235');

it('documents ci_siblings in the CI workflow section of docs/profile.md', function () {
    preg_match('/^## CI workflow\n(.*?)(?=^## |\z)/ms', ciSiblingsAdvisoryDocs(), $match);
    $lines = array_values(array_filter(
        preg_split('/\R/', $match[1] ?? '') ?: [],
        static fn (string $line): bool => str_contains($line, 'ci_siblings') && stripos($line, 'clone') !== false,
    ));

    expect($match[1] ?? '')->not->toBe('')
        ->and($lines)->not->toBeEmpty('the CI workflow section has no line that names ci_siblings and the clone');
})->group('R127', 'AC235');
