<?php

declare(strict_types=1);

/**
 * Builder tests for slice S7 round 2 (laravel-layer), amended in S11d: the workflow's
 * push branches are the long-lived environment branches (develop, uat, production, or
 * the profile's laravel.branches), never the repository's default branch, and a
 * multi-line command reads as one block in the plan.
 *
 * Skills-gaps row 186: the team works in gitflow with no main branch; detecting the
 * default branch (origin's HEAD, else init.defaultBranch, else main) is gone.
 * tests/Profile/WorkflowBranchesTest.php pins the option itself.
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;
use Symfony\Component\Process\Process;
use Symfony\Component\Yaml\Yaml;

/**
 * Run git in a directory and fail the test when it fails.
 *
 * @param list<string> $arguments
 */
function gitIn(string $dir, array $arguments): void
{
    $process = new Process(['git', '-C', $dir, ...$arguments]);
    $process->mustRun();
}

/**
 * The push branches of the written workflow.
 *
 * @return list<string>
 */
function pushBranches(string $dir): array
{
    $workflow = Yaml::parse((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW));
    $on = $workflow['on'] ?? $workflow[true];

    return $on['push']['branches'];
}

it('pushes on the long-lived branches, not on the branch origin HEAD points to', function () {
    $dir = $this->project('app');
    gitIn($dir, ['init', '-q', '-b', 'main']);
    gitIn($dir, ['symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/develop']);
    gitIn($dir, ['config', 'init.defaultBranch', 'trunk']);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and(pushBranches($dir))->toBe(['develop', 'uat', 'production']);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(0)
        ->and($output)->toContain('No changes');
});

it('ignores init.defaultBranch when origin has no HEAD', function () {
    $dir = $this->project('app');
    gitIn($dir, ['init', '-q', '-b', 'main']);
    gitIn($dir, ['config', 'init.defaultBranch', 'main']);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    $this->setupRun($dir, ['--yes' => true]);

    expect(pushBranches($dir))->toBe(['develop', 'uat', 'production']);
});

it('keeps the workflow when only the default branch changes', function () {
    $dir = $this->project('app');
    gitIn($dir, ['init', '-q', '-b', 'main']);
    gitIn($dir, ['config', 'init.defaultBranch', 'main']);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);
    $this->setupRun($dir, ['--yes' => true]);
    expect(pushBranches($dir))->toBe(['develop', 'uat', 'production']);

    gitIn($dir, ['symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/develop']);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(0)
        ->and($output)->toContain('No changes');
});

it('shows a multi-line command as one block under Run:, and runs it whole', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'setup' => ['steps' => [
        ['name' => 'two lines', 'command' => "echo one >> steps.log\necho two >> steps.log"],
    ]]]);

    [, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain("Run: echo one >> steps.log\n     echo two >> steps.log")
        ->and($this->runLines($output))->toBe(['echo one >> steps.log']);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and($output)->toContain("Ran echo one >> steps.log\n    echo two >> steps.log")
        ->and($this->read($dir, 'steps.log'))->toBe("one\ntwo\n");
});
