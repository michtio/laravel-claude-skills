<?php

declare(strict_types=1);

use Michtio\LaravelClaudeSkills\Tests\Support\InventoryHarness as Scan;

/**
 * Builder-added tests for scripts/skills_inventory.py, beside the locked gate: the built-in pack
 * agent names stay in step with agents/, folded frontmatter descriptions are read whole, and a
 * server URL with credentials in it prints its host only.
 *
 * Deliberately named without the word the gate filter matches, so the gate keeps its 39 tests.
 */
afterEach(fn () => Scan::cleanup());

it('keeps the script\'s built-in pack agent names equal to the files in agents/', function () {
    $source = (string) file_get_contents(Scan::script());
    preg_match('/PACK_AGENTS = \((.*?)\)/s', $source, $block);
    preg_match_all('/"([a-z-]+)"/', $block[1] ?? '', $names);
    $files = array_map(static fn (string $path): string => basename($path, '.md'), glob(Scan::ROOT.'/agents/*.md') ?: []);
    sort($files);
    $built = $names[1];
    sort($built);

    expect($built)->not->toBeEmpty()->and($built)->toBe($files);
})->group('ContextScan');

it('reads a folded or quoted frontmatter description whole', function () {
    $sandbox = Scan::sandbox('main');
    $dir = $sandbox['home'].'/.claude/skills/folded-skill';
    mkdir($dir);
    file_put_contents($dir.'/SKILL.md', "---\nname: folded-skill\ndescription: >\n  First line\n  second line.\n---\n\nBody.\n");
    $dir = $sandbox['home'].'/.claude/skills/quoted-skill';
    mkdir($dir);
    file_put_contents($dir.'/SKILL.md', "---\nname: \"quoted-skill\"\ndescription: \"Says: hello\"\n---\n\nBody.\n");

    $json = Scan::run($sandbox)['json'] ?? [];

    expect(Scan::item($json, 'skills', 'personal', 'folded-skill')['description'])->toBe('First line second line.')
        ->and(Scan::item($json, 'skills', 'personal', 'quoted-skill')['description'])->toBe('Says: hello');
})->group('ContextScan');

it('describes a URL server by host only, dropping credentials, port, path and query', function () {
    $sandbox = Scan::sandbox('main');
    file_put_contents($sandbox['project'].'/.mcp.json', json_encode(['mcpServers' => [
        'remote' => ['type' => 'http', 'url' => 'https://user:FIXTURE-NOT-A-SECRET@host.example.test:8443/a/b?k=FIXTURE-NOT-A-SECRET'],
        'local-bin' => ['command' => '/opt/bin/runner', 'args' => ['--key', 'FIXTURE-NOT-A-SECRET']],
    ]]));

    $run = Scan::run($sandbox);

    expect(Scan::item($run['json'], 'mcp_servers', 'project', 'remote')['description'])->toBe('http: host.example.test')
        ->and(Scan::item($run['json'], 'mcp_servers', 'project', 'local-bin')['description'])->toBe('stdio: runner')
        ->and($run['stdout'])->not->toContain('FIXTURE-NOT-A-SECRET');
})->group('ContextScan');

/**
 * Installs the pack with a commit as its recorded version (no manifest version) and runs against
 * the tag stub in tests/Context/scan-stubs/tag.
 *
 * @param array<string, string> $env
 *
 * @return array{code: int, stdout: string, stderr: string, json: ?array<string, mixed>, changed: list<string>}
 */
function scan_tag_run(string $installedSha, array $env): array
{
    $sandbox = Scan::sandbox('main');
    Scan::installPack($sandbox, substr($installedSha, 0, 12), $installedSha, false);

    // The harness joins this onto fixtures/inventory/gh/, so the path climbs out to tests/Context.
    return Scan::run($sandbox, '../../../scan-stubs/tag', $env);
}

$tagSha = 'abcdefabcdefabcdefabcdefabcdefabcdefabcd';

it('does not flag a commit-versioned pack plugin that is at the commit of the latest release', function () use ($tagSha) {
    $run = scan_tag_run($tagSha, ['STUB_TAG_SHA' => $tagSha]);

    expect($run['code'])->toBe(0)->and($run['json']['stale'])->toBe([])->and($run['changed'])->toBe([]);
})->group('ContextScan');

it('flags a commit-versioned pack plugin that differs from the commit of the latest release', function () use ($tagSha) {
    $run = scan_tag_run('0123456789abcdef0123456789abcdef01234567', ['STUB_TAG_SHA' => $tagSha]);
    $stale = $run['json']['stale'] ?? [];

    expect($stale)->toHaveCount(1)
        ->and($stale[0]['kind'])->toBe('release')
        ->and($stale[0]['installed'])->toBe('0123456789ab')
        ->and($stale[0]['command'])->toBe(Scan::UPDATE_COMMAND)
        ->and($stale[0]['message'])->toContain('0123456789ab')->toContain('v1.4.0')->toContain(Scan::UPDATE_COMMAND);
})->group('ContextScan');

it('says the check was skipped when the tag lookup fails', function () use ($tagSha) {
    $run = scan_tag_run('0123456789abcdef0123456789abcdef01234567', ['STUB_TAG_SHA' => $tagSha, 'STUB_TAG_FAIL' => '1']);
    $stale = $run['json']['stale'] ?? [];

    expect($run['code'])->toBe(0)->and($stale)->toHaveCount(1)->and($stale[0]['kind'])->toBe('skipped')
        ->and($stale[0]['message'])->toContain('skipped');
})->group('ContextScan');

