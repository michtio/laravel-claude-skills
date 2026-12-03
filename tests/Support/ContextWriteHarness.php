<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Tests\Support;

use RuntimeException;

/**
 * Harness for the gate tests of scripts/context_write.py and the setup step's skill text.
 *
 * Builds on InventoryHarness: a sandbox is a throwaway copy of the inventory fixture `main`
 * (tests/Context/fixtures/inventory/main), optionally overlaid with a directory of
 * tests/Context/fixtures/write/<overlay>/ (placeholders `__HOME__` and `__PROJECT__` in JSON
 * files are filled with the copy's real paths). The real scripts/skills_inventory.py is run on a
 * sandbox to produce the inventory file the write script reads. The write script is run with
 * `python3 -I`, cwd the project, and only HOME, CLAUDE_CONFIG_DIR and PATH in its environment.
 *
 * Every run hashes the whole sandbox and the fixture directories before and after; `outside()`
 * lists every changed path that is not one the script may write: the project's
 * `.claude/settings.local.json` (and, when it is a symlink, its target), a backup beside either,
 * and the record file `.claude/.laravel-claude-skills-context.json`.
 *
 * A helper class shared by several test files, never a function in one of them, so a single-file
 * run loads it. Nothing here touches the real home or the network.
 */
final class ContextWriteHarness
{
    /**
     * Repository root.
     */
    public const ROOT = __DIR__.'/../..';

    /**
     * Directory that holds the overlays.
     */
    public const OVERLAYS = __DIR__.'/../Context/fixtures/write';

    /**
     * The one settings file the script writes, relative to the project.
     */
    public const LOCAL = '.claude/settings.local.json';

    /**
     * The record of what the script wrote, relative to the project (plan AD6).
     */
    public const RECORD = '.claude/.laravel-claude-skills-context.json';

    /**
     * The Boost skill that carries the setup step's text.
     */
    public const SKILL = self::ROOT.'/resources/boost/skills/laravel-project-setup/SKILL.md';

    /**
     * The write script under test: scripts/context_write.py, or the file CONTEXT_WRITE_SCRIPT
     * names (a passability check runs a throwaway minimal script that way).
     */
    public static function script(): string
    {
        $override = getenv('CONTEXT_WRITE_SCRIPT');

        return is_string($override) && $override !== '' ? $override : self::ROOT.'/scripts/context_write.py';
    }

    /**
     * The skill file under test: the real one, or the file CONTEXT_WRITE_SKILL names.
     */
    public static function skill(): string
    {
        $override = getenv('CONTEXT_WRITE_SKILL');

        return is_string($override) && $override !== '' ? $override : self::SKILL;
    }

    /**
     * Copies the main inventory fixture into a fresh sandbox, then lays an overlay over it.
     *
     * @param string|null $overlay Directory name under fixtures/write, or null for the plain main machine
     *
     * @return array{root: string, home: string, project: string}
     */
    public static function sandbox(?string $overlay = null): array
    {
        $sandbox = InventoryHarness::sandbox('main');

        if ($overlay !== null) {
            exec('cp -a '.escapeshellarg(self::OVERLAYS.'/'.$overlay.'/.').' '.escapeshellarg($sandbox['root']).' 2>&1', $out, $code);
            if ($code !== 0) {
                throw new RuntimeException('could not copy overlay '.$overlay.': '.implode("\n", $out));
            }
            foreach (self::jsonFiles($sandbox['root']) as $path) {
                $text = (string) file_get_contents($path);
                if (str_contains($text, '__HOME__') || str_contains($text, '__PROJECT__')) {
                    file_put_contents($path, str_replace(['__HOME__', '__PROJECT__'], [$sandbox['home'], $sandbox['project']], $text));
                }
            }
        }

        return $sandbox;
    }

    /**
     * Removes every sandbox this process made.
     */
    public static function cleanup(): void
    {
        InventoryHarness::cleanup();
    }

