<?php

declare(strict_types=1);

/**
 * The setup recognizes its own earlier `.mcp.json` entry for a package (no `APP_DEBUG=true`
 * prefix) and replaces it with a note, never as a hand edit.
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
    'host package' => [false, 'php', ['vendor/bin/testbench', 'boost:mcp']],
    'DDEV package' => [true, 'ddev', ['exec', 'php', 'vendor/bin/testbench', 'boost:mcp']],
])->group('R4', 'R8');

it('still reports another custom package entry as edited by hand', function () {
    $dir = $this->project('package');
    earlierMcpWrite($dir, 'php', ['vendor/bin/testbench', 'boost:mcp', '--verbose']);

    [, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain('edited by hand: .mcp.json')
        ->and($output)->not->toContain('earlier package entry');
})->group('R4', 'R8');

it('writes the prefixed entry for a package', function (bool $ddev, string $command, array $args) {
    $dir = $this->applied('package', ['version' => 1], ddev: $ddev);

    expect($this->boostServer($dir))->toBe(['command' => $command, 'args' => $args]);
})->with([
    'host package' => [false, 'env', ['APP_DEBUG=true', 'php', 'vendor/bin/testbench', 'boost:mcp']],
    'DDEV package' => [true, 'ddev', ['exec', 'env', 'APP_DEBUG=true', 'php', 'vendor/bin/testbench', 'boost:mcp']],
])->group('R4', 'R8');
