<?php

declare(strict_types=1);

/**
 * The gate workflow pushes on the long-lived environment branches, never on `main`.
 *
 * Requirements R8, R11. Skills-gaps row 186: the team works in gitflow with environment
 * branches and no `main` (develop, staging where the client has it, uat, production), and
 * the setup still wrote `push: branches: [main]`. The profile option `laravel.branches` (a
 * non-empty list of unique branch names) replaces the default list; staging is pushed when
 * the profile names it. S11d review round 1 (orchestrator ruling, never a main branch): it
 * refuses `main` and `master` even when listed, and every name `git check-ref-format` refuses
 * (`..`, a `.lock` suffix, `//`, a trailing `/` or `.`, a leading `-`). Review round 2: case
 * variants (`Main`, `MASTER`), a part starting with `.` or ending in `.lock` (git refuses both),
 * and a part starting with `-` (git accepts it inside a path; the pack refuses it so no part
 * reads as an option) are refused; `release/1.0`, `hotfix/1.0.1`, `feature/x.y`, `v1.2.3` pass.
 * Contract: tests/S11d/CONTRACT.md, section 8.
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;
use Symfony\Component\Process\Process;
use Symfony\Component\Yaml\Yaml;

const WORKFLOW_BRANCHES_DEFAULT = ['develop', 'uat', 'production'];

/**
 * The push branches of the workflow the setup wrote in a project.
 *
 * @return list<string>
 */
function workflowBranchesPushed(string $dir): array
{
    $workflow = Yaml::parse((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW));
    $on = $workflow['on'] ?? $workflow[true];

    return $on['push']['branches'];
}

/**
 * Run git in a project and fail the test when it fails.
 *
 * @param list<string> $arguments
 */
function workflowBranchesGit(string $dir, array $arguments): void
{
    (new Process(['git', '-C', $dir, ...$arguments]))->mustRun();
}

it('pushes on develop, uat and production by default', function (string $fixture, bool $ddev) {
    $dir = $this->applied($fixture, ['version' => 1, 'laravel' => ['ci' => true]], ddev: $ddev);

    expect(workflowBranchesPushed($dir))->toBe(WORKFLOW_BRANCHES_DEFAULT);
})->with([
    'ddev app' => ['app', true],
    'host app' => ['app', false],
    'package' => ['package', false],
])->group('R8', 'R11');

it('never pushes on main, whatever origin HEAD and init.defaultBranch say', function () {
    $dir = $this->project('app');
    workflowBranchesGit($dir, ['init', '-q', '-b', 'main']);
    workflowBranchesGit($dir, ['symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/main']);
    workflowBranchesGit($dir, ['config', 'init.defaultBranch', 'main']);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and(workflowBranchesPushed($dir))->toBe(WORKFLOW_BRANCHES_DEFAULT)
        ->and((string) $this->read($dir, ProfileTestCase::WORKFLOW))->not->toMatch("/^\s*- '?main'?\s*$/m");
})->group('R8', 'R11');

it('pushes on the branches the profile lists, staging included, in their order', function () {
    $branches = ['develop', 'staging', 'uat', 'production'];
    $dir = $this->applied('app', ['version' => 1, 'laravel' => ['ci' => true, 'branches' => $branches]]);

    expect(workflowBranchesPushed($dir))->toBe($branches);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(0)
        ->and($output)->toContain('No changes')
        ->and($output)->not->toContain('Ignoring unknown profile key: laravel.branches');
})->group('R8', 'R11');

it('prints the branches among the settings when the profile sets them', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'branches' => ['develop', 'staging', 'uat', 'production']]]);

    [, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($output)->toContain('branches: develop, staging, uat, production (profile)');
})->group('R8', 'R11');

it('plans the workflow again when the profile adds staging', function () {
    $dir = $this->applied('app', ['version' => 1, 'laravel' => ['ci' => true]]);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'branches' => ['develop', 'staging', 'uat', 'production']]]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(1)
        ->and($this->diffPaths($output))->toContain(ProfileTestCase::WORKFLOW)
        ->and($output)->not->toContain('edited by hand');
})->group('R8', 'R11');

it('refuses branches that are not a non-empty list of unique branch names, and writes nothing', function (mixed $branches, string $field) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'branches' => $branches]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('Invalid profile .ai/skills-profile.json: '.$field)
        ->and(file_exists($dir.'/'.ProfileTestCase::WORKFLOW))->toBeFalse();
})->with([
    'a string' => ['develop', 'laravel.branches'],
    'an empty list' => [[], 'laravel.branches'],
    'a branch twice' => [['develop', 'develop'], 'laravel.branches.1'],
    'a space in a name' => [['develop', 'feature x'], 'laravel.branches.1'],
    'a quote in a name' => [["develop'"], 'laravel.branches.0'],
    'a trailing newline' => [["develop\n"], 'laravel.branches.0'],
    'not a string' => [[7], 'laravel.branches.0'],
    'main' => [['main'], 'laravel.branches.0'],
    'main beside the environment branches' => [['develop', 'uat', 'production', 'main'], 'laravel.branches.3'],
    'master' => [['develop', 'master'], 'laravel.branches.1'],
    'a double dot' => [['release..1'], 'laravel.branches.0'],
    'a .lock suffix' => [['develop', 'uat.lock'], 'laravel.branches.1'],
    'a double slash' => [['feature//x'], 'laravel.branches.0'],
    'a trailing slash' => [['develop/'], 'laravel.branches.0'],
    'a trailing dot' => [['develop.'], 'laravel.branches.0'],
    'a leading dash' => [['-develop'], 'laravel.branches.0'],
    'a part starting with a dot' => [['feature/.x'], 'laravel.branches.0'],
    'a part ending in .lock' => [['develop', 'a.lock/b'], 'laravel.branches.1'],
    'a part starting with a dash' => [['a/-b'], 'laravel.branches.0'],
    'Main' => [['develop', 'Main'], 'laravel.branches.1'],
    'MASTER' => [['MASTER'], 'laravel.branches.0'],
])->group('R8', 'R11');

it('accepts release, hotfix, dotted and version branch names, and pushes on them in order', function () {
    $branches = ['develop', 'release/1.0', 'hotfix/1.0.1', 'feature/x.y', 'v1.2.3'];
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'branches' => $branches]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and($output)->not->toContain('Invalid profile')
        ->and(workflowBranchesPushed($dir))->toBe($branches);
})->group('R8', 'R11');
