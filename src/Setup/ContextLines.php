<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

use Michtio\LaravelClaudeSkills\Setup\Planners\McpPlanner;

/**
 * Lines the setup prints about the project's Claude Code context. They change nothing on disk.
 *
 * - Boost's server under another name (R13): the pack's agents list Boost's tools as
 *   `mcp__laravel-boost__*`, so a `.mcp.json` server that runs `boost:mcp` under any other name
 *   is invisible to them. The line gives the rename. Boost's server is found by `boost:mcp` in
 *   its arguments, never by its name; a server already named `laravel-boost` gets no line.
 * - The `gh` offer (R20): without `gh` on this PATH the line names the install command for the
 *   platform. The setup never installs it; the `laravel-project-setup` step does, on the
 *   person's yes, on the host. Inside DDEV this PATH is the container's, so the line says to
 *   skip it when the host has `gh`.
 * - The host command of the inventory: the context scripts read the person's own Claude Code
 *   files, which a DDEV container does not see, so they run on the host.
 *
 * Proven by tests/Setup/SetupContextTest.php.
 *
 * @author michtio
 */
final class ContextLines
{
    // Constants
    // =========================================================================

    /**
     * The package's path inside a project that installed it with Composer.
     */
    public const PACKAGE_PATH = 'vendor/michtio/laravel-claude-skills';

    /**
     * The install command per platform, tried in order for Linux by the first installer on PATH.
     */
    private const LINUX_INSTALLERS = [
        'apt-get' => 'sudo apt install gh',
        'apt' => 'sudo apt install gh',
        'dnf' => 'sudo dnf install gh',
        'yum' => 'sudo yum install gh',
        'pacman' => 'sudo pacman -S github-cli',
        'zypper' => 'sudo zypper install gh',
    ];

    // Public Methods
    // =========================================================================

    /**
     * Every context line for the project, in the order they are printed.
     *
     * @return list<string>
     * @author michtio
     */
    public static function lines(Project $project): array
    {
        return array_values(array_filter([
            ...self::boostRename($project),
            self::ghOffer($project),
            self::hostCommand(),
        ]));
    }

    /**
     * One line per `.mcp.json` server that runs `boost:mcp` under a name other than `laravel-boost`.
     *
     * @return list<string>
     * @author michtio
     */
    public static function boostRename(Project $project): array
    {
        $path = $project->root.'/'.McpPlanner::PATH;
        $decoded = is_file($path) ? json_decode((string) file_get_contents($path), true) : null;
        $servers = is_array($decoded) && is_array($decoded['mcpServers'] ?? null) ? $decoded['mcpServers'] : [];
        $lines = [];

        foreach ($servers as $name => $server) {
            if ((string) $name === McpPlanner::SERVER || ! is_array($server) || ! self::runsBoost($server)) {
                continue;
            }

            $lines[] = sprintf(
                'The pack\'s agents expect Boost\'s MCP server under the name `%1$s`, and %2$s has it as `%3$s`, so they will not see Boost\'s tools. Rename `%3$s` to `%1$s` in %2$s (the setup adds its own `%1$s` entry, so delete the old one if you leave it).',
                McpPlanner::SERVER,
                McpPlanner::PATH,
                (string) $name,
            );
        }

        return $lines;
    }

    /**
     * The `gh` install offer, or null when `gh` is on PATH.
     *
     * @author michtio
     */
    public static function ghOffer(Project $project): ?string
    {
        if (self::ghOnPath()) {
            return null;
        }

        $commands = $project->usesDdev()
            ? '`brew install gh` (macOS), `sudo apt install gh` (Debian and Ubuntu) or `winget install --id GitHub.cli` (Windows)'
            : '`'.self::installCommand().'`';

        return 'No `gh` on this PATH, so the skills inventory asks GitHub for the latest pack release over plain HTTPS instead. To install it, run '.$commands.' on the machine you run Claude Code on'
            .($project->usesDdev() ? ' (this PATH is DDEV\'s container: skip this when your host has `gh`)' : '')
            .'. The setup never installs it; the laravel-project-setup step offers to, and runs the command only after your yes.';
    }

    /**
     * The one line that gives the host command of the inventory.
     *
     * @author michtio
     */
    public static function hostCommand(): string
    {
        return 'To see and trim what Claude Code loads into this project, run on the host, not inside DDEV: `python3 '.self::PACKAGE_PATH.'/scripts/skills_inventory.py --project .`; the laravel-project-setup skill proposes the trims and writes only what you say yes to.';
    }

    // Private Methods
    // =========================================================================

    /**
     * Whether an `.mcp.json` server entry runs Boost's MCP command.
     *
     * @param array<mixed> $server
     * @author michtio
     */
    private static function runsBoost(array $server): bool
    {
        $parts = is_array($server['args'] ?? null) ? $server['args'] : [];
        $parts[] = $server['command'] ?? '';

        foreach ($parts as $part) {
            if (is_string($part) && preg_match('/(^|[\s\/])boost:mcp(\s|$)/', $part) === 1) {
                return true;
            }
        }

        return false;
    }

    /**
     * Whether an executable `gh` is on this process's PATH.
     *
     * @author michtio
     */
    private static function ghOnPath(): bool
    {
        $names = PHP_OS_FAMILY === 'Windows' ? ['gh.exe', 'gh.cmd', 'gh.bat'] : ['gh'];

        foreach (explode(PATH_SEPARATOR, (string) getenv('PATH')) as $directory) {
            foreach ($names as $name) {
                if ($directory !== '' && is_file($directory.DIRECTORY_SEPARATOR.$name) && is_executable($directory.DIRECTORY_SEPARATOR.$name)) {
                    return true;
                }
            }
        }

        return false;
    }

    /**
     * The install command of the platform this process runs on.
     *
     * @author michtio
     */
    private static function installCommand(): string
    {
        if (PHP_OS_FAMILY === 'Windows') {
            return 'winget install --id GitHub.cli';
        }

        if (PHP_OS_FAMILY === 'Linux') {
            foreach (self::LINUX_INSTALLERS as $installer => $command) {
                foreach (explode(PATH_SEPARATOR, (string) getenv('PATH')) as $directory) {
                    if ($directory !== '' && is_executable($directory.'/'.$installer)) {
                        return $command;
                    }
                }
            }
        }

        return 'brew install gh';
    }
}
