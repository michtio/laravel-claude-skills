<?php

declare(strict_types=1);

/**
 * The edges of the setup's front-end wiring: which lockfile the workflow installs from, Playwright's browser in CI,
 * a package.json with a byte order mark, CRLF line endings, invalid JSON or a `scripts` that is not an object, and the
 * spellings of the `npm run test` step.
 *
 * Requirement R92, criterion AC197.
 */

use Michtio\LaravelClaudeSkills\Setup\Advisories;
use Michtio\LaravelClaudeSkills\Setup\JsonFile;
use Michtio\LaravelClaudeSkills\Setup\Planners\ComposerScriptPlanner;
use Michtio\LaravelClaudeSkills\Setup\Project;
use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;
use Michtio\LaravelClaudeSkills\Tests\Support\FrontEndProject;

/**
 * The lines of the plan output (the `--check` run) that name the given text.
 *
 * @return list<string>
 */
function frontEndAdvisoryLines(string $output, string $needle): array
{
    return array_values(array_filter(explode("\n", $output), static fn (string $line): bool => str_contains($line, $needle)));
}

it('adds no Node steps to the workflow of a project locked by pnpm or Yarn alone, and says why', function (string $lockfile) {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    file_put_contents($dir.'/'.$lockfile, "lockfileVersion: 9\n");
    $this->writeProfile($dir, FrontEndProject::CI_PROFILE);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);
    $steps = FrontEndProject::workflowSteps($dir, ProfileTestCase::WORKFLOW);
    $runs = array_map(static fn (array $step): string => trim((string) ($step['run'] ?? '')), $steps);

    expect($code)->toBe(0)
        ->and(FrontEndProject::nodeStep($steps))->toBeNull()
        ->and($runs)->not->toContain('npm ci')
        ->and(FrontEndProject::steps($dir))->toContain(FrontEndProject::STEP)
        ->and(frontEndAdvisoryLines($output, $lockfile))->not->toBe([])
        ->and($output)->toContain('package-lock.json');
})->with(['pnpm-lock.yaml', 'yarn.lock'])->group('R92', 'AC197');

it('still installs with npm ci when package-lock.json sits beside another package manager lockfile', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    file_put_contents($dir.'/package-lock.json', "{}\n");
    file_put_contents($dir.'/yarn.lock', "\n");
    $this->writeProfile($dir, FrontEndProject::CI_PROFILE);

    [, $output] = $this->setupRun($dir, ['--yes' => true]);
    $steps = FrontEndProject::workflowSteps($dir, ProfileTestCase::WORKFLOW);

    expect(FrontEndProject::nodeStep($steps))->not->toBeNull()
        ->and($output)->not->toContain('needs package-lock.json');
})->group('R92', 'AC197');

it('warns that npm ci needs a lockfile when the project has none, and keeps the Node steps', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    $project = Project::detect($dir);

    expect(Advisories::lines($project, true))->toContain(Advisories::frontEndWithoutLockfile($project))
        ->and(Advisories::frontEndWithoutLockfile($project))->toContain('no package-lock.json')->toContain('npm install')
        ->and(Advisories::lines($project, false))->not->toContain(Advisories::frontEndWithoutLockfile($project));

    file_put_contents($dir.'/package-lock.json', "{}\n");

    expect(Advisories::frontEndWithoutLockfile(Project::detect($dir)))->toBeNull();
})->group('R92', 'AC197');

it('installs Playwright Chromium after npm ci and before the gate step when package.json lists Playwright', function (string $package, string $block) {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    $own = json_decode((string) file_get_contents($dir.'/package.json'), true);
    $own[$block][$package] = '^1.0.0';
    file_put_contents($dir.'/package.json', json_encode($own, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");
    file_put_contents($dir.'/package-lock.json', "{}\n");
    $this->writeProfile($dir, FrontEndProject::CI_PROFILE);

    $this->setupRun($dir, ['--yes' => true]);

    $runs = array_map(static fn (array $step): string => trim((string) ($step['run'] ?? '')), FrontEndProject::workflowSteps($dir, ProfileTestCase::WORKFLOW));
    $install = array_search('npx playwright install --with-deps chromium', $runs, true);

    expect($install)->not->toBeFalse()
        ->and(array_keys($runs, 'npx playwright install --with-deps chromium', true))->toHaveCount(1)
        ->and(array_search('npm ci', $runs, true))->toBeLessThan($install)
        ->and($install)->toBeLessThan(array_search('composer test', $runs, true));
})->with([
    'playwright in devDependencies' => ['playwright', 'devDependencies'],
    '@playwright/test in devDependencies' => ['@playwright/test', 'devDependencies'],
    '@vitest/browser-playwright in devDependencies' => ['@vitest/browser-playwright', 'devDependencies'],
    'playwright in dependencies' => ['playwright', 'dependencies'],
])->group('R92', 'AC197');

it('installs no browser in CI when package.json lists no Playwright package', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    file_put_contents($dir.'/package-lock.json', "{}\n");
    $this->writeProfile($dir, FrontEndProject::CI_PROFILE);

    $this->setupRun($dir, ['--yes' => true]);

    expect((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW))->not->toContain('playwright');
})->group('R92', 'AC197');

it('keeps the CRLF line endings of a package.json it adds the test script to', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    file_put_contents($dir.'/package.json', "{\r\n  \"devDependencies\": {\r\n    \"vitest\": \"^4.0.0\"\r\n  }\r\n}\r\n");

    $this->setupRun($dir, ['--yes' => true]);

    expect(file_get_contents($dir.'/package.json'))->toBe("{\r\n  \"devDependencies\": {\r\n    \"vitest\": \"^4.0.0\"\r\n  },\r\n  \"scripts\": {\r\n    \"test\": \"vitest run\"\r\n  }\r\n}\r\n");
})->group('R92', 'AC197');

