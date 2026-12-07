<?php

declare(strict_types=1);

use Michtio\LaravelClaudeSkills\Tests\Support\ContextWriteHarness as Write;

/**
 * Gate tests for AC11 and AC19 (rerun) of the context-optimisation spec:
 * `scripts/context_write.py --status --inventory <file>` lists the skills, plugins and servers
 * added since the last write and everything the script hid or denied (and can therefore lift),
 * and a `lift` choice removes exactly one entry the script wrote, never one it did not write.
 * The status output and the choices shape are pinned in tests/ctx-S3/CONTRACT.md.
 *
 * Runs on throwaway copies of the fixtures, never on the real home. Every test asserts, through
 * the harness' tree hashes, that no path outside the settings file, a backup beside it and the
 * record file changed.
 */

afterEach(fn () => Write::cleanup());

const RERUN_PLUGIN_SERVER = 'plugin:notes-kit:notes-index';

/**
 * Builds the machine the rerun tests start from, with an extra `.mcp.json` server, and applies a
 * first run: one skill hidden, a plugin server, a connector and a `.mcp.json` server denied.
 *
 * @return array{root: string, home: string, project: string}
 */
function rerun_first_run(): array
{
    $box = Write::sandbox('machine');
    file_put_contents($box['project'].'/.mcp.json', json_encode(['mcpServers' => [
        'laravel-boost' => ['command' => 'php', 'args' => ['artisan', 'boost:mcp']],
        'extra-tool' => ['command' => 'node', 'args' => ['extra.js']],
    ]]));
    Write::inventory($box);
    $run = Write::apply($box, [
        'skills_off' => ['alpha-skill'],
        'deny_servers' => [
            ['name' => RERUN_PLUGIN_SERVER, 'source' => 'plugin'],
            ['name' => 'claude.ai Gmail', 'source' => 'claude.ai'],
            ['name' => 'extra-tool', 'source' => 'project'],
        ],
    ]);
    expect($run['code'])->toBe(0, $run['stderr']);

    return $box;
}

/**
 * The denied servers a status run reports, as sorted `name` strings.
 *
 * @param array<string, mixed> $json
 *
 * @return list<string>
 */
function rerun_denied(array $json): array
{
    return Write::sorted(array_column($json['denied'] ?? [], 'name'));
}

it('lists the skill added since the last run and every current hiding and denial', function () {
    $box = rerun_first_run();
    $dir = $box['home'].'/.claude/skills/beta-skill';
    mkdir($dir);
    file_put_contents($dir.'/SKILL.md', "---\nname: beta-skill\ndescription: Formats a table.\n---\n\nBody.\n");
    Write::inventory($box, 'inventory-2.json');

    $run = Write::status($box, 'inventory-2.json');
    $json = $run['json'] ?? [];
    $sources = array_column($json['denied'] ?? [], 'source', 'name');

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($json['added']['skills'] ?? null)->toBe(['beta-skill'])
        ->and($json['added']['plugins'] ?? null)->toBe([])
        ->and($json['added']['servers'] ?? null)->toBe([])
        ->and($json['hidden']['skills'] ?? null)->toBe(['alpha-skill'])
        ->and($json['hidden']['plugins'] ?? null)->toBe([])
        ->and(rerun_denied($json))->toBe(['claude.ai Gmail', 'extra-tool', RERUN_PLUGIN_SERVER])
        ->and(Write::canonical($sources))->toBe(['claude.ai Gmail' => 'claude.ai', 'extra-tool' => 'project', RERUN_PLUGIN_SERVER => 'plugin'])
        ->and($run['changed'])->toBe([]);
})->group('ContextWrite', 'R9', 'AC11');

