<?php

declare(strict_types=1);

/**
 * The setup recognizes its own earlier `.mcp.json` entries for a package and replaces them
 * with a note, never as a hand edit, unless the state shows a later deliberate edit.
 *
 * Requirements R4, R8. Skills-gaps row 302: the package runner forms gained the
 * `env APP_DEBUG=true` prefix, so every package set up before it carries the old entry.
 * Builder-written under G3 (S11e).
 */

use Michtio\LaravelClaudeSkills\Setup\Project;

/**
 * Write a .mcp.json with only the laravel-boost entry.
 *
 * @param list<string> $args
 */
function earlierMcpWrite(string $dir, string $command, array $args): void
{
    file_put_contents($dir.'/.mcp.json', json_encode(['mcpServers' => ['laravel-boost' => ['command' => $command, 'args' => $args]]], JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");
}

it('replaces the earlier package entry with a note, not as a hand edit', function (bool $ddev, string $command, array $args) {
    $dir = $this->project('package', ddev: $ddev);
    earlierMcpWrite($dir, $command, $args);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('earlier package entry')
        ->and($output)->toContain(Project::PACKAGE_ENV)
        ->and($output)->not->toContain('edited by hand: .mcp.json');
})->with([
    'host package, unprefixed' => [false, 'php', ['vendor/bin/testbench', 'boost:mcp']],
    'host package, env command' => [false, 'env', ['APP_DEBUG=true', 'php', 'vendor/bin/testbench', 'boost:mcp']],
    'DDEV package' => [true, 'ddev', ['exec', 'php', 'vendor/bin/testbench', 'boost:mcp']],
])->group('R4', 'R8');

it('asks for confirmation when the state records another earlier entry than the file holds', function () {
    $dir = $this->applied('package', ['version' => 1]);
    earlierMcpWrite($dir, 'env', ['APP_DEBUG=true', 'php', 'vendor/bin/testbench', 'boost:mcp']);
    $statePath = $dir.'/.ai/claude-skills-setup.json';
    $state = json_decode((string) file_get_contents($statePath), true);
    $state['files']['.mcp.json'] = 'sha256:'.hash('sha256', (string) json_encode(['command' => 'php', 'args' => ['vendor/bin/testbench', 'boost:mcp']], JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
    file_put_contents($statePath, json_encode($state, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('edited by hand: .mcp.json')
        ->and($output)->not->toContain('earlier package entry');
})->group('R4', 'R8');

it('still reports another custom package entry as edited by hand', function () {
    $dir = $this->project('package');
    earlierMcpWrite($dir, 'php', ['vendor/bin/testbench', 'boost:mcp', '--verbose']);

    [, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain('edited by hand: .mcp.json')
        ->and($output)->not->toContain('earlier package entry');
})->group('R4', 'R8');

it('writes the APP_DEBUG entry for a package', function (bool $ddev, array $entry) {
    $dir = $this->applied('package', ['version' => 1], ddev: $ddev);

    expect($this->boostServer($dir))->toBe($entry);
})->with([
    'host package' => [false, ['command' => 'php', 'args' => ['vendor/bin/testbench', 'boost:mcp'], 'env' => ['APP_DEBUG' => 'true']]],
    'DDEV package' => [true, ['command' => 'ddev', 'args' => ['exec', 'env', 'APP_DEBUG=true', 'php', 'vendor/bin/testbench', 'boost:mcp']]],
])->group('R4', 'R8');

it('owns env.APP_DEBUG of the host package entry: a changed value is a hand edit', function () {
    $dir = $this->applied('package', ['version' => 1]);
    earlierMcpWrite($dir, 'php', ['vendor/bin/testbench', 'boost:mcp']);
    $config = json_decode((string) file_get_contents($dir.'/.mcp.json'), true);
    $config['mcpServers']['laravel-boost']['env'] = ['APP_DEBUG' => 'false'];
    file_put_contents($dir.'/.mcp.json', json_encode($config, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('edited by hand: .mcp.json');
})->group('R4', 'R8');

it('fingerprints env.APP_DEBUG: an earlier record with a changed APP_DEBUG still asks for confirmation', function () {
    $dir = $this->applied('package', ['version' => 1]);
    file_put_contents($dir.'/.mcp.json', json_encode(['mcpServers' => ['laravel-boost' => ['command' => 'php', 'args' => ['vendor/bin/testbench', 'boost:mcp'], 'env' => ['APP_DEBUG' => 'false']]]], JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");
    $statePath = $dir.'/.ai/claude-skills-setup.json';
    $state = json_decode((string) file_get_contents($statePath), true);
    $state['files']['.mcp.json'] = 'sha256:'.hash('sha256', (string) json_encode(['command' => 'php', 'args' => ['vendor/bin/testbench', 'boost:mcp']], JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
    file_put_contents($statePath, json_encode($state, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('edited by hand: .mcp.json');
})->group('R4', 'R8');
