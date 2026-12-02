<?php

declare(strict_types=1);

use Michtio\LaravelClaudeSkills\Tests\Support\InventoryHarness as Inventory;

/**
 * Gate tests for AC1 and AC2 (context-optimisation R1): scripts/skills_inventory.py lists, from
 * what is installed, the personal skills, project skills (Boost's copies), enabled plugins with
 * their skills, agents and servers, user and project agents, MCP servers (user and local scope in
 * ~/.claude.json, the project's .mcp.json, plugin servers) and the claude.ai connectors, each with
 * source, name, description and estimated cost; lists nothing that is not installed; survives an
 * unreadable ~/.claude.json or a broken plugin manifest naming what it could not read; and writes
 * nothing.
 *
 * Runs on throwaway copies of the fixtures in tests/Context/fixtures/inventory/ (config dir, home,
 * plugin cache, project, stub gh), never on the real home. The JSON shape, the source words and
 * the description and cost rules are pinned in tests/ctx-S2/CONTRACT.md and in the constants below.
 */

const INVENTORY_LISTS = ['skills', 'plugins', 'agents', 'mcp_servers', 'connectors', 'doubles', 'stale', 'unreadable'];

const INVENTORY_SECRET = 'FIXTURE-NOT-A-SECRET';

afterEach(fn () => Inventory::cleanup());

/**
 * Runs the inventory on a fresh copy of the main fixture and returns the result.
 *
 * @return array{code: int, stdout: string, stderr: string, json: ?array<string, mixed>, changed: list<string>}
 */
function inventory_main(): array
{
    return Inventory::run(Inventory::sandbox('main'));
}

it('ships the inventory script', function () {
    expect(is_file(Inventory::script()))
        ->toBeTrue('scripts/skills_inventory.py must exist');
})->group('Inventory', 'R1', 'AC1');

it('prints one JSON object with the eight lists and exits 0', function () {
    $run = inventory_main();

    expect($run['code'])->toBe(0)
        ->and($run['json'])->toBeArray('stdout must be one JSON object, stderr was: '.$run['stderr']);
    foreach (INVENTORY_LISTS as $list) {
        expect($run['json'])->toHaveKey($list)
            ->and($run['json'][$list])->toBeArray();
    }
})->group('Inventory', 'R1', 'AC1');

it('lists personal, project and plugin skills and nothing else', function () {
    $json = inventory_main()['json'] ?? [];

    expect(Inventory::keys($json, 'skills'))->toBe([
        'personal|alpha-skill',
        'personal|laravel-pitfalls',
        'personal|long-skill',
        'plugin|notes-kit:outline',
        'plugin|notes-kit:summarize',
        'project|laravel-gated-build',
        'project|laravel-package-verdicts',
        'project|laravel-pitfalls',
    ]);
})->group('Inventory', 'R1', 'AC1');

it('lists the enabled plugin and not the one that is switched off', function () {
    $json = inventory_main()['json'] ?? [];

    expect(Inventory::keys($json, 'plugins'))->toBe(['user|notes-kit'])
        ->and(Inventory::item($json, 'plugins', 'user', 'notes-kit'))
        ->toMatchArray([
            'plugin_id' => 'notes-kit@example-market',
            'version' => '2.0.1',
            'description' => 'Note taking helpers: summaries, outlines and an archivist.',
        ]);
})->group('Inventory', 'R1', 'AC1');

it('lists user, project and plugin agents with the plugin prefix on plugin agents', function () {
    $json = inventory_main()['json'] ?? [];

    expect(Inventory::keys($json, 'agents'))->toBe([
        'plugin|notes-kit:archivist',
        'project|laravel-reviewer',
        'user|laravel-builder',
        'user|notes-helper',
    ])->and(Inventory::item($json, 'agents', 'plugin', 'notes-kit:archivist')['plugin_id'])
        ->toBe('notes-kit@example-market');
})->group('Inventory', 'R1', 'AC1');

