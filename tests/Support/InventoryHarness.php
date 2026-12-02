<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Tests\Support;

use RecursiveDirectoryIterator;
use RecursiveIteratorIterator;

/**
 * Harness for the gate tests of scripts/skills_inventory.py.
 *
 * Builds a throwaway copy of a fixture (config dir, home, plugin cache and project under
 * tests/Context/fixtures/inventory/<name>/), fills the `__HOME__` and `__PROJECT__`
 * placeholders of its JSON files with the copy's real paths (installed_plugins.json and the
 * local-scope key of .claude.json hold absolute paths), runs the script against the copy with a
 * stub `gh` first on PATH (no network), and hashes every file before and after.
 *
 * Shared by the three inventory test files: a helper class, never a function in one test file,
 * so a single-file run loads it. Nothing here touches the real home or the network.
 */
final class InventoryHarness
{
    /**
     * Repository root.
     */
    public const ROOT = __DIR__.'/../..';

    /**
     * Directory that holds the fixtures.
     */
    public const FIXTURES = __DIR__.'/../Context/fixtures/inventory';

    /**
     * The pack's plugin id (plugin name at marketplace name).
     */
    public const PACK_ID = 'laravel-claude-skills@laravel-claude-skills';

    /**
     * The update command the stale flag must carry, verbatim from the spec (AC4).
     */
    public const UPDATE_COMMAND = 'claude plugin update laravel-claude-skills@laravel-claude-skills';

    /**
     * The head the stub `gh` reports for `develop` (matches the stub in fixtures/inventory/gh/develop).
     */
    public const DEVELOP_HEAD = 'fedcba9876543210fedcba9876543210fedcba98';

    /**
     * Sandboxes made by this process, removed by cleanup().
     *
     * @var list<string>
     */
    private static array $roots = [];

    /**
     * The script under test: scripts/skills_inventory.py, or the file INVENTORY_SCRIPT names (the
     * builder's passability check runs a throwaway copy that way).
     */
    public static function script(): string
    {
        $override = getenv('INVENTORY_SCRIPT');

        return is_string($override) && $override !== '' ? $override : self::ROOT.'/scripts/skills_inventory.py';
    }

    /**
     * Copies a fixture into a fresh directory under the real temp path and fills the placeholders.
     *
     * @param string $fixture Directory name under fixtures/inventory
     *
     * @return array{root: string, home: string, project: string}
     */
    public static function sandbox(string $fixture = 'main'): array
    {
        $root = realpath(sys_get_temp_dir()).'/inventory-'.bin2hex(random_bytes(6));
        mkdir($root, 0700);
        self::$roots[] = $root;

        exec('cp -a '.escapeshellarg(self::FIXTURES.'/'.$fixture.'/.').' '.escapeshellarg($root).' 2>&1', $out, $code);
        if ($code !== 0) {
            throw new \RuntimeException('could not copy fixture '.$fixture.': '.implode("\n", $out));
        }

        $sandbox = ['root' => $root, 'home' => $root.'/home', 'project' => $root.'/project'];
        foreach (self::files($root) as $path) {
            if (is_link($path) || ! str_ends_with($path, '.json')) {
                continue;
            }
            $text = (string) file_get_contents($path);
            if (str_contains($text, '__HOME__') || str_contains($text, '__PROJECT__')) {
                file_put_contents($path, str_replace(['__HOME__', '__PROJECT__'], [$sandbox['home'], $sandbox['project']], $text));
            }
        }

        return $sandbox;
    }

    /**
     * Removes every sandbox this process made.
     */
    public static function cleanup(): void
    {
        foreach (self::$roots as $root) {
            if (str_contains($root, '/inventory-') && is_dir($root)) {
                exec('rm -rf '.escapeshellarg($root));
            }
        }
        self::$roots = [];
    }

    /**
     * Hashes a tree: every path (files, directories, links) mapped to a content hash, a link
     * target or a directory marker, so a changed, added or removed entry shows.
     *
     * @return array<string, string>
     */
    public static function treeHash(string $root): array
    {
        $hashes = [];
        $iterator = new RecursiveIteratorIterator(
            new RecursiveDirectoryIterator($root, RecursiveDirectoryIterator::SKIP_DOTS),
            RecursiveIteratorIterator::SELF_FIRST,
        );
        foreach ($iterator as $info) {
            $path = $info->getPathname();
            $relative = substr($path, strlen($root));
            $hashes[$relative] = is_link($path)
                ? 'link:'.readlink($path)
                : (is_dir($path) ? 'dir' : 'file:'.sha1_file($path));
        }
        ksort($hashes);

        return $hashes;
    }

