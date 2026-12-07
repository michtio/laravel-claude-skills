<?php

declare(strict_types=1);

use Michtio\LaravelClaudeSkills\Tests\Support\ContextWriteHarness as Write;
use Michtio\LaravelClaudeSkills\Tests\Support\InventoryHarness as Inventory;

/**
 * Gate tests for AC5 (proposal), AC6 and AC19 (read side) of the context-optimisation spec:
 * `scripts/context_write.py --propose --inventory <file>` reads the inventory
 * (scripts/skills_inventory.py output) and the user's settings, writes nothing, and prints one
 * JSON object: the skills and plugins eligible for a proposal, every MCP server the project would
 * load with its source, description, cost and kept or proposed flag, and what user settings
 * already turn off. The interface is pinned in tests/ctx-S3/CONTRACT.md.
 *
 * Runs on throwaway copies of the fixtures in tests/Context/fixtures/inventory/ and
 * tests/Context/fixtures/write/, never on the real home.
 */

afterEach(fn () => Write::cleanup());

/**
 * Writes a personal skill directory with a SKILL.md in a sandbox.
 */
function propose_personal_skill(array $box, string $name, string $description): void
{
    $dir = $box['home'].'/.claude/skills/'.$name;
    mkdir($dir, 0777, true);
    file_put_contents($dir.'/SKILL.md', "---\nname: {$name}\ndescription: {$description}\n---\n\nBody.\n");
}

it('ships the context write script', function () {
    expect(is_file(Write::script()))->toBeTrue('scripts/context_write.py must exist');
})->group('ContextWrite', 'R4', 'AC5');

it('offers the non-Laravel plugin and the unrelated personal skills, never the pack, its plugin or Boost', function () {
    $box = Write::sandbox();
    Inventory::installPack($box, '1.0.0', str_repeat('a', 40), true);
    // The pack's other own skills, installed as personal skills by a person, are still the pack's.
    propose_personal_skill($box, 'laravel-project-setup', 'The setup step.');
    propose_personal_skill($box, 'laravel-gated-build', 'Gated builds.');
    propose_personal_skill($box, 'laravel-package-verdicts', 'Package verdicts.');
    Write::inventory($box);

    $run = Write::propose($box);

    expect($run['code'])->toBe(0)
        ->and($run['json'])->toBeArray('stdout must be one JSON object, stderr was: '.$run['stderr'])
        ->and(Write::sorted($run['json']['candidates']['skills'] ?? []))->toBe(['alpha-skill', 'long-skill'])
        ->and(Write::sorted($run['json']['candidates']['plugins'] ?? []))->toBe(['notes-kit@example-market'])
        ->and($run['changed'])->toBe([]);
})->group('ContextWrite', 'R4', 'AC5');

it('sums the cost of the enabled servers only', function () {
    $box = Write::sandbox();
    $inventory = Write::inventory($box);
    $enabled = 0;
    $all = 0;
    foreach ($inventory['mcp_servers'] as $server) {
        $all += $server['est_tokens'];
        if ($server['state'] === 'enabled') {
            $enabled += $server['est_tokens'];
        }
    }
    // The main machine has one project server that is not enabled, so the two sums differ.
    expect($enabled)->toBeLessThan($all);

    $run = Write::propose($box);

    expect($run['code'])->toBe(0)
        ->and($run['json']['enabled_est_tokens'] ?? null)->toBe($enabled)
        ->and($run['changed'])->toBe([]);
})->group('ContextWrite', 'R5', 'AC6');

