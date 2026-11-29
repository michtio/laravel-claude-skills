<?php

declare(strict_types=1);

/**
 * The path-repository advisory fires only for a path the CI checkout cannot hold: a url with a leading `..` segment
 * (a sibling checkout) or an absolute path. A path url inside the repository (`packages/foo`, `./modules/x`,
 * `packages/*`) is checked out with it, so CI resolves it and the setup says nothing. Requirement R29 (AC39).
 * Contract: tests/S12e/CONTRACT.md, section 3.
 *
 * Pinned: with `laravel.ci` true, no output line matching `path repositor` for an inside url; for each outside url
 * one such line names the url and docs/profile.md (the AC36 shape); the run exits 0 either way. Each inside row is
 * paired in the dataset with an outside row that must still be named.
 */

/**
 * Write composer.json `repositories` as given.
 *
 * @param list<array<string, mixed>> $repositories
 */
function pathInsideRepositories(string $dir, array $repositories): void
{
    $composer = json_decode((string) file_get_contents($dir.'/composer.json'), true);
    $composer['repositories'] = $repositories;
    file_put_contents($dir.'/composer.json', json_encode($composer, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");
}

/**
 * The output lines that mention a path repository.
 *
 * @return list<string>
 */
function pathInsideLines(string $output): array
{
    return array_values(array_filter(
        preg_split('/\R/', $output) ?: [],
        static fn (string $line): bool => preg_match('/path repositor/i', $line) === 1,
    ));
}

it('names a path repository only when its url leaves the checkout', function (string $url, bool $named) {
    $dir = $this->project('package');
    pathInsideRepositories($dir, [['type' => 'path', 'url' => $url, 'options' => ['symlink' => true]]]);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);
    $lines = pathInsideLines($output);

    if ($named) {
        $matching = array_filter($lines, static fn (string $line): bool => str_contains($line, $url) && str_contains($line, 'docs/profile.md'));

        expect($matching)->not->toBeEmpty('no line names the path repository '.$url.' and docs/profile.md');
    } else {
        expect($lines)->toBe([]);
    }

    expect($code)->toBe(0);
})->with([
    'inside: packages/foo' => ['packages/foo', false],
    'inside: ./modules/x' => ['./modules/x', false],
    'inside: packages/*' => ['packages/*', false],
    'outside: ../sibling-package' => ['../sibling-package', true],
    'outside: absolute' => ['/opt/shared/sibling-package', true],
])->group('R29', 'AC39');

it('names only the outside path repository when inside and outside ones are mixed', function () {
    $dir = $this->project('app');
    pathInsideRepositories($dir, [
        ['type' => 'path', 'url' => 'packages/*'],
        ['type' => 'path', 'url' => '../sibling-package'],
        ['type' => 'path', 'url' => './modules/x'],
    ]);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);
    $lines = pathInsideLines($output);

    expect($lines)->toHaveCount(1)
        ->and($lines[0])->toContain('../sibling-package')
        ->and($code)->toBe(0);
})->group('R29', 'AC39');
