<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup\Planners;

use Michtio\LaravelClaudeSkills\Setup\JsonFile;
use Michtio\LaravelClaudeSkills\Setup\PlannedFile;
use Michtio\LaravelClaudeSkills\Setup\Project;
use Michtio\LaravelClaudeSkills\Setup\SetupException;
use Michtio\LaravelClaudeSkills\Setup\SetupState;
use stdClass;

/**
 * Points the laravel-boost entry in .mcp.json at the project's runner.
 *
 * Only that entry is owned: other servers and keys stay as they are. Boost's own
 * `boost:install --mcp` writes `php artisan boost:mcp` there, which does not start
 * inside DDEV and does not exist in a Testbench package; the entry written here
 * runs `boost:mcp` through `ddev exec php` and through `vendor/bin/testbench` for
 * packages, with APP_DEBUG=true (Project::PACKAGE_ENV) in a package: `ddev exec env`
 * on DDEV, the entry's `env` map on the host, where `env.APP_DEBUG` is owned too and
 * every other `env` key stays. A package entry in one of the setup's earlier forms
 * (no prefix, or a host `"command": "env"`) is recognized as the setup's own and
 * replaced with a note, never reported as a hand edit, when the state records no
 * fingerprint or that earlier entry's; any other record (the current entry's, after a
 * revert, included) means a later deliberate edit, which asks for confirmation as usual.
 *
 * Only `command` and `args` of that entry (and a host package's `env.APP_DEBUG`)
 * are owned and fingerprinted; every other key is kept. JSON is written pretty
 * printed with slashes and Unicode unescaped, in the file's existing indentation,
 * and the file is left byte for byte as it is when the owned part already matches.
 *
 * An exact Boost default entry (only command and args) gets a "reset by
 * boost:install" note; any other entry that differs from what the setup recorded,
 * or a custom entry the setup has no record of, is reported as edited by hand.
 *
 * @author michtio
 */
final class McpPlanner implements Planner
{
    // Constants
    // =========================================================================

    /**
     * Path of the MCP configuration Claude Code reads.
     */
    public const PATH = '.mcp.json';

    /**
     * Name of Boost's MCP server entry.
     */
    public const SERVER = 'laravel-boost';

    // Public Methods
    // =========================================================================

    /**
     * Plan .mcp.json with the laravel-boost entry for the project's runner and kind.
     *
     * @throws SetupException When .mcp.json exists but is not a JSON object with an mcpServers object.
     * @author michtio
     */
    public function plan(Project $project): PlannedFile
    {
        $current = PlannedFile::read($project->root, self::PATH);
        $config = $this->decode($current);
        $wanted = $project->boostMcpServer();
        $entry = $config->mcpServers->{self::SERVER} ?? null;
        $existing = $entry === null ? null : json_decode((string) json_encode($entry), true);

        if ($existing !== null && ! is_array($existing)) {
            $existing = ['value' => $existing];
        }

        $owned = $existing === null ? null : self::owned($existing, $wanted);

        if ($owned == $wanted && $current !== null) {
            $desired = $current;
        } else {
            // Only command, args and the wanted env keys are owned: every other key of the entry stays.
            if (! $entry instanceof stdClass) {
                $entry = new stdClass();
            }

            $entry->command = $wanted['command'];
            $entry->args = $wanted['args'];

            if (isset($wanted['env'])) {
                $env = isset($entry->env) && $entry->env instanceof stdClass ? $entry->env : new stdClass();

                foreach ($wanted['env'] as $name => $value) {
                    $env->{$name} = $value;
                }

                $entry->env = $env;
            }

            $config->mcpServers->{self::SERVER} = $entry;
            $desired = JsonFile::encode($config, $current);
        }

        return new PlannedFile(
            self::PATH,
            $current,
            $desired,
            $owned === null ? null : JsonFile::fingerprint($owned),
            JsonFile::fingerprint($wanted),
            true,
            match (true) {
                $existing === null || $owned == $wanted => null,
                $this->isBoostDefault($existing) => 'boost:install reset the laravel-boost entry to its own default; setting it back to the runner',
                self::isEarlierPackageEntry($project, $existing, $wanted) => 'the setup\'s earlier package entry starts Boost without its commands in a package with a config/ directory, or not on Windows; setting '.Project::PACKAGE_ENV,
                default => null,
            },
        );
    }

    // Private Methods
    // =========================================================================