it('lists user, local, project and plugin servers, and not another project\'s local server', function () {
    $json = inventory_main()['json'] ?? [];

    expect(Inventory::keys($json, 'mcp_servers'))->toBe([
        'local|scratch-api',
        'plugin|plugin:notes-kit:notes-index',
        'project|laravel-boost',
        'user|design-notes',
    ]);
})->group('Inventory', 'R1', 'AC1');

it('lists the claude.ai connectors by display name', function () {
    $json = inventory_main()['json'] ?? [];

    expect(Inventory::keys($json, 'connectors'))->toBe([
        'claude.ai|claude.ai Gmail',
        'claude.ai|claude.ai Linear',
    ]);
})->group('Inventory', 'R1', 'AC1');

it('gives every item of the five item lists a source, name, description, cost and plugin id', function () {
    $json = inventory_main()['json'] ?? [];

    $count = 0;
    foreach (['skills', 'plugins', 'agents', 'mcp_servers', 'connectors'] as $list) {
        foreach ($json[$list] ?? [] as $item) {
            $count++;
            expect($item)->toHaveKeys(['source', 'name', 'description', 'est_tokens', 'plugin_id'], $list)
                ->and($item['source'])->toBeString()->not->toBe('')
                ->and($item['name'])->toBeString()->not->toBe('')
                ->and($item['description'])->toBeString()->not->toBe('')
                ->and($item['est_tokens'])->toBeInt()->toBeGreaterThan(0);
            if ($item['source'] === 'plugin' || $list === 'plugins') {
                expect($item['plugin_id'])->toBeString()->toContain('@');
            } else {
                expect($item['plugin_id'])->toBeNull();
            }
        }
    }

    expect($count)->toBe(8 + 1 + 4 + 4 + 2);
})->group('Inventory', 'R1', 'AC1');

it('reads each description from the frontmatter, through a link too', function () {
    $json = inventory_main()['json'] ?? [];

    expect(Inventory::item($json, 'skills', 'personal', 'alpha-skill')['description'])
        ->toBe('Counts the words in a short note.')
        ->and(Inventory::item($json, 'skills', 'personal', 'laravel-pitfalls')['description'])
        ->toBe('Known Laravel pitfalls and how to avoid them.')
        ->and(Inventory::item($json, 'skills', 'plugin', 'notes-kit:summarize')['description'])
        ->toBe('Summarizes a note in three lines.')
        ->and(Inventory::item($json, 'agents', 'user', 'notes-helper')['description'])
        ->toBe('Tidies meeting notes.');
})->group('Inventory', 'R1', 'AC1');

it('estimates a skill as name plus description characters divided by four, capped at 1,536 characters', function () {
    $json = inventory_main()['json'] ?? [];

    // alpha-skill: 11 name characters + 33 description characters = 44, divided by 4.
    expect(Inventory::item($json, 'skills', 'personal', 'alpha-skill')['est_tokens'])->toBe(11)
        // long-skill: the description alone is 1,799 characters, so the cap of 1,536 applies: 384.
        ->and(Inventory::item($json, 'skills', 'personal', 'long-skill')['est_tokens'])->toBe(384);
})->group('Inventory', 'R1', 'AC1');

it('describes a server by its transport and command or host only, with the plan estimates', function () {
    $json = inventory_main()['json'] ?? [];

    expect(Inventory::item($json, 'mcp_servers', 'user', 'design-notes'))
        ->toMatchArray(['description' => 'stdio: node', 'est_tokens' => 1000])
        ->and(Inventory::item($json, 'mcp_servers', 'local', 'scratch-api')['description'])
        ->toBe('http: api.example.test')
        ->and(Inventory::item($json, 'connectors', 'claude.ai', 'claude.ai Gmail')['est_tokens'])
        ->toBe(350)
        ->and(Inventory::item($json, 'connectors', 'claude.ai', 'claude.ai Gmail')['description'])
        ->toContain('ever connected');
})->group('Inventory', 'R1', 'AC1');