it('lifts only the connector denial and leaves every other entry', function () {
    $box = rerun_first_run();
    $before = Write::settings($box) ?? [];

    $run = Write::apply($box, ['lift' => [['kind' => 'server', 'name' => 'claude.ai Gmail']]]);
    $after = Write::settings($box) ?? [];

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($after['deniedMcpServers'] ?? null)->toBe([['serverName' => RERUN_PLUGIN_SERVER]])
        ->and($after['disabledMcpjsonServers'] ?? null)->toBe($before['disabledMcpjsonServers'])
        ->and($after['skillOverrides'] ?? null)->toBe($before['skillOverrides'])
        ->and(Write::outside($run, $box))->toBe([]);

    $status = Write::status($box);
    expect(rerun_denied($status['json'] ?? []))->toBe(['extra-tool', RERUN_PLUGIN_SERVER]);
})->group('ContextWrite', 'R9', 'AC11');

it('lifts a hidden skill and a .mcp.json denial by removing just that key', function () {
    $box = rerun_first_run();

    $run = Write::apply($box, ['lift' => [['kind' => 'skill', 'name' => 'alpha-skill'], ['kind' => 'server', 'name' => 'extra-tool']]]);
    $after = Write::settings($box) ?? [];

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($after['skillOverrides'] ?? [])->not->toHaveKey('alpha-skill')
        ->and($after['disabledMcpjsonServers'] ?? [])->not->toContain('extra-tool')
        ->and(count($after['deniedMcpServers'] ?? []))->toBe(2)
        ->and(Write::outside($run, $box))->toBe([]);
})->group('ContextWrite', 'R9', 'AC11');

it('lifts a hidden plugin by removing its key, never by writing true', function () {
    $box = Write::sandbox();
    Write::inventory($box);
    $first = Write::apply($box, ['plugins_off' => ['notes-kit@example-market'], 'skills_off' => ['alpha-skill']]);
    expect($first['code'])->toBe(0, $first['stderr'])
        ->and(Write::status($box)['json']['hidden']['plugins'] ?? null)->toBe(['notes-kit@example-market']);

    $run = Write::apply($box, ['lift' => [['kind' => 'plugin', 'name' => 'notes-kit@example-market']]]);
    $after = Write::settings($box) ?? [];

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($after['enabledPlugins'] ?? [])->not->toHaveKey('notes-kit@example-market')
        ->and($after['skillOverrides'] ?? null)->toBe(['alpha-skill' => 'off'])
        ->and(Write::outside($run, $box))->toBe([]);
})->group('ContextWrite', 'R9', 'AC11');

it('does not list or lift an entry it did not write', function () {
    $box = Write::sandbox('manual');
    Write::inventory($box);
    $before = Write::settings($box);

    $status = Write::status($box);
    expect($status['code'])->toBe(0, $status['stderr'])
        ->and($status['json']['hidden']['skills'] ?? null)->toBe([])
        ->and($status['json']['hidden']['plugins'] ?? null)->toBe([])
        ->and($status['json']['denied'] ?? null)->toBe([])
        ->and($status['changed'])->toBe([]);

    $run = Write::apply($box, ['lift' => [
        ['kind' => 'skill', 'name' => 'manual-skill'],
        ['kind' => 'plugin', 'name' => 'manual-kit@example-market'],
        ['kind' => 'server', 'name' => 'manual-server'],
        ['kind' => 'server', 'name' => 'manual-mcp'],
    ]]);

    expect(Write::settings($box))->toBe($before)
        ->and(Write::outside($run, $box))->toBe([]);
})->group('ContextWrite', 'R18', 'AC19');

it('lifts its own entry and keeps the one it did not write', function () {
    $box = Write::sandbox('manual');
    Write::inventory($box);
    $first = Write::apply($box, ['skills_off' => ['alpha-skill']]);
    expect($first['code'])->toBe(0, $first['stderr']);

    $run = Write::apply($box, ['lift' => [['kind' => 'skill', 'name' => 'alpha-skill'], ['kind' => 'skill', 'name' => 'manual-skill']]]);
    $after = Write::settings($box) ?? [];

    expect($after['skillOverrides'] ?? null)->toBe(['manual-skill' => 'off'])
        ->and(Write::outside($run, $box))->toBe([]);
})->group('ContextWrite', 'R18', 'AC19');