    /**
     * Installs the pack plugin into a sandbox: a cache directory with a manifest and one agent, an
     * installed_plugins.json record, and `true` in the user settings.
     *
     * @param array{root: string, home: string, project: string} $sandbox
     * @param string $version Recorded version: a release version, or the 12-character commit prefix
     *                        Claude Code records when the manifest has no version
     * @param string $sha Recorded git commit sha (40 characters)
     * @param bool $manifestVersion Whether the manifest carries `version` (the pack's own manifest has none)
     */
    public static function installPack(array $sandbox, string $version, string $sha, bool $manifestVersion): void
    {
        $install = $sandbox['home'].'/.claude/plugins/cache/laravel-claude-skills/laravel-claude-skills/'.$version;
        mkdir($install.'/.claude-plugin', 0777, true);
        mkdir($install.'/agents', 0777, true);

        $manifest = ['name' => 'laravel-claude-skills', 'description' => 'Agents for Laravel projects with independent gates.'];
        if ($manifestVersion) {
            $manifest['version'] = $version;
        }
        file_put_contents($install.'/.claude-plugin/plugin.json', json_encode($manifest, JSON_PRETTY_PRINT));
        file_put_contents($install.'/agents/laravel-planner.md', "---\nname: laravel-planner\ndescription: Plans a slice.\ntools: Read\n---\n\nBody.\n");

        $recordsPath = $sandbox['home'].'/.claude/plugins/installed_plugins.json';
        $records = json_decode((string) file_get_contents($recordsPath), true);
        $records['plugins'][self::PACK_ID] = [[
            'scope' => 'user',
            'installPath' => $install,
            'version' => $version,
            'installedAt' => '2026-11-20T10:00:00.000Z',
            'lastUpdated' => '2026-11-20T10:00:00.000Z',
            'gitCommitSha' => $sha,
        ]];
        file_put_contents($recordsPath, json_encode($records, JSON_PRETTY_PRINT));

        $settingsPath = $sandbox['home'].'/.claude/settings.json';
        $settings = json_decode((string) file_get_contents($settingsPath), true);
        $settings['enabledPlugins'][self::PACK_ID] = true;
        file_put_contents($settingsPath, json_encode($settings, JSON_PRETTY_PRINT));
    }

    /**
     * Runs the inventory against a sandbox.
     *
     * HOME and CLAUDE_CONFIG_DIR point into the sandbox (the config dir is <home>/.claude, the
     * default location), PATH starts with the stub `gh` of the given mode, and the project is
     * passed with --project. stdout and stderr are kept apart: stdout must be the JSON only.
     * The sandbox and the fixture directory are hashed before and after; `changed` lists every
     * path that differs (empty when the script wrote nothing).
     *
     * @param array{root: string, home: string, project: string} $sandbox
     * @param string $gh Stub mode: `offline` (every call fails), `release` or `develop`
     * @param array<string, string> $env Extra environment (STUB_GH_TAG, STUB_GH_HEAD)
     *
     * @return array{code: int, stdout: string, stderr: string, json: ?array<string, mixed>, changed: list<string>}
     */
    public static function run(array $sandbox, string $gh = 'offline', array $env = []): array
    {
        $before = [self::treeHash($sandbox['root']), self::treeHash(self::FIXTURES)];
        $python = trim((string) shell_exec('command -v python3'));
        $path = self::FIXTURES.'/gh/'.$gh.':'.dirname($python).':/usr/bin:/bin';

        $process = proc_open(
            [$python, '-I', self::script(), '--project', $sandbox['project']],
            [1 => ['pipe', 'w'], 2 => ['pipe', 'w']],
            $pipes,
            $sandbox['project'],
            array_merge([
                'HOME' => $sandbox['home'],
                'CLAUDE_CONFIG_DIR' => $sandbox['home'].'/.claude',
                'PATH' => $path,
            ], $env),
        );
        $stdout = (string) stream_get_contents($pipes[1]);
        $stderr = (string) stream_get_contents($pipes[2]);
        fclose($pipes[1]);
        fclose($pipes[2]);
        $code = proc_close($process);

        $json = json_decode($stdout, true);
        $after = [self::treeHash($sandbox['root']), self::treeHash(self::FIXTURES)];
        $changed = [];
        foreach ([0 => $sandbox['root'], 1 => self::FIXTURES] as $i => $base) {
            foreach (array_keys(array_diff_assoc($before[$i], $after[$i]) + array_diff_assoc($after[$i], $before[$i])) as $path) {
                $changed[] = $base.$path;
            }
        }

        return ['code' => $code, 'stdout' => $stdout, 'stderr' => $stderr, 'json' => is_array($json) ? $json : null, 'changed' => $changed];
    }

    /**
     * Sorted `source|name` keys of one list of the inventory.
     *
     * @param array<string, mixed> $json
     *
     * @return list<string>
     */
    public static function keys(array $json, string $list): array
    {
        $keys = array_map(
            static fn (array $item): string => $item['source'].'|'.$item['name'],
            $json[$list] ?? [],
        );
        sort($keys);

        return $keys;
    }

    /**
     * The item of a list with the given source and name, or null.
     *
     * @param array<string, mixed> $json
     *
     * @return array<string, mixed>|null
     */
    public static function item(array $json, string $list, string $source, string $name): ?array
    {
        foreach ($json[$list] ?? [] as $item) {
            if ($item['source'] === $source && $item['name'] === $name) {
                return $item;
            }
        }

        return null;
    }

    /**
     * Every path under a directory, links not followed.
     *
     * @return list<string>
     */
    private static function files(string $root): array
    {
        $paths = [];
        $iterator = new RecursiveIteratorIterator(
            new RecursiveDirectoryIterator($root, RecursiveDirectoryIterator::SKIP_DOTS),
            RecursiveIteratorIterator::SELF_FIRST,
        );
        foreach ($iterator as $info) {
            $paths[] = $info->getPathname();
        }

        return $paths;
    }
}
