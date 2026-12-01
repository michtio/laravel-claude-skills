<?php

declare(strict_types=1);

/**
 * The setup wires a front end's tests into the one gate command and the setup-owned workflow.
 *
 * Requirement R92, criterion AC197. Contract: tests/S12t/CONTRACT.md.
 *
 * A project has a front end when its `package.json` lists Vitest (in `dependencies` or `devDependencies`) or it has a
 * `resources/js` directory. Then `scripts.test` of its `composer.json` gets the step `npm run test` (merged under the
 * rules of R9 and R86: the project's own steps stay in their order, nothing is added twice), and the workflow written
 * with `laravel.ci` true sets Node up with `actions/setup-node` before the step that runs it. A project with no front
 * end gets the plan it got before. The step carries no runner prefix on any runner: the gate command runs inside the
 * runner, so DDEV's `ddev npm run test` is the form a person types on the host (the runner guideline already maps
 * `npm` to `ddev npm`).
 *
 * Helpers: tests/Support/FrontEndProject.php (files and readers). Names this gate locks: none in `src/`; the step text
 * `npm run test` and the workflow action `actions/setup-node@v7` (latest major, Node 24, checked 2026-12-01).
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;
use Michtio\LaravelClaudeSkills\Tests\Support\FrontEndProject;
use Michtio\LaravelClaudeSkills\Tests\Support\OwnProjectFiles;

const FRONT_END_KINDS = [
    'Vitest in devDependencies, host' => ['vitest-dev', false],
    'Vitest in dependencies, DDEV' => ['vitest-prod', true],
];

it('adds npm run test to the one gate command of a project with a front end, in the same form on every runner', function (string $kind, bool $ddev) {
    $dir = $this->project('app', ddev: $ddev);
    FrontEndProject::install($dir, $kind);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    $steps = FrontEndProject::steps($dir);

    expect($code)->toBe(0)
        ->and(array_values(array_filter($steps, static fn (string $step): bool => $step === FrontEndProject::STEP)))->toBe([FrontEndProject::STEP])
        ->and(array_values(array_filter($steps, static fn (string $step): bool => $step !== FrontEndProject::STEP)))->toBe(FrontEndProject::SETUP_STEPS)
        ->and(array_values(array_filter($steps, static fn (string $step): bool => str_contains($step, 'ddev'))))->toBe([]);
})->with(FRONT_END_KINDS)->group('R92', 'AC197');

it('shows the added step in the plan and writes nothing without a yes', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    $before = (string) file_get_contents($dir.'/composer.json');

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain('+++ b/composer.json')
        ->toContain(FrontEndProject::STEP)
        ->and($code)->toBe(1)
        ->and(file_get_contents($dir.'/composer.json'))->toBe($before);
})->group('R92', 'AC197');

it('adds npm run test to a scripts.test that already has other npm steps, keeping every step of its own in order', function (string $kind) {
    $own = ['@php artisan config:clear --ansi', 'pint --test', 'pest', 'npm run lint', 'npm run typecheck'];
    $dir = $this->project('app');
    FrontEndProject::install($dir, $kind, $own);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    $steps = FrontEndProject::steps($dir);

    expect($code)->toBe(0)
        ->and(array_values(array_filter($steps, static fn (string $step): bool => $step === FrontEndProject::STEP)))->toBe([FrontEndProject::STEP])
        ->and(OwnProjectFiles::inOrder($own, $steps))->toBeTrue()
        ->and($steps)->toContain('bash .githooks/gitleaks-check')
        ->and(count($steps))->toBe(count($own) + 2);
})->with(['Vitest in package.json' => ['vitest-dev']])->group('R92', 'AC197');

it('adds no npm run test step to a project with resources/js and no package.json, on every runner', function (bool $ddev) {
    $dir = $this->project('app', ddev: $ddev);
    FrontEndProject::install($dir, 'resources-js');

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and(FrontEndProject::steps($dir))->not->toContain(FrontEndProject::STEP);
})->with(['host' => [false], 'DDEV' => [true]])->group('R92', 'AC197');

it('does not add npm run test a second time to a scripts.test that already runs it', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev', OwnProjectFiles::stepsComplete());

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and(FrontEndProject::steps($dir))->toBe(OwnProjectFiles::stepsComplete());
})->group('R92', 'AC197');

it('sets Node up in the workflow before the step that runs the front-end tests', function (string $kind, bool $ddev) {
    $dir = $this->project('app', ddev: $ddev);
    FrontEndProject::install($dir, $kind);
    $this->writeProfile($dir, FrontEndProject::CI_PROFILE);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    $steps = FrontEndProject::workflowSteps($dir, ProfileTestCase::WORKFLOW);
    $node = FrontEndProject::nodeStep($steps);
    $test = FrontEndProject::testStep($steps);

    expect($code)->toBe(0)
        ->and($node)->not->toBeNull()
        ->and($test)->not->toBeNull()
        ->and($node)->toBeLessThan($test)
        ->and(FrontEndProject::steps($dir))->toContain(FrontEndProject::STEP)
        ->and(file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW))->not->toContain('ddev');
})->with(FRONT_END_KINDS)->group('R92', 'AC197');

it('pins every action of the workflow to its latest major, the Node action included', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    $this->writeProfile($dir, FrontEndProject::CI_PROFILE);

    $this->setupRun($dir, ['--yes' => true]);

    $uses = [];

    foreach (FrontEndProject::workflowSteps($dir, ProfileTestCase::WORKFLOW) as $step) {
        if (isset($step['uses'])) {
            $uses[] = $step['uses'];
        }
    }

    expect($uses)->toContain(FrontEndProject::SETUP_NODE);

    foreach ($uses as $action) {
        expect($action)->toMatch('#^[\w.-]+/[\w.-]+@v\d+$#');
    }
})->group('R92', 'AC197');

it('is idempotent for a project with a front end: a second run reports no changes', function () {
    $dir = $this->project('app');
    FrontEndProject::install($dir, 'vitest-dev');
    $this->writeProfile($dir, FrontEndProject::CI_PROFILE);

    $this->setupRun($dir, ['--yes' => true]);

    expect(FrontEndProject::steps($dir))->toContain(FrontEndProject::STEP);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(0)
        ->and($output)->toContain('No changes');
})->group('R92', 'AC197');

it('keeps the plan unchanged for a project with no front end', function (string $kind) {
    $dir = $this->project('app');
    FrontEndProject::install($dir, $kind);
    $this->writeProfile($dir, FrontEndProject::CI_PROFILE);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    $workflow = (string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW);

    expect($code)->toBe(0)
        ->and(FrontEndProject::steps($dir))->toBe(FrontEndProject::SETUP_STEPS)
        ->and(FrontEndProject::nodeStep(FrontEndProject::workflowSteps($dir, ProfileTestCase::WORKFLOW)))->toBeNull()
        ->and($workflow)->not->toContain('setup-node')
        ->and($workflow)->not->toContain('npm');
})->with([
    'neither package.json nor resources/js' => ['none'],
    'a package.json without Vitest and no resources/js' => ['bundler-only'],
])->group('R92', 'AC197');
