<?php

declare(strict_types=1);

use Michtio\LaravelClaudeSkills\Tests\Support\ContextWriteHarness as Write;

/**
 * Gate tests for AC5 (the write), AC7, AC9, AC10 and AC19 (the write side) of the
 * context-optimisation spec: `scripts/context_write.py --choices <file> [--inventory <file>]`
 * writes only the person's explicit choices into the project's `.claude/settings.local.json`:
 * skills `"off"` in `skillOverrides`, plugins `false` in `enabledPlugins`, a server from the
 * project's `.mcp.json` into `disabledMcpjsonServers`, every other server into
 * `deniedMcpServers` as one `{"serverName": ...}` entry in the form the recorded proof established
 * (internal-docs/spikes/2026-11-30-mcp-matching.md, Claude Code 2.1.332: a plugin server by its
 * plugin-qualified name `plugin:<plugin>:<server>`, a user or local server by its key, a connector
 * by its display name). It merges with what is there, backs the file up first, writes through a
 * symlink, refuses a file that is not a JSON object, and touches nothing else.
 *
 * Runs on throwaway copies of the fixtures, never on the real home. Every test asserts, through
 * the harness' tree hashes, that no path outside the settings file, a backup beside it and the
 * record file changed (user settings, ~/.claude.json and .mcp.json included). The choices
 * interface is pinned in tests/ctx-S3/CONTRACT.md.
 */

afterEach(fn () => Write::cleanup());

const APPLY_PLUGIN_SERVER = 'plugin:notes-kit:notes-index';
const APPLY_TIMESTAMP = '/\d{4}-?\d{2}-?\d{2}|\d{10}/';

it('writes exactly the skills and plugins the person said yes to', function () {
    $box = Write::sandbox();
    Write::inventory($box);

    $run = Write::apply($box, ['skills_off' => ['alpha-skill', 'long-skill'], 'plugins_off' => ['notes-kit@example-market']]);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and(Write::canonical(Write::settings($box)))->toBe([
            'enabledPlugins' => ['notes-kit@example-market' => false],
            'skillOverrides' => ['alpha-skill' => 'off', 'long-skill' => 'off'],
        ])
        ->and(Write::outside($run, $box))->toBe([]);
})->group('ContextWrite', 'R4', 'AC5');

it('writes nothing when the answer is no or names no server', function (array $choices) {
    $box = Write::sandbox();
    Write::inventory($box);

    $run = Write::apply($box, $choices);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($run['changed'])->toBe([])
        ->and(file_exists($box['project'].'/'.Write::LOCAL))->toBeFalse();
})->with([
    'an empty choice' => [[]],
    'every list empty' => [['skills_off' => [], 'plugins_off' => [], 'deny_servers' => [], 'lift' => []]],
])->group('ContextWrite', 'R4', 'R5', 'AC5', 'AC6');

it('writes the recorded deny form for a plugin server and a connector and nothing for a kept server', function () {
    $box = Write::sandbox('machine');
    Write::inventory($box);
    $servers = array_column(Write::propose($box)['json']['servers'] ?? [], null, 'name');

    // The person denies the plugin server and one connector, and keeps the rest.
    $deny = [];
    foreach ([APPLY_PLUGIN_SERVER, 'claude.ai Gmail'] as $name) {
        $deny[] = ['name' => $name, 'source' => $servers[$name]['source'] ?? '<missing from the proposal>'];
    }
    $run = Write::apply($box, ['deny_servers' => $deny]);
    $settings = Write::settings($box) ?? [];
    $entries = $settings['deniedMcpServers'] ?? [];
    usort($entries, static fn (array $a, array $b): int => strcmp($a['serverName'], $b['serverName']));
    $text = (string) file_get_contents($box['project'].'/'.Write::LOCAL);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and(array_keys($settings))->toBe(['deniedMcpServers'])
        ->and($entries)->toBe([['serverName' => 'claude.ai Gmail'], ['serverName' => APPLY_PLUGIN_SERVER]])
        ->and($text)->not->toContain('laravel-boost')
        ->and($text)->not->toContain('chrome-devtools-isolated')
        ->and($text)->not->toContain('figma-local')
        ->and($text)->not->toContain('claude.ai Linear')
        ->and(Write::outside($run, $box))->toBe([]);
})->group('ContextWrite', 'R6', 'AC7');