it('lists all six servers with source, description and cost, keeps Boost and the browser server, proposes the rest', function () {
    $box = Write::sandbox('machine');
    Write::inventory($box);

    $run = Write::propose($box);
    $servers = array_column($run['json']['servers'] ?? [], null, 'name');

    expect($run['code'])->toBe(0)
        ->and(Write::sorted(array_keys($servers)))->toBe([
            'chrome-devtools-isolated',
            'claude.ai Gmail',
            'claude.ai Linear',
            'figma-local',
            'laravel-boost',
            'plugin:notes-kit:notes-index',
        ]);

    $sources = [
        'laravel-boost' => 'project',
        'chrome-devtools-isolated' => 'user',
        'figma-local' => 'user',
        'plugin:notes-kit:notes-index' => 'plugin',
        'claude.ai Gmail' => 'claude.ai',
        'claude.ai Linear' => 'claude.ai',
    ];
    foreach ($sources as $name => $source) {
        expect($servers[$name]['source'])->toBe($source)
            ->and($servers[$name]['description'])->toBeString()->not->toBe('')
            ->and($servers[$name]['est_tokens'])->toBeInt()->toBeGreaterThan(0);
    }

    foreach (['laravel-boost', 'chrome-devtools-isolated'] as $kept) {
        expect($servers[$kept]['kept'])->toBeTrue()
            ->and($servers[$kept]['proposed'])->toBeFalse();
    }
    foreach (['figma-local', 'plugin:notes-kit:notes-index', 'claude.ai Gmail', 'claude.ai Linear'] as $proposed) {
        expect($servers[$proposed]['kept'])->toBeFalse()
            ->and($servers[$proposed]['proposed'])->toBeTrue();
    }
    expect($run['changed'])->toBe([]);
})->group('ContextWrite', 'R5', 'AC6');

it('leaves off what user settings already turn off: proposes none of it and lists it', function () {
    $box = Write::sandbox('higher');
    Write::inventory($box);

    $run = Write::propose($box);
    $json = $run['json'] ?? [];
    $proposedServers = [];
    foreach ($json['servers'] ?? [] as $server) {
        if ($server['proposed'] === true) {
            $proposedServers[] = $server['name'];
        }
    }

    expect($run['code'])->toBe(0)
        ->and(Write::sorted($json['candidates']['skills'] ?? []))->toBe(['long-skill'])
        ->and(Write::sorted($json['candidates']['plugins'] ?? []))->toBe(['notes-kit@example-market'])
        ->and($proposedServers)->not->toContain('design-notes')
        ->and($json['off_by_higher']['skills'] ?? null)->toBe(['alpha-skill'])
        ->and(Write::sorted($json['off_by_higher']['plugins'] ?? []))->toBe(['dormant-kit@example-market', 'mailchimp-kit@example-market'])
        ->and($json['off_by_higher']['servers'] ?? null)->toBe(['design-notes'])
        ->and($run['changed'])->toBe([]);
})->group('ContextWrite', 'R18', 'AC19');

it('treats every user skill setting that is not on as off by user settings', function (string $value) {
    $box = Write::sandbox();
    $path = $box['home'].'/.claude/settings.json';
    $settings = json_decode((string) file_get_contents($path), true);
    $settings['skillOverrides'] = ['alpha-skill' => $value];
    file_put_contents($path, json_encode($settings, JSON_PRETTY_PRINT));
    Write::inventory($box);

    $run = Write::propose($box);

    expect($run['code'])->toBe(0)
        ->and(Write::sorted($run['json']['candidates']['skills'] ?? []))->toBe(['long-skill'])
        ->and($run['json']['off_by_higher']['skills'] ?? null)->toBe(['alpha-skill'])
        ->and($run['changed'])->toBe([]);
})->with(['off', 'user-invocable-only', 'name-only'])->group('ContextWrite', 'R18', 'AC19');

it('treats a server the user settings disable from .mcp.json as off by user settings', function () {
    $box = Write::sandbox();
    file_put_contents($box['project'].'/.mcp.json', json_encode(['mcpServers' => [
        'laravel-boost' => ['command' => 'php', 'args' => ['artisan', 'boost:mcp']],
        'extra-tool' => ['command' => 'node', 'args' => ['extra.js']],
    ]]));
    $path = $box['home'].'/.claude/settings.json';
    $settings = json_decode((string) file_get_contents($path), true);
    $settings['disabledMcpjsonServers'] = ['extra-tool'];
    file_put_contents($path, json_encode($settings, JSON_PRETTY_PRINT));
    Write::inventory($box);

    $run = Write::propose($box);
    $proposed = [];
    foreach ($run['json']['servers'] ?? [] as $server) {
        if ($server['proposed'] === true) {
            $proposed[] = $server['name'];
        }
    }

    expect($run['code'])->toBe(0)
        ->and($proposed)->not->toContain('extra-tool')
        ->and($run['json']['off_by_higher']['servers'] ?? null)->toBe(['extra-tool'])
        ->and($run['changed'])->toBe([]);
})->group('ContextWrite', 'R18', 'AC19');
