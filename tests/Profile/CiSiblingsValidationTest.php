<?php

declare(strict_types=1);

/**
 * The `laravel.ci_siblings` option is checked like every other option: a bad entry is refused with its field path
 * under `laravel.ci_siblings` and nothing is written, and a valid key is never named as an unknown profile key.
 * R127, AC234 (Pest groups). Contract: tests/S12z/CONTRACT.md.
 *
 * Field paths this file locks (the house form of `laravel.ci_services.1`, `laravel.ci_extensions.0`):
 *   - a value that is not a list: `laravel.ci_siblings`;
 *   - an entry that is not an object, lacks `repository` or `path`, or has an unknown field: `laravel.ci_siblings.<index>`
 *     plus, for the missing and the unknown field, that field's name somewhere in the output;
 *   - a bad value: `laravel.ci_siblings.<index>.<field>` (`repository`, `path`, `token_secret`, `ref`);
 *   - a duplicate path: the path of the second entry, `laravel.ci_siblings.1`.
 *
 * Every anchored value has a trailing-newline row ("value\n"): the profile is read from JSON below any trimming.
 * Not pinned: a path with a shell metacharacter other than space and quote, a lowercase GITHUB_ prefix, a missing
 * field of a valid entry beyond repository and path, an empty list.
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;

/**
 * A valid entry with some fields replaced.
 *
 * @param array<string, mixed> $override
 * @return array<string, mixed>
 */
function ciSiblingsValidationEntry(array $override = []): array
{
    return $override + ['repository' => 'example/sibling-package', 'path' => '../sibling-package'];
}