it('denies a user or local server by its key', function () {
    $box = Write::sandbox('machine');
    Write::inventory($box);

    $run = Write::apply($box, ['deny_servers' => [['name' => 'figma-local', 'source' => 'user'], ['name' => 'scratch-api', 'source' => 'local']]]);
    $entries = (Write::settings($box) ?? [])['deniedMcpServers'] ?? [];
    usort($entries, static fn (array $a, array $b): int => strcmp($a['serverName'], $b['serverName']));

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($entries)->toBe([['serverName' => 'figma-local'], ['serverName' => 'scratch-api']])
        ->and(Write::outside($run, $box))->toBe([]);
})->group('ContextWrite', 'R6', 'AC7');

it('puts a server from the project .mcp.json in disabledMcpjsonServers, not in deniedMcpServers', function () {
    $box = Write::sandbox();
    file_put_contents($box['project'].'/.mcp.json', json_encode(['mcpServers' => [
        'laravel-boost' => ['command' => 'php', 'args' => ['artisan', 'boost:mcp']],
        'extra-tool' => ['command' => 'node', 'args' => ['extra.js']],
    ]]));
    Write::inventory($box);

    $run = Write::apply($box, ['deny_servers' => [['name' => 'extra-tool', 'source' => 'project']]]);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and(Write::settings($box))->toBe(['disabledMcpjsonServers' => ['extra-tool']])
        ->and(Write::outside($run, $box))->toBe([]);
})->group('ContextWrite', 'R6', 'AC7');

it('merges into the existing file and keeps every key it did not write', function () {
    $box = Write::sandbox('manual');
    Write::inventory($box);
    $local = $box['project'].'/'.Write::LOCAL;
    $before = json_decode((string) file_get_contents($local), true);
    $bytes = (string) file_get_contents($local);

    $run = Write::apply($box, ['skills_off' => ['alpha-skill'], 'deny_servers' => [['name' => 'claude.ai Gmail', 'source' => 'claude.ai']]]);
    $after = Write::settings($box) ?? [];
    $backups = Write::siblings(dirname($local), basename($local));

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($after['permissions'])->toBe($before['permissions'])
        ->and($after['model'])->toBe('opus')
        ->and($after['enabledPlugins'])->toBe($before['enabledPlugins'])
        ->and($after['disabledMcpjsonServers'])->toBe(['manual-mcp'])
        ->and(Write::canonical($after['skillOverrides']))->toBe(['alpha-skill' => 'off', 'manual-skill' => 'off'])
        ->and(Write::sorted(array_column($after['deniedMcpServers'], 'serverName')))->toBe(['claude.ai Gmail', 'manual-server'])
        ->and(count($after['deniedMcpServers']))->toBe(2)
        ->and($backups)->toHaveCount(1)
        ->and((string) file_get_contents($backups[0]))->toBe($bytes)
        ->and(basename($backups[0]))->toMatch(APPLY_TIMESTAMP)
        ->and(Write::outside($run, $box))->toBe([]);
})->group('ContextWrite', 'R7', 'AC9');

it('writes through a symlink, keeps the link and its target path, keeps the other keys and backs the target up', function () {
    $box = Write::sandbox();
    Write::inventory($box);
    $shared = $box['root'].'/shared';
    mkdir($shared);
    $target = $shared.'/team-local.json';
    $original = json_encode(['permissions' => ['allow' => ['Bash(ls)']], 'model' => 'opus'], JSON_PRETTY_PRINT);
    file_put_contents($target, $original);
    $link = $box['project'].'/'.Write::LOCAL;
    symlink($target, $link);
    $userSettings = sha1_file($box['home'].'/.claude/settings.json');
    $mcpJson = sha1_file($box['project'].'/.mcp.json');

    $run = Write::apply($box, ['skills_off' => ['alpha-skill']]);
    $after = json_decode((string) file_get_contents($target), true);
    $backups = Write::siblings($shared, basename($target));

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and(is_link($link))->toBeTrue()
        ->and(readlink($link))->toBe($target)
        ->and(Write::canonical($after))->toBe(['model' => 'opus', 'permissions' => ['allow' => ['Bash(ls)']], 'skillOverrides' => ['alpha-skill' => 'off']])
        ->and($backups)->toHaveCount(1)
        ->and((string) file_get_contents($backups[0]))->toBe($original)
        ->and(basename($backups[0]))->toMatch(APPLY_TIMESTAMP)
        ->and(Write::siblings(dirname($link), basename($link)))->toBe([])
        ->and(sha1_file($box['home'].'/.claude/settings.json'))->toBe($userSettings)
        ->and(sha1_file($box['project'].'/.mcp.json'))->toBe($mcpJson)
        ->and(Write::outside($run, $box))->toBe([]);
})->group('ContextWrite', 'R7', 'AC9');

