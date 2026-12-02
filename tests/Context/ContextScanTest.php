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
