<?php

declare(strict_types=1);

/**
 * Gate tests for AC14 (context-optimisation R12): the agent check fails on an agent with no
 * `tools` line, on a read-only agent that lists `mcp__laravel-boost__*`, and on an MCP form
 * no S1 probe proved (`mcp__chrome-devtools*`), naming the agent and the rule, and passes on
 * the shipped agents. scripts/check.sh runs the same scripts/agent_budget.py, wired by
 * `must_fail` lines over fixtures in evals/fixtures/ (the existing bad-agent pattern).
 *
 * Message wording is chosen here (the spec gives none) and pinned in the constants below.
 * Every case also runs the shipped agents' own pass, so a rule that rejects everything is
 * caught by the pass test.
 */

const AGENTS_CHECK_ROOT = __DIR__.'/../..';

const AGENTS_CHECK_RULE_NO_TOOLS = 'needs a tools: line';
const AGENTS_CHECK_RULE_WILDCARD = 'must not list the Boost wildcard';
const AGENTS_CHECK_RULE_UNPROVEN = 'unproven MCP form';

dataset('agent check fixtures', [
    'no tools line' => ['agent-no-tools-line', 'laravel-debugger', AGENTS_CHECK_RULE_NO_TOOLS],
    'read-only agent with the Boost wildcard' => ['agent-readonly-boost-wildcard', 'laravel-reviewer', AGENTS_CHECK_RULE_WILDCARD],
    'unproven prefix form' => ['agent-unproven-mcp-form', 'laravel-debugger', AGENTS_CHECK_RULE_UNPROVEN],
]);

/**
 * @return array{0: int, 1: string} exit code and combined output
 */
function agents_check_run(string $args = ''): array
{
    $out = [];
    exec('cd '.escapeshellarg(AGENTS_CHECK_ROOT).' && python3 scripts/agent_budget.py '.$args.' 2>&1', $out, $code);

    return [$code, implode("\n", $out)];
}

it('ships a fixture for each bad case', function (string $fixture, string $agent) {
    expect(is_file(AGENTS_CHECK_ROOT."/evals/fixtures/{$fixture}/agents/{$agent}.md"))
        ->toBeTrue("evals/fixtures/{$fixture}/agents/{$agent}.md must exist");
})->with('agent check fixtures')->group('Agents', 'AC14', 'R12');

it('fails the check on each bad agent, naming the agent and the rule', function (string $fixture, string $agent, string $rule) {
    [$code, $output] = agents_check_run('--root evals/fixtures/'.$fixture);

    expect($code)->toBe(1)
        ->and($output)->toContain("FAIL {$agent}")
        ->and($output)->toContain($rule);
})->with('agent check fixtures')->group('Agents', 'AC14', 'R12');

it('wires each bad fixture into scripts/check.sh as a must_fail self-test', function (string $fixture, string $agent, string $rule) {
    $script = file_get_contents(AGENTS_CHECK_ROOT.'/scripts/check.sh');

    expect($script)->toMatch('~^must_fail\s+".*"\s+"'.preg_quote($rule, '~').'"\s+python3 scripts/agent_budget\.py --root evals/fixtures/'.preg_quote($fixture, '~').'\s*$~m');
})->with('agent check fixtures')->group('Agents', 'AC14', 'R12');

it('passes the check on the shipped agents', function () {
    [$code, $output] = agents_check_run();

    expect($output)->toContain('0 failing')
        ->and($code)->toBe(0);
})->group('Agents', 'AC14', 'R12');

it('does not flag the shipped agents for the new rules', function () {
    [, $output] = agents_check_run();

    expect($output)->not->toContain(AGENTS_CHECK_RULE_NO_TOOLS)
        ->not->toContain(AGENTS_CHECK_RULE_WILDCARD)
        ->not->toContain(AGENTS_CHECK_RULE_UNPROVEN);
})->group('Agents', 'AC14', 'R12');

it('keeps the existing valid fixture green', function () {
    [$code] = agents_check_run('--root evals/fixtures/valid');

    expect($code)->toBe(0);
})->group('Agents', 'AC14', 'R12');