it('never prints a server argument, header, query string or environment value', function () {
    $run = inventory_main();

    expect($run['stdout'])->not->toBe('')
        ->not->toContain(INVENTORY_SECRET);
})->group('Inventory', 'R1', 'AC1');

it('has nothing to flag on the main fixture: no stale plugin, nothing unreadable', function () {
    $json = inventory_main()['json'] ?? [];

    expect($json['stale'] ?? null)->toBe([])
        ->and($json['unreadable'] ?? null)->toBe([]);
})->group('Inventory', 'R1', 'AC1');

it('reads .claude.json from inside a custom CLAUDE_CONFIG_DIR and ignores the home one', function () {
    $sandbox = Inventory::sandbox('main');
    $custom = $sandbox['home'].'/.claude-custom';
    mkdir($custom);
    file_put_contents($custom.'/.claude.json', json_encode([
        'mcpServers' => ['custom-user' => ['type' => 'stdio', 'command' => 'node']],
        'projects' => [$sandbox['project'] => ['mcpServers' => ['custom-local' => ['type' => 'http', 'url' => 'https://custom.example.test/mcp']]]],
        'claudeAiMcpEverConnected' => ['claude.ai Notion'],
    ]));

    // <home>/.claude.json still holds design-notes, scratch-api and two connectors: the decoy.
    $run = Inventory::run($sandbox, 'offline', ['CLAUDE_CONFIG_DIR' => $custom]);
    $json = $run['json'] ?? [];

    expect($run['code'])->toBe(0)
        ->and(Inventory::keys($json, 'mcp_servers'))->toBe(['local|custom-local', 'project|laravel-boost', 'user|custom-user'])
        ->and(Inventory::keys($json, 'connectors'))->toBe(['claude.ai|claude.ai Notion'])
        ->and($json['unreadable'] ?? null)->toBe([])
        ->and($run['changed'])->toBe([]);
})->group('Inventory', 'R1', 'AC1');

it('lists plugins enabled in the user, project and local settings, with local above project above user', function () {
    $json = Inventory::run(Inventory::sandbox('scopes'))['json'] ?? [];

    // u-kit is enabled in the user settings and set false in the local settings: not listed.
    expect(Inventory::keys($json, 'plugins'))->toBe(['local|l-kit', 'project|p-kit'])
        ->and(Inventory::keys($json, 'skills'))->toBe(['plugin|l-kit:lskill', 'plugin|p-kit:pskill'])
        // p-kit declares its server inline in plugin.json.
        ->and(Inventory::keys($json, 'mcp_servers'))->toBe(['plugin|plugin:p-kit:p-server']);
})->group('Inventory', 'R1', 'AC1');

it('lists everything else and exits 0 when ~/.claude.json is unreadable, naming the file', function () {
    $sandbox = Inventory::sandbox('main');
    file_put_contents($sandbox['home'].'/.claude.json', '{"mcpServers": {');

    $run = Inventory::run($sandbox);
    $json = $run['json'] ?? [];

    expect($run['code'])->toBe(0)
        ->and($json)->not->toBe([])
        ->and(Inventory::keys($json, 'skills'))->toHaveCount(8)
        ->and(Inventory::keys($json, 'agents'))->toHaveCount(4)
        ->and(Inventory::keys($json, 'plugins'))->toBe(['user|notes-kit'])
        // The project's .mcp.json and the plugin server do not need ~/.claude.json.
        ->and(Inventory::keys($json, 'mcp_servers'))->toBe(['plugin|plugin:notes-kit:notes-index', 'project|laravel-boost'])
        ->and($json['unreadable'])->toHaveCount(1)
        ->and($json['unreadable'][0])->toHaveKeys(['path', 'reason'])
        ->and($json['unreadable'][0]['path'])->toEndWith('/home/.claude.json')
        ->and($json['unreadable'][0]['reason'])->toBeString()->not->toBe('');
})->group('Inventory', 'R1', 'AC2');

