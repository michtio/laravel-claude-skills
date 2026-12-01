<?php

declare(strict_types=1);

/**
 * The setup's front-end detection and the files it adds beyond the gate steps of tests/Profile/FrontEndGateWiringTest.php.
 *
 * Requirement R92, criterion AC197: a `package.json` with Vitest and no `test` script gets `"test": "vitest run"` added
 * (a merge: nothing of the file's is replaced); a front end whose `npm run test` has nothing to run is reported; the
 * workflow's Node step reads the version the project names (`.nvmrc`, then `engines` of `package.json`, else the
 * latest LTS) and installs the dependencies with `npm ci` before the gate step; an npm step is told apart by its script.
 */

use Michtio\LaravelClaudeSkills\Setup\Advisories;
use Michtio\LaravelClaudeSkills\Setup\Planners\ComposerScriptPlanner;
use Michtio\LaravelClaudeSkills\Setup\Project;
use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;
use Michtio\LaravelClaudeSkills\Tests\Support\FrontEndProject;

it('detects a front end by Vitest in package.json or a resources/js directory', function (string $kind, bool $expected) {
    $dir = $this->project('app');
    FrontEndProject::install($dir, $kind);

    expect(Project::detect($dir)->hasFrontEnd())->toBe($expected);
})->with([
    'Vitest in devDependencies' => ['vitest-dev', true],
    'Vitest in dependencies' => ['vitest-prod', true],
    'only resources/js' => ['resources-js', true],
    'a bundler without Vitest' => ['bundler-only', false],
    'nothing' => ['none', false],
])->group('R92', 'AC197');

it('does not detect a front end in a package.json that is not an object or lists no dependency block', function (string $content) {
    $dir = $this->project('app');
    file_put_contents($dir.'/package.json', $content);

    expect(Project::detect($dir)->hasFrontEnd())->toBeFalse();
})->with([
    'invalid JSON' => ['{ not json'],
    'a list' => ['["vitest"]'],
    'Vitest as a script name only' => ['{"scripts": {"vitest": "vitest run"}}'],
    'Vitest in peerDependencies' => ['{"peerDependencies": {"vitest": "^4.0.0"}}'],
])->group('R92', 'AC197');

it('tells an npm step from another by its script, not by the tool', function () {
    $own = ['pest', 'npm run lint'];

    expect(ComposerScriptPlanner::merge($own, ['pest', 'npm run test']))->toBe(['pest', 'npm run test', 'npm run lint'])
        ->and(ComposerScriptPlanner::merge(['npm run test'], ['npm run test']))->toBe(['npm run test'])
        ->and(ComposerScriptPlanner::merge(['npm test'], ['npm run test']))->toBe(['npm test'])
        ->and(ComposerScriptPlanner::merge(['npm run test -- --coverage'], ['npm run test']))->toBe(['npm run test -- --coverage'])
        ->and(ComposerScriptPlanner::merge(['npm run test:unit'], ['npm run test']))->toBe(['npm run test', 'npm run test:unit']);
})->group('R92', 'AC197');