    /**
     * Decode .mcp.json, with an mcpServers object (created when absent).
     *
     * @throws SetupException When the file is not a JSON object with an mcpServers object.
     * @author michtio
     */
    private function decode(?string $content): stdClass
    {
        $config = JsonFile::decode(self::PATH, $content);

        if (! isset($config->mcpServers)) {
            $config->mcpServers = new stdClass();
        }

        if (! $config->mcpServers instanceof stdClass) {
            throw new SetupException(self::PATH.' has an mcpServers value that is not an object. Fix it by hand and run the setup again; nothing was written.');
        }

        return $config;
    }

    /**
     * The owned part of an existing entry: `command`, `args` and, when the wanted entry
     * has an `env` map, those keys of the existing `env`.
     *
     * @param array<mixed> $existing
     * @param array{command: string, args: list<string>, env?: array<string, string>} $wanted
     * @return array<string, mixed>
     * @author michtio
     */
    private static function owned(array $existing, array $wanted): array
    {
        $owned = ['command' => $existing['command'] ?? null, 'args' => $existing['args'] ?? null];

        if (isset($wanted['env'])) {
            $env = is_array($existing['env'] ?? null) ? $existing['env'] : [];
            $owned['env'] = array_map(static fn (string $name): mixed => $env[$name] ?? null, array_combine(array_keys($wanted['env']), array_keys($wanted['env'])));
        }

        return $owned;
    }

    /**
     * The `command` and `args` the setup wrote for a package before APP_DEBUG=true was
     * set the current way: on DDEV the unprefixed entry, on the host the unprefixed one
     * and the `"command": "env"` one.
     *
     * @return list<array{command: string, args: list<string>}>
     * @author michtio
     */
    private static function earlierPackageEntries(Project $project): array
    {
        if (! $project->isPackage()) {
            return [];
        }

        if ($project->usesDdev()) {
            return [['command' => 'ddev', 'args' => ['exec', 'php', 'vendor/bin/testbench', 'boost:mcp']]];
        }

        return [
            ['command' => 'php', 'args' => ['vendor/bin/testbench', 'boost:mcp']],
            ['command' => 'env', 'args' => [Project::PACKAGE_ENV, 'php', 'vendor/bin/testbench', 'boost:mcp']],
        ];
    }

    /**
     * Whether an existing entry is one of the setup's earlier package entries (by its
     * `command` and `args`, the part those runs owned, with none of the owned `env`
     * keys set) and the state records nothing or that entry's fingerprint: any other
     * record, the current entry's included (a revert to the old entry), is a later
     * deliberate edit.
     *
     * @param array<mixed> $existing
     * @param array{command: string, args: list<string>, env?: array<string, string>} $wanted
     * @author michtio
     */
    private static function isEarlierPackageEntry(Project $project, array $existing, array $wanted): bool
    {
        $commandArgs = ['command' => $existing['command'] ?? null, 'args' => $existing['args'] ?? null];

        if (! in_array($commandArgs, self::earlierPackageEntries($project), false)) {
            return false;
        }

        // The earlier entries set no owned env key: one that holds a value is a later edit of the current entry.
        $env = is_array($existing['env'] ?? null) ? $existing['env'] : [];

        foreach (array_keys($wanted['env'] ?? []) as $name) {
            if (array_key_exists($name, $env)) {
                return false;
            }
        }

        $recorded = SetupState::load($project->root)->recorded(self::PATH);

        return $recorded === null || $recorded === JsonFile::fingerprint($commandArgs);
    }

    /**
     * Whether an entry is exactly one Boost's own installer writes: only command and
     * args, php (or an absolute php binary), WSL or Sail, starting `artisan boost:mcp`.
     *
     * @param array<mixed> $entry
     * @author michtio
     */
    private function isBoostDefault(array $entry): bool
    {
        $keys = array_keys($entry);
        sort($keys);

        if ($keys !== ['args', 'command']) {
            return false;
        }

        $command = is_string($entry['command'] ?? null) ? basename(str_replace('\\', '/', $entry['command'])) : '';
        $args = is_array($entry['args'] ?? null) ? array_values($entry['args']) : [];
        $count = count($args);

        if ($count < 2 || $args[$count - 1] !== 'boost:mcp' || ! is_string($args[$count - 2])) {
            return false;
        }

        $runsArtisan = basename(str_replace('\\', '/', $args[$count - 2])) === 'artisan';

        return $runsArtisan && (str_starts_with($command, 'php') || $command === 'wsl.exe' || $command === 'sail');
    }
}
