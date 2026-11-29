<?php

declare(strict_types=1);

/**
 * The edges of "inside the checkout" for the path-repository advisory beyond the gate's rows: a url that climbs
 * above the root after a `./` or a subfolder, and the prefixes Composer's Platform::expandPath turns into another
 * directory (`~/`, `$VAR`, `%VAR%`), are outside and named; a url that climbs back into a subfolder stays inside
 * and is not named. Backslashes separate segments, as in Composer's Filesystem::normalizePath. Requirement R29 (AC39).
 */

use Michtio\LaravelClaudeSkills\Setup\Advisories;
use Michtio\LaravelClaudeSkills\Setup\Kind;
use Michtio\LaravelClaudeSkills\Setup\Project;
use Michtio\LaravelClaudeSkills\Setup\Runner;

it('names a path repository url by whether it resolves outside the checkout', function (string $url, bool $named) {
    $dir = $this->project('app');
    $composer = json_decode((string) file_get_contents($dir.'/composer.json'), true);
    $composer['repositories'] = [['type' => 'path', 'url' => $url]];
    file_put_contents($dir.'/composer.json', json_encode($composer, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");

    $lines = Advisories::pathRepositories(new Project($dir, Kind::App, Runner::Host));

    if ($named) {
        expect($lines)->toHaveCount(1)
            ->and($lines[0])->toContain($url);
    } else {
        expect($lines)->toBe([]);
    }
})->with([
    'dot then parent' => ['./../sibling-package', true],
    'subfolder then two parents' => ['packages/../../sibling-package', true],
    'home prefix' => ['~/shared/sibling-package', true],
    'dollar variable' => ['$HOME/sibling-package', true],
    'percent variable' => ['%APPDATA%/sibling-package', true],
    'drive letter' => ['C:\\shared\\sibling-package', true],
    'unc share' => ['\\\\server\\share\\sibling-package', true],
    'backslash parents' => ['packages\\..\\..\\sibling-package', true],
    'parent back into a subfolder' => ['packages/../modules/x', false],
    'backslash subfolder' => ['modules\\x', false],
])->group('R29', 'AC39');