it('adds a test script to a package.json with Vitest and none, keeping everything else', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    $own = ['name' => 'storefront', 'scripts' => ['build' => 'vite build', 'lint' => 'eslint .'], 'devDependencies' => ['vitest' => '^4.0.0']];
    file_put_contents($dir.'/package.json', json_encode($own, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");

    [$code] = $this->setupRun($dir, ['--yes' => true]);
    $package = json_decode((string) file_get_contents($dir.'/package.json'), true);

    expect($code)->toBe(0)
        ->and($package)->toBe(['name' => 'storefront', 'scripts' => ['build' => 'vite build', 'lint' => 'eslint .', 'test' => 'vitest run'], 'devDependencies' => ['vitest' => '^4.0.0']])
        ->and(array_keys($package['scripts']))->toBe(['build', 'lint', 'test']);
})->group('R92', 'AC197');

it('shows the added test script in the plan, writes nothing without a yes, and is idempotent', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    file_put_contents($dir.'/package.json', json_encode(['devDependencies' => ['vitest' => '^4.0.0']], JSON_PRETTY_PRINT)."\n");
    $before = (string) file_get_contents($dir.'/package.json');

    [$planned, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($planned)->toBe(1)
        ->and($output)->toContain('+++ b/package.json')
        ->toContain('"test": "vitest run"')
        ->and(file_get_contents($dir.'/package.json'))->toBe($before);

    $this->setupRun($dir, ['--yes' => true]);
    [$code, $again] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(0)->and($again)->toContain('No changes');
})->group('R92', 'AC197');

it('never deletes a package.json it once added the script to, whatever the project drops later', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    file_put_contents($dir.'/package.json', json_encode(['devDependencies' => ['vitest' => '^4.0.0']], JSON_PRETTY_PRINT)."\n");
    $this->setupRun($dir, ['--yes' => true]);

    $own = json_encode(['name' => 'storefront', 'devDependencies' => ['vite' => '^7.0.0']], JSON_PRETTY_PRINT)."\n";
    file_put_contents($dir.'/package.json', $own);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and($output)->not->toContain('--- a/package.json')
        ->and(file_get_contents($dir.'/package.json'))->toBe($own);
})->group('R92', 'AC197');

it('keeps the indentation of the package.json it adds the script to', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    file_put_contents($dir.'/package.json', "{\n  \"devDependencies\": {\n    \"vitest\": \"^4.0.0\"\n  }\n}\n");

    $this->setupRun($dir, ['--yes' => true]);

    expect(file_get_contents($dir.'/package.json'))->toBe("{\n  \"devDependencies\": {\n    \"vitest\": \"^4.0.0\"\n  },\n  \"scripts\": {\n    \"test\": \"vitest run\"\n  }\n}\n");
})->group('R92', 'AC197');

it('leaves a package.json alone when it has a test script, has no Vitest, or does not exist', function (string $kind, ?string $package) {
    $dir = $this->project('app');
    FrontEndProject::install($dir, $kind);

    if ($package !== null) {
        file_put_contents($dir.'/package.json', $package);
    }

    $before = is_file($dir.'/package.json') ? (string) file_get_contents($dir.'/package.json') : null;

    $this->setupRun($dir, ['--yes' => true]);

    expect(is_file($dir.'/package.json') ? file_get_contents($dir.'/package.json') : null)->toBe($before);
})->with([
    'an own test script' => ['vitest-dev', '{"scripts": {"test": "vitest --run --coverage"}, "devDependencies": {"vitest": "^4.0.0"}}'."\n"],
    'scripts that is not an object' => ['vitest-dev', '{"scripts": "none", "devDependencies": {"vitest": "^4.0.0"}}'."\n"],
    'a bundler and no Vitest' => ['bundler-only', null],
    'a front end with no package.json' => ['resources-js', null],
    'nothing' => ['none', null],
])->group('R92', 'AC197');

it('adds no step and no Node setup when package.json has nothing for npm run test to run', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'bundler-only');
    mkdir($dir.'/resources/js', 0777, true);
    file_put_contents($dir.'/resources/js/app.js', "import './bootstrap';\n");
    $this->writeProfile($dir, FrontEndProject::CI_PROFILE);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and(FrontEndProject::steps($dir))->toBe(FrontEndProject::SETUP_STEPS)
        ->and(FrontEndProject::nodeStep(FrontEndProject::workflowSteps($dir, ProfileTestCase::WORKFLOW)))->toBeNull();
})->group('R92', 'AC197');

it('adds no step and no Node setup to a front end with no package.json', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'resources-js');
    $this->writeProfile($dir, FrontEndProject::CI_PROFILE);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and(FrontEndProject::steps($dir))->toBe(FrontEndProject::SETUP_STEPS)
        ->and(FrontEndProject::nodeStep(FrontEndProject::workflowSteps($dir, ProfileTestCase::WORKFLOW)))->toBeNull()
        ->and(is_file($dir.'/package.json'))->toBeFalse();
})->group('R92', 'AC197');

