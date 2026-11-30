<?php

declare(strict_types=1);

/**
 * Gate tests for the static part of AC13 (context-optimisation R11): every agent in agents/
 * pins the `tools` line of plan AD8, in the MCP forms the S1 proof allows.
 *
 * Proof: internal-docs/spikes/2026-11-30-mcp-matching.md. Only the exact `mcp__<server>__*`
 * and plugin-qualified `mcp__plugin_<plugin>_<server>__*` forms match; prefix and bare forms
 * match nothing. So the browser server is listed by exact name in both forms.
 *
 * Boost names are derived from the installed Boost (composer.lock pins laravel/boost; the
 * vendor copy is what runs): Boost's server class lists its tool classes, a tool's name is the
 * kebab of its class name (laravel/mcp Primitive::name()), and the #[IsReadOnly] attribute
 * marks the read-only ones. Boost 2.10.4 has no `application-info` tool although AD8 names one;
 * the pins follow Boost, and the derived set is pinned below so a Boost bump shows here.
 *
 * Every list is compared as an exact set (order is free). Excluded on purpose: record-rule
 * from the builder and debugger, tinker and record-rule from the read-only agents, every
 * Boost wildcard, every prefix or bare browser form.
 */

const AGENTS_TOOLS_ROOT = __DIR__.'/../..';
const AGENTS_TOOLS_BOOST = AGENTS_TOOLS_ROOT.'/vendor/laravel/boost/src/Mcp';

const AGENTS_TOOLS_BOOST_READ_ONLY = [
    'browser-logs', 'database-connections', 'database-query', 'database-schema',
    'get-absolute-url', 'last-error', 'read-log-entries', 'search-docs',
];
const AGENTS_TOOLS_BOOST_WRITING = ['record-rule', 'tinker'];
const AGENTS_TOOLS_BROWSER = [
    'mcp__chrome-devtools__*',
    'mcp__plugin_chrome-devtools-mcp_chrome-devtools__*',
];

/**
 * @return array<string, list<string>> role => [Boost tool names] derived from vendor
 */
function agents_tools_derive_boost(): array
{
    $server = file_get_contents(AGENTS_TOOLS_BOOST.'/Boost.php');
    preg_match('/function discoverTools\(\).*?\[(.*?)\]/s', $server, $block);
    preg_match_all('/(\w+)::class/', $block[1] ?? '', $classes);

    $all = [];
    $readOnly = [];
    foreach ($classes[1] as $class) {
        $name = strtolower(preg_replace('/(?<!^)[A-Z]/', '-$0', $class));
        $all[] = $name;
        $source = file_get_contents(AGENTS_TOOLS_BOOST."/Tools/{$class}.php");
        if (preg_match('/^#\[IsReadOnly\]/m', $source)) {
            $readOnly[] = $name;
        }
    }
    sort($all);
    sort($readOnly);

    return ['all' => $all, 'readOnly' => $readOnly];
}

/**
 * @return list<string>|null the entries of the frontmatter `tools` line, null when absent
 */
function agents_tools_line(string $agent): ?array
{
    $text = file_get_contents(AGENTS_TOOLS_ROOT."/agents/{$agent}.md");
    preg_match('/\A---\R(.*?)\R---/s', $text, $front);
    if (! preg_match('/^tools:[ \t]*(.*)$/m', $front[1] ?? '', $line)) {
        return null;
    }

    return array_values(array_filter(array_map('trim', explode(',', $line[1])), fn ($t) => $t !== ''));
}

function agents_tools_boost(array $names): array
{
    return array_map(fn (string $n) => "mcp__laravel-boost__{$n}", $names);
}