it('lists everything else and exits 0 when a plugin manifest is broken, naming the manifest', function () {
    $sandbox = Inventory::sandbox('main');
    $install = $sandbox['home'].'/.claude/plugins/cache/example-market/broken-kit/1.0.0';
    mkdir($install.'/.claude-plugin', 0777, true);
    file_put_contents($install.'/.claude-plugin/plugin.json', '{"name": "broken-kit", ');
    $records = json_decode((string) file_get_contents($sandbox['home'].'/.claude/plugins/installed_plugins.json'), true);
    $records['plugins']['broken-kit@example-market'] = [[
        'scope' => 'user', 'installPath' => $install, 'version' => '1.0.0', 'gitCommitSha' => str_repeat('3', 40),
    ]];
    file_put_contents($sandbox['home'].'/.claude/plugins/installed_plugins.json', json_encode($records));
    $settings = json_decode((string) file_get_contents($sandbox['home'].'/.claude/settings.json'), true);
    $settings['enabledPlugins']['broken-kit@example-market'] = true;
    file_put_contents($sandbox['home'].'/.claude/settings.json', json_encode($settings));

    $run = Inventory::run($sandbox);
    $json = $run['json'] ?? [];

    expect($run['code'])->toBe(0)
        ->and($json)->not->toBe([])
        ->and(Inventory::item($json, 'plugins', 'user', 'notes-kit'))->not->toBeNull()
        ->and(Inventory::item($json, 'skills', 'plugin', 'notes-kit:summarize'))->not->toBeNull()
        ->and(Inventory::keys($json, 'skills'))->toContain('personal|alpha-skill', 'project|laravel-pitfalls')
        ->and(Inventory::keys($json, 'mcp_servers'))->toContain('user|design-notes', 'project|laravel-boost')
        ->and($json['unreadable'])->toHaveCount(1)
        ->and($json['unreadable'][0]['path'])->toEndWith('/broken-kit/1.0.0/.claude-plugin/plugin.json');
})->group('Inventory', 'R1', 'AC2');

it('writes no file: every file of the sandbox and of the fixtures hashes the same after a run with both defects', function () {
    $sandbox = Inventory::sandbox('main');
    file_put_contents($sandbox['home'].'/.claude.json', 'not json at all');
    $install = $sandbox['home'].'/.claude/plugins/cache/example-market/broken-kit/1.0.0';
    mkdir($install.'/.claude-plugin', 0777, true);
    file_put_contents($install.'/.claude-plugin/plugin.json', '{"name": ');
    $records = json_decode((string) file_get_contents($sandbox['home'].'/.claude/plugins/installed_plugins.json'), true);
    $records['plugins']['broken-kit@example-market'] = [[
        'scope' => 'user', 'installPath' => $install, 'version' => '1.0.0', 'gitCommitSha' => str_repeat('3', 40),
    ]];
    file_put_contents($sandbox['home'].'/.claude/plugins/installed_plugins.json', json_encode($records));
    $settings = json_decode((string) file_get_contents($sandbox['home'].'/.claude/settings.json'), true);
    $settings['enabledPlugins']['broken-kit@example-market'] = true;
    file_put_contents($sandbox['home'].'/.claude/settings.json', json_encode($settings));

    $run = Inventory::run($sandbox);

    expect($run['code'])->toBe(0)
        ->and($run['json'])->toBeArray()
        ->and($run['changed'])->toBe([]);
})->group('Inventory', 'R1', 'AC2');

it('writes no file on the clean fixtures either', function () {
    $run = inventory_main();

    expect($run['code'])->toBe(0)
        ->and($run['json'])->toBeArray()
        ->and($run['changed'])->toBe([]);
})->group('Inventory', 'R1', 'AC2');