it('refuses an invalid ci_siblings with its field path and writes nothing', function (mixed $siblings, array $needles) {
    $dir = $this->project('app', ddev: true);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_siblings' => $siblings]]);
    $before = $this->snapshot($dir);

    foreach ([['--check' => true], ['--yes' => true]] as $options) {
        [$code, $output] = $this->setupRun($dir, $options);

        expect($code)->toBe(1)
            ->and($output)->toContain('Invalid profile .ai/skills-profile.json');

        foreach ($needles as $needle) {
            expect($output)->toContain($needle);
        }

        expect($output)->not->toContain('Applied');
        expect($output)->not->toContain('No changes');
        expect($this->snapshot($dir))->toBe($before)
            ->and(file_exists($dir.'/'.ProfileTestCase::WORKFLOW))->toBeFalse()
            ->and(file_exists($dir.'/'.ProfileTestCase::STATE))->toBeFalse();
    }
})->with([
    'a string' => ['sibling-package', ['laravel.ci_siblings']],
    'a number' => [5, ['laravel.ci_siblings']],
    'an object instead of a list' => [['repository' => 'example/sibling-package', 'path' => '../sibling-package'], ['laravel.ci_siblings']],
    'an entry that is a string' => [['example/sibling-package'], ['laravel.ci_siblings.0']],
    'an entry that is a number' => [[5], ['laravel.ci_siblings.0']],
    'an entry that is null' => [[null], ['laravel.ci_siblings.0']],
    'an entry that is a list' => [[['example/sibling-package', '../sibling-package']], ['laravel.ci_siblings.0']],
    'an entry without repository' => [[['path' => '../sibling-package']], ['laravel.ci_siblings.0', 'repository']],
    'an entry without path' => [[['repository' => 'example/sibling-package']], ['laravel.ci_siblings.0', 'path']],
    'an unknown field' => [[ciSiblingsValidationEntry(['branch' => 'develop'])], ['laravel.ci_siblings.0', 'branch']],
    'a second entry with an unknown field' => [[ciSiblingsValidationEntry(), ciSiblingsValidationEntry(['path' => '../other', 'extra' => 1])], ['laravel.ci_siblings.1', 'extra']],
    'a repository without an owner' => [[ciSiblingsValidationEntry(['repository' => 'sibling-package'])], ['laravel.ci_siblings.0.repository']],
    'a repository with two slashes' => [[ciSiblingsValidationEntry(['repository' => 'example/group/sibling-package'])], ['laravel.ci_siblings.0.repository']],
    'a repository that is a url' => [[ciSiblingsValidationEntry(['repository' => 'https://github.com/example/sibling-package'])], ['laravel.ci_siblings.0.repository']],
    'a repository with a space' => [[ciSiblingsValidationEntry(['repository' => 'example/sibling package'])], ['laravel.ci_siblings.0.repository']],
    'a repository with a semicolon' => [[ciSiblingsValidationEntry(['repository' => 'example/sibling;id'])], ['laravel.ci_siblings.0.repository']],
    'an empty repository' => [[ciSiblingsValidationEntry(['repository' => ''])], ['laravel.ci_siblings.0.repository']],
    'a repository that is a number' => [[ciSiblingsValidationEntry(['repository' => 5])], ['laravel.ci_siblings.0.repository']],
    'a repository with a trailing newline' => [[ciSiblingsValidationEntry(['repository' => "example/sibling-package\n"])], ['laravel.ci_siblings.0.repository']],
    'a path that does not start with ../' => [[ciSiblingsValidationEntry(['path' => 'sibling-package'])], ['laravel.ci_siblings.0.path']],
    'a path starting with ./' => [[ciSiblingsValidationEntry(['path' => './sibling-package'])], ['laravel.ci_siblings.0.path']],
    'an absolute path' => [[ciSiblingsValidationEntry(['path' => '/opt/sibling-package'])], ['laravel.ci_siblings.0.path']],
    'a path with a space' => [[ciSiblingsValidationEntry(['path' => '../sibling package'])], ['laravel.ci_siblings.0.path']],
    'a path with a double quote' => [[ciSiblingsValidationEntry(['path' => '../sibling"package'])], ['laravel.ci_siblings.0.path']],
    'a path with a single quote' => [[ciSiblingsValidationEntry(['path' => "../sibling'package"])], ['laravel.ci_siblings.0.path']],
    'a path that is a number' => [[ciSiblingsValidationEntry(['path' => 5])], ['laravel.ci_siblings.0.path']],
    'a path with a trailing newline' => [[ciSiblingsValidationEntry(['path' => "../sibling-package\n"])], ['laravel.ci_siblings.0.path']],
    'the same path twice' => [[ciSiblingsValidationEntry(), ciSiblingsValidationEntry(['repository' => 'example/other-sibling'])], ['laravel.ci_siblings.1']],
    'a token_secret with a space' => [[ciSiblingsValidationEntry(['token_secret' => 'SIBLINGS TOKEN'])], ['laravel.ci_siblings.0.token_secret']],
    'a token_secret with a dash' => [[ciSiblingsValidationEntry(['token_secret' => 'SIBLINGS-TOKEN'])], ['laravel.ci_siblings.0.token_secret']],
    'a token_secret that is an expression' => [[ciSiblingsValidationEntry(['token_secret' => '$(id)'])], ['laravel.ci_siblings.0.token_secret']],
    'a token_secret starting with a digit' => [[ciSiblingsValidationEntry(['token_secret' => '1TOKEN'])], ['laravel.ci_siblings.0.token_secret']],
    'GITHUB_TOKEN' => [[ciSiblingsValidationEntry(['token_secret' => 'GITHUB_TOKEN'])], ['laravel.ci_siblings.0.token_secret']],
    'another GITHUB_ name' => [[ciSiblingsValidationEntry(['token_secret' => 'GITHUB_PAT'])], ['laravel.ci_siblings.0.token_secret']],
    'an empty token_secret' => [[ciSiblingsValidationEntry(['token_secret' => ''])], ['laravel.ci_siblings.0.token_secret']],
    'a token_secret that is a number' => [[ciSiblingsValidationEntry(['token_secret' => 5])], ['laravel.ci_siblings.0.token_secret']],
    'a token_secret with a trailing newline' => [[ciSiblingsValidationEntry(['token_secret' => "SIBLINGS_TOKEN\n"])], ['laravel.ci_siblings.0.token_secret']],
    'a ref with a space' => [[ciSiblingsValidationEntry(['ref' => 'bad ref'])], ['laravel.ci_siblings.0.ref']],
    'a ref with two dots' => [[ciSiblingsValidationEntry(['ref' => 'a..b'])], ['laravel.ci_siblings.0.ref']],
    'a ref that reads as an option' => [[ciSiblingsValidationEntry(['ref' => '-develop'])], ['laravel.ci_siblings.0.ref']],
    'a ref with a colon' => [[ciSiblingsValidationEntry(['ref' => 'a:b'])], ['laravel.ci_siblings.0.ref']],
    'a ref with a tilde' => [[ciSiblingsValidationEntry(['ref' => 'a~1'])], ['laravel.ci_siblings.0.ref']],
    'a ref with a caret' => [[ciSiblingsValidationEntry(['ref' => 'a^b'])], ['laravel.ci_siblings.0.ref']],
    'a ref ending in a slash' => [[ciSiblingsValidationEntry(['ref' => 'feature/'])], ['laravel.ci_siblings.0.ref']],
    'a ref that is an expression' => [[ciSiblingsValidationEntry(['ref' => '$(id)'])], ['laravel.ci_siblings.0.ref']],
    'a ref with a semicolon' => [[ciSiblingsValidationEntry(['ref' => 'develop;id'])], ['laravel.ci_siblings.0.ref']],
    'a ref with a quote' => [[ciSiblingsValidationEntry(['ref' => "develop'"])], ['laravel.ci_siblings.0.ref']],
    'an empty ref' => [[ciSiblingsValidationEntry(['ref' => ''])], ['laravel.ci_siblings.0.ref']],
    'a ref that is a number' => [[ciSiblingsValidationEntry(['ref' => 5])], ['laravel.ci_siblings.0.ref']],
    'a ref with a trailing newline' => [[ciSiblingsValidationEntry(['ref' => "develop\n"])], ['laravel.ci_siblings.0.ref']],
])->group('R127', 'AC234');