dataset('agent tools lists', [
    'laravel-planner' => ['laravel-planner', array_merge(
        ['Read', 'Grep', 'Glob', 'Bash', 'WebFetch', 'Skill'], agents_tools_boost(AGENTS_TOOLS_BOOST_READ_ONLY))],
    'laravel-gate-writer' => ['laravel-gate-writer', array_merge(
        ['Read', 'Write', 'Edit', 'Bash', 'Grep', 'Glob', 'Skill'], agents_tools_boost(AGENTS_TOOLS_BOOST_READ_ONLY))],
    'laravel-review-checker' => ['laravel-review-checker', array_merge(
        ['Read', 'Grep', 'Glob', 'Bash', 'Skill'], agents_tools_boost(AGENTS_TOOLS_BOOST_READ_ONLY))],
    'laravel-reviewer' => ['laravel-reviewer', array_merge(
        ['Read', 'Grep', 'Glob', 'Bash', 'Skill'], agents_tools_boost(AGENTS_TOOLS_BOOST_READ_ONLY))],
    'laravel-reviewer-deep' => ['laravel-reviewer-deep', array_merge(
        ['Read', 'Grep', 'Glob', 'Bash', 'Skill', 'Agent'], agents_tools_boost(AGENTS_TOOLS_BOOST_READ_ONLY))],
    'laravel-builder' => ['laravel-builder', array_merge(
        ['Read', 'Write', 'Edit', 'Bash', 'Grep', 'Glob', 'Skill', 'Agent', 'WebFetch', 'TodoWrite', 'ToolSearch'],
        agents_tools_boost(array_merge(AGENTS_TOOLS_BOOST_READ_ONLY, ['tinker'])),
        AGENTS_TOOLS_BROWSER)],
    'laravel-debugger' => ['laravel-debugger', array_merge(
        ['Read', 'Write', 'Edit', 'Bash', 'Grep', 'Glob', 'Skill', 'WebFetch', 'ToolSearch'],
        agents_tools_boost(array_merge(AGENTS_TOOLS_BOOST_READ_ONLY, ['tinker'])),
        AGENTS_TOOLS_BROWSER)],
]);

it('derives the Boost tool names from the installed Boost', function () {
    expect(is_file(AGENTS_TOOLS_BOOST.'/Boost.php'))->toBeTrue('vendor/laravel/boost must be installed');

    $derived = agents_tools_derive_boost();
    $expectedAll = array_merge(AGENTS_TOOLS_BOOST_READ_ONLY, AGENTS_TOOLS_BOOST_WRITING);
    sort($expectedAll);

    expect($derived['readOnly'])->toBe(AGENTS_TOOLS_BOOST_READ_ONLY)
        ->and($derived['all'])->toBe($expectedAll);
})->group('Agents', 'AC13', 'R11');

it('pins the tools line of each agent to its AD8 list', function (string $agent, array $expected) {
    $actual = agents_tools_line($agent);

    expect($actual)->not->toBeNull("agents/{$agent}.md has no tools: line");
    $missing = array_values(array_diff($expected, $actual));
    $extra = array_values(array_diff($actual, $expected));
    expect([$missing, $extra, count($actual)])->toBe([[], [], count($expected)]);
})->with('agent tools lists')->group('Agents', 'AC13', 'R11');

it('never lets a read-only agent reach tinker, record-rule, a Boost wildcard or the browser', function (string $agent) {
    $actual = agents_tools_line($agent);

    expect($actual)->not->toBeNull("agents/{$agent}.md has no tools: line");
    foreach ($actual as $tool) {
        expect($tool)->not->toBe('mcp__laravel-boost__tinker')
            ->not->toBe('mcp__laravel-boost__record-rule')
            ->not->toBe('mcp__laravel-boost__*')
            ->not->toStartWith('mcp__chrome-devtools')
            ->not->toStartWith('mcp__plugin_chrome-devtools-mcp');
    }
})->with([
    'laravel-planner', 'laravel-gate-writer', 'laravel-review-checker', 'laravel-reviewer', 'laravel-reviewer-deep',
])->group('Agents', 'AC13', 'R11');

it('lists the builder and debugger Boost tools one by one, with no wildcard and no record-rule', function (string $agent) {
    $actual = agents_tools_line($agent);

    expect($actual)->not->toBeNull("agents/{$agent}.md has no tools: line");
    expect($actual)->not->toContain('mcp__laravel-boost__*')
        ->not->toContain('mcp__laravel-boost__record-rule')
        ->toContain('mcp__laravel-boost__tinker');
    foreach ($actual as $tool) {
        // Prefix or bare browser forms match nothing (S1 proof): only the two exact forms may appear.
        if (str_contains($tool, 'chrome-devtools')) {
            expect(AGENTS_TOOLS_BROWSER)->toContain($tool);
        }
    }
})->with(['laravel-builder', 'laravel-debugger'])->group('Agents', 'AC13', 'R11');
