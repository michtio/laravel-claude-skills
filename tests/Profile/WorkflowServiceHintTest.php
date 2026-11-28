<?php

declare(strict_types=1);

/**
 * A hand-edited gate workflow that holds a service the profile could produce gets a hint
 * naming the profile option, before `--yes` replaces the edit.
 *
 * Requirements R9, R11, R23. Skills-gaps row 283: a hand-edited `claude-skills-gate.yml`
 * carried a redis service that `"ci_services": ["redis"]` produces; `--check` said
 * "edited by hand ... applying replaces the edit" and showed a diff deleting the service,
 * without naming the option, so applying as shown would have broken the redis cases in CI.
 * Contract: tests/S11d/CONTRACT.md, section 13.
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;

const WORKFLOW_SERVICE_HINT = 'set laravel.ci_services: ["redis"] in .ai/skills-profile.json to keep it';

/**
 * Add a service block to the written workflow by hand, under the gate job.
 */
function workflowServiceHintEdit(string $dir, string $service): void
{
    $path = $dir.'/'.ProfileTestCase::WORKFLOW;
    $workflow = (string) file_get_contents($path);
    $block = "    runs-on: ubuntu-latest\n    services:\n      {$service}:\n        image: {$service}:latest\n";
    file_put_contents($path, str_replace("    runs-on: ubuntu-latest\n", $block, $workflow));
}

it('names ci_services when a hand-edited workflow holds a redis service the profile does not list', function () {
    $dir = $this->applied('app', ['version' => 1, 'laravel' => ['ci' => true]]);
    workflowServiceHintEdit($dir, 'redis');

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('edited by hand')
        ->and($output)->toContain(WORKFLOW_SERVICE_HINT);
})->group('R9', 'R11', 'R23');

it('gives no hint for a hand-edited service the workflow has no image for', function () {
    $dir = $this->applied('app', ['version' => 1, 'laravel' => ['ci' => true]]);
    workflowServiceHintEdit($dir, 'memcached');

    [, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain('edited by hand')
        ->and($output)->not->toContain('laravel.ci_services');
})->group('R9', 'R11', 'R23');

it('gives no hint when the profile already lists the service', function () {
    $dir = $this->applied('app', ['version' => 1, 'laravel' => ['ci' => true, 'ci_services' => ['redis']]]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(0)
        ->and($output)->not->toContain(WORKFLOW_SERVICE_HINT);
})->group('R9', 'R11', 'R23');
