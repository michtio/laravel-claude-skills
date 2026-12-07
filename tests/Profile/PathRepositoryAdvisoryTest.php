<?php

declare(strict_types=1);

/**
 * A dependency installed from a sibling checkout through a Composer path repository (`"type": "path"`, a relative
 * url such as `../sibling-package`, usually `"symlink": true`): the setup-owned CI workflow checks out only this
 * repository, so `composer install` there cannot resolve the sibling, and `laravel.ci_composer_auth` does not help.
 * The setup says so instead of writing a workflow that fails silently. Requirement R29 (AC36). Gaps row 350.
 * Contract: tests/S12e/CONTRACT.md, section 3.
 *
 * Pinned: with `laravel.ci` true, one output line names each path repository's url, says `path repository` and
 * points at docs/profile.md, and the run still exits 0 (an advisory, nothing is refused). A VCS repository, or CI off,
 * gets no such line. The wording around those words is the builder's.
 */

/**
 * Add Composer repositories to the project's composer.json.
 *
 * @param list<array<string, mixed>> $repositories
 */
function pathRepositoryAdd(string $dir, array $repositories): void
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
function pathRepositoryLines(string $output): array
{
    return array_values(array_filter(
        preg_split('/\R/', $output) ?: [],
        static fn (string $line): bool => preg_match('/path repositor/i', $line) === 1,
    ));
}

/**
 * A symlinked path repository on a sibling checkout, with the version pinned for feature branches.
 *
 * @return array<string, mixed>
 */
function pathRepositorySibling(string $url): array
{
    return ['type' => 'path', 'url' => $url, 'options' => ['symlink' => true, 'versions' => ['example/sibling-package' => 'dev-develop']]];
}

it('names each path repository the CI workflow cannot resolve, pointing at the docs', function (string $fixture) {
    $dir = $this->project($fixture);
    pathRepositoryAdd($dir, [pathRepositorySibling('../sibling-package'), pathRepositorySibling('../other-sibling')]);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);
    $lines = pathRepositoryLines($output);

    foreach (['../sibling-package', '../other-sibling'] as $url) {
        $matching = array_filter($lines, static fn (string $line): bool => str_contains($line, $url) && str_contains($line, 'docs/profile.md'));

        expect($matching)->not->toBeEmpty('no line names the path repository '.$url.' and docs/profile.md');
    }

    expect($code)->toBe(0);
})->with(['app', 'package'])->group('R29', 'AC36');

it('says nothing about path repositories for a VCS repository', function () {
    $dir = $this->project('package');
    pathRepositoryAdd($dir, [['type' => 'vcs', 'url' => 'https://github.com/example/sibling-package']]);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect(pathRepositoryLines($output))->toBe([])
        ->and($code)->toBe(0);
})->group('R29', 'AC36');

it('says nothing about path repositories when the profile writes no CI workflow', function () {
    $dir = $this->project('package');
    pathRepositoryAdd($dir, [pathRepositorySibling('../sibling-package')]);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => false]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect(pathRepositoryLines($output))->toBe([])
        ->and($code)->toBe(0);
})->group('R29', 'AC36');