    /**
     * Writes a JSON file into the sandbox root (outside home and project), so a later hash
     * includes it.
     *
     * @param array<string, mixed>|list<mixed> $data
     *
     * @return string The file's absolute path
     */
    public static function json(array $sandbox, string $name, array $data): string
    {
        $path = $sandbox['root'].'/'.$name;
        file_put_contents($path, json_encode($data === [] ? new \stdClass() : $data, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES));

        return $path;
    }

    /**
     * Runs the real inventory on the sandbox (stub gh offline) and saves its JSON as `$name` in
     * the sandbox root.
     *
     * @return array<string, mixed> The decoded inventory
     */
    public static function inventory(array $sandbox, string $name = 'inventory.json'): array
    {
        $run = InventoryHarness::run($sandbox, 'offline');
        if ($run['json'] === null) {
            throw new RuntimeException('the inventory printed no JSON object: '.$run['stderr']);
        }
        self::json($sandbox, $name, $run['json']);

        return $run['json'];
    }

    /**
     * Runs the write script.
     *
     * @param array{root: string, home: string, project: string} $sandbox
     * @param list<string> $args Arguments after `--project <root>`
     * @param array<string, string> $env Extra environment
     *
     * @return array{code: int, stdout: string, stderr: string, json: ?array<string, mixed>, changed: list<string>}
     */
    public static function run(array $sandbox, array $args, array $env = []): array
    {
        $before = [InventoryHarness::treeHash($sandbox['root']), InventoryHarness::treeHash(InventoryHarness::FIXTURES), InventoryHarness::treeHash(self::OVERLAYS)];
        $python = trim((string) shell_exec('command -v python3'));

        $process = proc_open(
            [$python, '-I', self::script(), '--project', $sandbox['project'], ...$args],
            [1 => ['pipe', 'w'], 2 => ['pipe', 'w']],
            $pipes,
            $sandbox['project'],
            array_merge([
                'HOME' => $sandbox['home'],
                'CLAUDE_CONFIG_DIR' => $sandbox['home'].'/.claude',
                'PATH' => dirname($python).':/usr/bin:/bin',
            ], $env),
        );
        $stdout = (string) stream_get_contents($pipes[1]);
        $stderr = (string) stream_get_contents($pipes[2]);
        fclose($pipes[1]);
        fclose($pipes[2]);
        $code = proc_close($process);

        $json = json_decode($stdout, true);
        $after = [InventoryHarness::treeHash($sandbox['root']), InventoryHarness::treeHash(InventoryHarness::FIXTURES), InventoryHarness::treeHash(self::OVERLAYS)];
        $changed = [];
        foreach ([$sandbox['root'], InventoryHarness::FIXTURES, self::OVERLAYS] as $i => $base) {
            foreach (array_keys(array_diff_assoc($before[$i], $after[$i]) + array_diff_assoc($after[$i], $before[$i])) as $path) {
                $changed[] = $base.$path;
            }
        }
        sort($changed);

        return ['code' => $code, 'stdout' => $stdout, 'stderr' => $stderr, 'json' => is_array($json) ? $json : null, 'changed' => $changed];
    }

    /**
     * Runs `--propose` on an inventory file already saved in the sandbox root.
     *
     * @return array{code: int, stdout: string, stderr: string, json: ?array<string, mixed>, changed: list<string>}
     */
    public static function propose(array $sandbox, string $inventory = 'inventory.json'): array
    {
        return self::run($sandbox, ['--propose', '--inventory', $sandbox['root'].'/'.$inventory]);
    }

    /**
     * Runs `--status` on an inventory file already saved in the sandbox root.
     *
     * @return array{code: int, stdout: string, stderr: string, json: ?array<string, mixed>, changed: list<string>}
     */
    public static function status(array $sandbox, string $inventory = 'inventory.json'): array
    {
        return self::run($sandbox, ['--status', '--inventory', $sandbox['root'].'/'.$inventory]);
    }

    /**
     * Saves a choices file and applies it, with the inventory file as the baseline of the record.
     *
     * @param array<string, mixed> $choices
     *
     * @return array{code: int, stdout: string, stderr: string, json: ?array<string, mixed>, changed: list<string>}
     */
    public static function apply(array $sandbox, array $choices, ?string $inventory = 'inventory.json'): array
    {
        $file = self::json($sandbox, 'choices.json', $choices);
        $args = ['--choices', $file];
        if ($inventory !== null) {
            $args[] = '--inventory';
            $args[] = $sandbox['root'].'/'.$inventory;
        }

        return self::run($sandbox, $args);
    }

