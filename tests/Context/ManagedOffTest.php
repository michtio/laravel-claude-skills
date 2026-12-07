<?php

declare(strict_types=1);

use Michtio\LaravelClaudeSkills\Tests\Support\ContextWriteHarness as Write;

/**
 * Own tests for R18 with managed settings: an item that managed settings turn off (the
 * `managed-settings.json` file and its `managed-settings.d/*.json` drop-ins; paths from
 * https://code.claude.com/docs/en/managed-settings.md) is left out of the proposal, listed as off
 * by user or team settings, and never written. Tests point `--managed-dir` at a folder inside the
 * sandbox, so the real system path is never read.
 */

afterEach(fn () => Write::cleanup());

/**
 * Lays managed settings into the sandbox and returns the folder.
 *
 * @param array<string, array<string, mixed>> $files File name (under the folder) => settings
 */
function managed_dir(array $box, array $files): string
{
    $dir = $box['root'].'/managed';
    mkdir($dir.'/managed-settings.d', 0777, true);
    foreach ($files as $name => $settings) {
        file_put_contents($dir.'/'.$name, json_encode($settings, JSON_PRETTY_PRINT));
    }

    return $dir;
}

it('leaves what managed settings turn off out of the proposal and lists it', function () {
    $box = Write::sandbox('machine');
    Write::inventory($box);
    $dir = managed_dir($box, [
        'managed-settings.json' => ['enabledPlugins' => ['notes-kit@example-market' => false], 'skillOverrides' => ['alpha-skill' => 'off']],
        'managed-settings.d/10-mcp.json' => ['deniedMcpServers' => [['serverName' => 'figma-local']], 'disabledMcpjsonServers' => ['extra-tool']],
    ]);

    $run = Write::run($box, ['--propose', '--inventory', $box['root'].'/inventory.json', '--managed-dir', $dir]);
    $json = $run['json'] ?? [];
    $proposed = array_column(array_filter($json['servers'] ?? [], static fn (array $s): bool => $s['proposed']), 'name');

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($json['candidates']['plugins'] ?? null)->toBe([])
        ->and($json['candidates']['skills'] ?? null)->not->toContain('alpha-skill')
        ->and($proposed)->not->toContain('figma-local')
        ->and($json['off_by_higher']['plugins'] ?? null)->toBe(['dormant-kit@example-market', 'notes-kit@example-market'])
        ->and($json['off_by_higher']['skills'] ?? null)->toBe(['alpha-skill'])
        ->and($json['off_by_higher']['servers'] ?? null)->toBe(['extra-tool', 'figma-local'])
        ->and($run['changed'])->toBe([]);
})->group('ManagedOff', 'R18');

it('never writes an item managed settings turn off, even when it is chosen', function () {
    $box = Write::sandbox('machine');
    Write::inventory($box);
    $dir = managed_dir($box, [
        'managed-settings.json' => ['enabledPlugins' => ['notes-kit@example-market' => false], 'skillOverrides' => ['alpha-skill' => 'name-only']],
        'managed-settings.d/10-mcp.json' => ['deniedMcpServers' => [['serverName' => 'figma-local']]],
    ]);
    $choices = Write::json($box, 'choices.json', [
        'skills_off' => ['alpha-skill'],
        'plugins_off' => ['notes-kit@example-market'],
        'deny_servers' => [['name' => 'figma-local', 'source' => 'user']],
    ]);

    $run = Write::run($box, ['--choices', $choices, '--inventory', $box['root'].'/inventory.json', '--managed-dir', $dir]);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($run['changed'])->toBe([])
        ->and(file_exists($box['project'].'/'.Write::LOCAL))->toBeFalse()
        ->and($run['stdout'])->toContain('off by your user or team settings');
})->group('ManagedOff', 'R18');

it('ignores a drop-in that is hidden, not JSON or not a JSON object', function () {
    $box = Write::sandbox('machine');
    Write::inventory($box);
    $dir = managed_dir($box, ['managed-settings.json' => ['theme' => 'dark']]);
    file_put_contents($dir.'/managed-settings.d/.hidden.json', json_encode(['skillOverrides' => ['alpha-skill' => 'off']]));
    file_put_contents($dir.'/managed-settings.d/20-notes.txt', json_encode(['skillOverrides' => ['alpha-skill' => 'off']]));
    file_put_contents($dir.'/managed-settings.d/30-broken.json', '[1, 2');

    $run = Write::run($box, ['--propose', '--inventory', $box['root'].'/inventory.json', '--managed-dir', $dir]);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($run['json']['candidates']['skills'] ?? [])->toContain('alpha-skill')
        ->and($run['json']['off_by_higher']['skills'] ?? null)->toBe([]);
})->group('ManagedOff', 'R18');