it('refuses a settings file that is not a JSON object, names the file and writes nothing', function (string $content) {
    $box = Write::sandbox();
    Write::inventory($box);
    $local = $box['project'].'/'.Write::LOCAL;
    file_put_contents($local, $content);

    $run = Write::apply($box, ['skills_off' => ['alpha-skill'], 'deny_servers' => [['name' => 'claude.ai Gmail', 'source' => 'claude.ai']]]);

    expect(is_file(Write::script()))->toBeTrue('scripts/context_write.py must exist')
        ->and($run['code'])->not->toBe(0)
        ->and($run['stdout'].$run['stderr'])->toContain('settings.local.json')
        ->and($run['changed'])->toBe([])
        ->and((string) file_get_contents($local))->toBe($content);
})->with([
    'a list' => ['[1, 2]'],
    'a string' => ['"text"'],
    'broken JSON' => ['{"permissions": '],
])->group('ContextWrite', 'R7', 'AC9');

it('records what it wrote in the record file', function () {
    $box = Write::sandbox();
    Write::inventory($box);

    $run = Write::apply($box, ['skills_off' => ['alpha-skill']]);
    $record = json_decode((string) file_get_contents($box['project'].'/'.Write::RECORD), true);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($record)->toBeArray()
        ->and(Write::outside($run, $box))->toBe([]);
})->group('ContextWrite', 'R9', 'AC11');

it('never writes disableClaudeAiConnectors, in any file it writes, when it denies connectors', function () {
    $box = Write::sandbox('machine');
    Write::inventory($box);

    $run = Write::apply($box, ['deny_servers' => [['name' => 'claude.ai Gmail', 'source' => 'claude.ai'], ['name' => 'claude.ai Linear', 'source' => 'claude.ai']]]);
    exec('grep -rl disableClaudeAiConnectors '.escapeshellarg($box['root']).' 2>&1', $hits);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and(Write::settings($box)['deniedMcpServers'] ?? [])->toHaveCount(2)
        ->and($hits)->toBe([]);
})->group('ContextWrite', 'R8', 'AC10');

it('writes, on a yes to everything proposed, only new hides and denies and leaves user settings alone', function () {
    $box = Write::sandbox('higher');
    Write::inventory($box);
    $userSettings = sha1_file($box['home'].'/.claude/settings.json');
    $proposal = Write::propose($box)['json'] ?? [];
    $deny = [];
    foreach ($proposal['servers'] ?? [] as $server) {
        if ($server['proposed'] === true) {
            $deny[] = ['name' => $server['name'], 'source' => $server['source']];
        }
    }

    $run = Write::apply($box, [
        'skills_off' => $proposal['candidates']['skills'] ?? [],
        'plugins_off' => $proposal['candidates']['plugins'] ?? [],
        'deny_servers' => $deny,
    ]);
    $settings = Write::settings($box) ?? [];
    $denied = array_column($settings['deniedMcpServers'] ?? [], 'serverName');
    $text = (string) file_get_contents($box['project'].'/'.Write::LOCAL);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($settings['skillOverrides'] ?? null)->toBe(['long-skill' => 'off'])
        ->and($settings['enabledPlugins'] ?? null)->toBe(['notes-kit@example-market' => false])
        ->and($denied)->not->toBeEmpty()
        ->and($denied)->not->toContain('design-notes')
        ->and($text)->not->toContain('alpha-skill')
        ->and($text)->not->toContain('dormant-kit')
        ->and($text)->not->toContain('mailchimp-kit')
        ->and($text)->not->toContain('true')
        ->and(sha1_file($box['home'].'/.claude/settings.json'))->toBe($userSettings)
        ->and(Write::outside($run, $box))->toBe([]);
})->group('ContextWrite', 'R18', 'AC19');