    /**
     * Changed paths a run is not allowed to have made.
     *
     * Allowed: the project's settings.local.json, its symlink target when it is a link, a file
     * whose name starts with either name in the same directory (the timestamped backup), the
     * record file, and the project's `.claude` directory when the run created it.
     *
     * @param array{code: int, stdout: string, stderr: string, json: ?array<string, mixed>, changed: list<string>} $run
     *
     * @return list<string>
     */
    public static function outside(array $run, array $sandbox): array
    {
        $local = $sandbox['project'].'/'.self::LOCAL;
        $targets = [$local];
        $real = realpath($local);
        if ($real !== false) {
            $targets[] = $real;
        }

        $unexpected = [];
        foreach ($run['changed'] as $path) {
            if ($path === $sandbox['project'].'/'.self::RECORD || $path === $sandbox['project'].'/.claude') {
                continue;
            }
            foreach ($targets as $target) {
                if (dirname($path) === dirname($target) && str_starts_with(basename($path), basename($target))) {
                    continue 2;
                }
            }
            $unexpected[] = $path;
        }

        return $unexpected;
    }

    /**
     * The project's settings.local.json decoded (through a symlink), or null when absent.
     *
     * @return array<string, mixed>|null
     */
    public static function settings(array $sandbox): ?array
    {
        $path = $sandbox['project'].'/'.self::LOCAL;
        if (! is_file($path)) {
            return null;
        }
        $decoded = json_decode((string) file_get_contents($path), true);

        return is_array($decoded) ? $decoded : null;
    }

    /**
     * A decoded JSON value with the keys of every object sorted (lists keep their order), so two
     * values compare with `toBe` whatever order the script wrote keys in.
     */
    public static function canonical(mixed $value): mixed
    {
        if (! is_array($value)) {
            return $value;
        }
        $value = array_map(self::canonical(...), $value);
        if (! array_is_list($value)) {
            ksort($value);
        }

        return $value;
    }

    /**
     * Files in a directory whose name starts with a prefix, other than the prefix itself and links.
     *
     * @return list<string>
     */
    public static function siblings(string $directory, string $prefix): array
    {
        $found = [];
        foreach (scandir($directory) ?: [] as $name) {
            if ($name !== $prefix && str_starts_with($name, $prefix) && ! is_link($directory.'/'.$name)) {
                $found[] = $directory.'/'.$name;
            }
        }
        sort($found);

        return $found;
    }

    /**
     * Sorted copy of a list.
     *
     * @param list<string> $items
     *
     * @return list<string>
     */
    public static function sorted(array $items): array
    {
        sort($items);

        return array_values($items);
    }

    /**
     * Whether one line of the skill file matches every pattern (case-insensitive patterns are
     * written with the `i` flag by the caller).
     *
     * @param list<string> $patterns
     */
    public static function skillLine(array $patterns): ?int
    {
        $path = self::skill();
        if (! is_file($path)) {
            return null;
        }
        foreach (explode("\n", (string) file_get_contents($path)) as $index => $line) {
            foreach ($patterns as $pattern) {
                if (preg_match($pattern, $line) !== 1) {
                    continue 2;
                }
            }

            return $index + 1;
        }

        return null;
    }

    /**
     * Every path of JSON files under a directory, links not followed.
     *
     * @return list<string>
     */
    private static function jsonFiles(string $root): array
    {
        $paths = [];
        $iterator = new \RecursiveIteratorIterator(
            new \RecursiveDirectoryIterator($root, \RecursiveDirectoryIterator::SKIP_DOTS),
            \RecursiveIteratorIterator::SELF_FIRST,
        );
        foreach ($iterator as $info) {
            $path = $info->getPathname();
            if (! is_link($path) && $info->isFile() && str_ends_with($path, '.json')) {
                $paths[] = $path;
            }
        }

        return $paths;
    }
}