it('reports a front end whose npm run test has nothing to run', function (string $kind, ?string $package, bool $reported) {
    $dir = $this->project('app');
    FrontEndProject::install($dir, $kind);

    if ($package !== null) {
        file_put_contents($dir.'/package.json', $package);
    }

    $lines = array_values(array_filter(
        Advisories::lines(Project::detect($dir)),
        static fn (string $line): bool => str_contains($line, 'npm run test'),
    ));

    expect($lines !== [])->toBe($reported);
})->with([
    'resources/js and no package.json' => ['resources-js', null, true],
    'resources/js and a package.json with no test script' => ['resources-js', '{"scripts": {"build": "vite build"}}', true],
    'resources/js and a package.json with a test script' => ['resources-js', '{"scripts": {"test": "vitest run"}}', false],
    'Vitest and no test script (the setup adds one)' => ['vitest-dev', '{"devDependencies": {"vitest": "^4.0.0"}}', false],
    'no front end' => ['none', null, false],
])->group('R92', 'AC197');

it('names the resources/js and package.json problem in the plan output, with what the setup did about the step', function (?string $package, string $says) {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'resources-js');

    if ($package !== null) {
        file_put_contents($dir.'/package.json', $package);
    }

    [, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain('resources/js')->toContain($says);
})->with([
    'no package.json: no step and no Node steps' => [null, 'no package.json, so the setup adds no `npm run test` step'],
    'a package.json with nothing to run: no step' => ['{"scripts": {"build": "vite build"}}', 'adds no `npm run test` step'],
])->group('R92', 'AC197');

it('reads the Node version of the workflow from .nvmrc, then engines of package.json, else the latest LTS', function (?string $nvmrc, ?string $engines, string $expected) {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');

    if ($nvmrc !== null) {
        file_put_contents($dir.'/.nvmrc', $nvmrc);
    }

    if ($engines !== null) {
        file_put_contents($dir.'/package.json', json_encode(['engines' => ['node' => $engines], 'scripts' => ['test' => 'vitest run'], 'devDependencies' => ['vitest' => '^4.0.0']])."\n");
    }

    $this->writeProfile($dir, FrontEndProject::CI_PROFILE);
    $this->setupRun($dir, ['--yes' => true]);

    $steps = FrontEndProject::workflowSteps($dir, ProfileTestCase::WORKFLOW);
    $node = $steps[FrontEndProject::nodeStep($steps)];

    expect($node['with'])->toBe($expected === 'lts/*' ? ['node-version' => 'lts/*'] : ['node-version-file' => $expected]);
})->with([
    'a .nvmrc' => ['22', null, '.nvmrc'],
    'a .nvmrc and engines' => ['22', '>=22', '.nvmrc'],
    'engines only' => [null, '>=22', 'package.json'],
    'neither' => [null, null, 'lts/*'],
])->group('R92', 'AC197');

it('installs the dependencies with npm ci after Node is set up and before the gate step', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    $this->writeProfile($dir, FrontEndProject::CI_PROFILE);

    $this->setupRun($dir, ['--yes' => true]);

    $steps = FrontEndProject::workflowSteps($dir, ProfileTestCase::WORKFLOW);
    $runs = array_map(static fn (array $step): string => trim((string) ($step['run'] ?? '')), $steps);
    $install = array_search('npm ci', $runs, true);

    expect($install)->not->toBeFalse()
        ->and(array_keys($runs, 'npm ci', true))->toHaveCount(1)
        ->and(FrontEndProject::nodeStep($steps))->toBeLessThan($install)
        ->and($install)->toBeLessThan(FrontEndProject::testStep($steps));
})->group('R92', 'AC197');