it('prefers the commit comparison when the recorded 12-character commit is all digits', function () use ($tagSha) {
    $run = scan_tag_run('123456789012abcdefabcdefabcdefabcdefabcd', ['STUB_TAG_SHA' => $tagSha]);
    $stale = $run['json']['stale'] ?? [];

    expect($stale)->toHaveCount(1)->and($stale[0]['kind'])->toBe('release')->and($stale[0]['installed'])->toBe('123456789012');
})->group('ContextScan');

it('says the check was skipped when the tag lookup answers a sha shorter than 12 characters', function () {
    $run = scan_tag_run('0123456789abcdef0123456789abcdef01234567', ['STUB_TAG_SHA' => 'abc']);
    $stale = $run['json']['stale'] ?? [];

    expect($stale)->toHaveCount(1)->and($stale[0]['kind'])->toBe('skipped');
})->group('ContextScan');

it('prints no environment assignment and no unknown transport word for a server', function () {
    $sandbox = Scan::sandbox('main');
    file_put_contents($sandbox['project'].'/.mcp.json', json_encode(['mcpServers' => [
        'env-first' => ['command' => 'TOKEN=abc123 /usr/bin/node', 'args' => ['server.js']],
        'env-only' => ['command' => 'TOKEN=abc123'],
        'odd-type' => ['type' => 'SECRET-TYPE-xyz', 'command' => 'node'],
        'odd-url' => ['type' => 'SECRET-TYPE-xyz', 'url' => 'https://host.example.test/mcp'],
    ]]));

    $run = Scan::run($sandbox);
    $json = $run['json'];

    expect(Scan::item($json, 'mcp_servers', 'project', 'env-first')['description'])->toBe('stdio: node')
        ->and(Scan::item($json, 'mcp_servers', 'project', 'env-only')['description'])->toBe('stdio: (command)')
        ->and(Scan::item($json, 'mcp_servers', 'project', 'odd-type')['description'])->toBe('stdio: node')
        ->and(Scan::item($json, 'mcp_servers', 'project', 'odd-url')['description'])->toBe('http: host.example.test')
        ->and($run['stdout'])->not->toContain('abc123')->not->toContain('SECRET-TYPE-xyz');
})->group('ContextScan');

/**
 * Servers of a sandbox keyed by `source|name` to their state.
 *
 * @param array<string, mixed> $json
 *
 * @return array<string, string>
 */
function scan_states(array $json): array
{
    $states = [];
    foreach ($json['mcp_servers'] ?? [] as $server) {
        $states[$server['source'].'|'.$server['name']] = $server['state'] ?? '(none)';
    }

    return $states;
}

it('marks a project server unapproved when nothing approves it, and keeps its cost positive', function () {
    $json = Scan::run(Scan::sandbox('main'))['json'];
    $states = scan_states($json);

    expect($states['project|laravel-boost'])->toBe('unapproved')
        ->and($states['user|design-notes'])->toBe('enabled')
        ->and($states['local|scratch-api'])->toBe('enabled')
        ->and($states['plugin|plugin:notes-kit:notes-index'])->toBe('enabled')
        ->and(Scan::item($json, 'mcp_servers', 'project', 'laravel-boost')['est_tokens'])->toBeGreaterThan(0);
})->group('ContextScan');

it('marks a project server enabled when enabledMcpjsonServers or enableAllProjectMcpServers approves it', function (array $settings) {
    $sandbox = Scan::sandbox('main');
    file_put_contents($sandbox['project'].'/.claude/settings.local.json', json_encode($settings));

    expect(scan_states(Scan::run($sandbox)['json'])['project|laravel-boost'])->toBe('enabled');
})->with([
    'named' => [['enabledMcpjsonServers' => ['laravel-boost']]],
    'all' => [['enableAllProjectMcpServers' => true]],
])->group('ContextScan');

it('marks a server disabled through disabledMcpjsonServers, even when it is approved', function () {
    $sandbox = Scan::sandbox('main');
    file_put_contents($sandbox['project'].'/.claude/settings.local.json', json_encode(['enableAllProjectMcpServers' => true, 'disabledMcpjsonServers' => ['laravel-boost']]));

    expect(scan_states(Scan::run($sandbox)['json'])['project|laravel-boost'])->toBe('disabled');
})->group('ContextScan');

it('marks user, plugin and local servers disabled through the project disabledMcpServers in the chosen .claude.json', function () {
    $sandbox = Scan::sandbox('main');
    $path = $sandbox['home'].'/.claude.json';
    $data = json_decode((string) file_get_contents($path), true);
    $data['projects'][$sandbox['project']]['disabledMcpServers'] = ['design-notes', 'plugin:notes-kit:notes-index', 'scratch-api'];
    file_put_contents($path, json_encode($data));

    $states = scan_states(Scan::run($sandbox)['json']);

    expect($states['user|design-notes'])->toBe('disabled')
        ->and($states['plugin|plugin:notes-kit:notes-index'])->toBe('disabled')
        ->and($states['local|scratch-api'])->toBe('disabled');
})->group('ContextScan');