it('keeps LF line endings for a file with none, and CRLF through every JSON file the setup rewrites', function () {
    $encoded = JsonFile::encode((object) ['a' => (object) ['b' => 1]], "{\r\n    \"a\": 1\r\n}\r\n");

    expect($encoded)->toBe("{\r\n    \"a\": {\r\n        \"b\": 1\r\n    }\r\n}\r\n")
        ->and(JsonFile::encode((object) ['a' => 1], "{\n    \"a\": 2\n}\n"))->toBe("{\n    \"a\": 1\n}\n");
})->group('R92', 'AC197');

it('reads a package.json that starts with a byte order mark, and keeps the mark when it adds the test script', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    $bom = "\xEF\xBB\xBF";
    file_put_contents($dir.'/package.json', $bom."{\n    \"devDependencies\": {\n        \"vitest\": \"^4.0.0\"\n    }\n}\n");

    expect(Project::detect($dir)->usesVitest())->toBeTrue();

    $this->setupRun($dir, ['--yes' => true]);
    $written = (string) file_get_contents($dir.'/package.json');

    expect($written)->toStartWith($bom.'{')
        ->and(substr_count($written, $bom))->toBe(1)
        ->and(json_decode(substr($written, 3), true)['scripts'])->toBe(['test' => 'vitest run'])
        ->and(FrontEndProject::steps($dir))->toContain(FrontEndProject::STEP);
})->group('R92', 'AC197');

it('names an unparseable package.json as unreadable, adds nothing and writes nothing to it', function (string $content) {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'resources-js');
    file_put_contents($dir.'/package.json', $content);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);
    $line = Advisories::frontEndWithoutTests(Project::detect($dir));

    expect($code)->toBe(0)
        ->and($line)->toContain('unreadable')->not->toContain('has no `test` script')
        ->and($output)->toContain('unreadable')
        ->and(file_get_contents($dir.'/package.json'))->toBe($content)
        ->and(FrontEndProject::steps($dir))->toBe(FrontEndProject::SETUP_STEPS);
})->with([
    'invalid JSON' => ['{ "scripts": { "test": '],
    'a list' => ['["vitest"]'],
])->group('R92', 'AC197');

it('adds no npm run test step when Vitest is listed and scripts is not an object, and reports it', function (string $scripts) {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    $content = '{"scripts": '.$scripts.', "devDependencies": {"vitest": "^4.0.0"}}'."\n";
    file_put_contents($dir.'/package.json', $content);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and(Project::detect($dir)->runsFrontEndTests())->toBeFalse()
        ->and(FrontEndProject::steps($dir))->toBe(FrontEndProject::SETUP_STEPS)
        ->and(file_get_contents($dir.'/package.json'))->toBe($content)
        ->and(frontEndAdvisoryLines($output, '`scripts` is not an object'))->not->toBe([]);
})->with([
    'a string' => ['"none"'],
    'a list' => ['["vitest run"]'],
    'a number' => ['3'],
])->group('R92', 'AC197');

it('still adds the test script when Vitest is listed and scripts is absent, null or empty', function (string $scripts) {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    file_put_contents($dir.'/package.json', '{'.$scripts.'"devDependencies": {"vitest": "^4.0.0"}}'."\n");

    $this->setupRun($dir, ['--yes' => true]);

    expect(Project::detect($dir)->runsFrontEndTests())->toBeTrue()
        ->and(FrontEndProject::steps($dir))->toContain(FrontEndProject::STEP);
})->with([
    'absent' => [''],
    'null' => ['"scripts": null,'],
    'an empty object' => ['"scripts": {},'],
])->group('R92', 'AC197');

it('reads the npm test spellings as the npm run test step', function (string $own) {
    expect(ComposerScriptPlanner::identity($own))->toBe('npm run test')
        ->and(ComposerScriptPlanner::merge([$own], ['npm run test']))->toBe([$own]);
})->with([
    'npm run --silent test' => ['npm run --silent test'],
    'npm --silent run test' => ['npm --silent run test'],
    'npm run test --silent' => ['npm run test --silent'],
    'npm run-script test' => ['npm run-script test'],
    'npm t' => ['npm t'],
    'npm tst' => ['npm tst'],
    'npm test' => ['npm test'],
    'npm test -- --coverage' => ['npm test -- --coverage'],
    'npm run test -- --reporter=dot' => ['npm run test -- --reporter=dot'],
])->group('R92', 'AC197');

it('keeps other npm scripts apart from the npm run test step, flags or not', function (string $own, string $identity) {
    expect(ComposerScriptPlanner::identity($own))->toBe($identity)
        ->and(ComposerScriptPlanner::merge([$own], ['npm run test']))->toContain('npm run test')->toContain($own);
})->with([
    'npm run --silent lint' => ['npm run --silent lint', 'npm run lint'],
    'npm run test:unit' => ['npm run test:unit', 'npm run test:unit'],
    'npm run lint -- test' => ['npm run lint -- test', 'npm run lint'],
    'npm install' => ['npm install', 'npm'],
])->group('R92', 'AC197');