it('accepts a valid ci_siblings and never names it as an unknown profile key', function (array $entry) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_siblings' => [$entry]]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($output)->not->toContain('Ignoring unknown profile key: laravel.ci_siblings');
    expect($output)->not->toContain('Invalid profile');
    expect(file_exists($dir.'/'.ProfileTestCase::WORKFLOW))->toBeTrue()
        ->and($code)->toBe(0);
})->with([
    'a repository and a path' => [['repository' => 'example/sibling-package', 'path' => '../sibling-package']],
    'a repository name with a dot, an underscore and a dash' => [['repository' => 'Example-Org/sibling_package.x', 'path' => '../sibling_package.x']],
    'a branch ref' => [['repository' => 'example/sibling-package', 'path' => '../sibling-package', 'ref' => 'develop']],
    'a ref with a slash' => [['repository' => 'example/sibling-package', 'path' => '../sibling-package', 'ref' => 'release/1.0']],
    'a tag ref' => [['repository' => 'example/sibling-package', 'path' => '../sibling-package', 'ref' => 'v1.2.3']],
    'a token_secret' => [['repository' => 'example/sibling-package', 'path' => '../sibling-package', 'token_secret' => 'SIBLINGS_TOKEN']],
    'a token_secret with a digit inside' => [['repository' => 'example/sibling-package', 'path' => '../sibling-package', 'token_secret' => 'PAT_2']],
    'every field' => [['repository' => 'example/sibling-package', 'path' => '../sibling-package', 'ref' => 'develop', 'token_secret' => 'SIBLINGS_TOKEN']],
])->group('R127', 'AC234');

it('accepts two siblings with different paths', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_siblings' => [
        ciSiblingsValidationEntry(),
        ['repository' => 'example/other-sibling', 'path' => '../other-sibling'],
    ]]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($output)->not->toContain('Ignoring unknown profile key: laravel.ci_siblings');
    expect($output)->not->toContain('Invalid profile');
    expect($code)->toBe(0);
})->group('R127', 'AC234');
