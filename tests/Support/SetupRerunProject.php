<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Tests\Support;

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;

/**
 * A DDEV app the setup has run on once, for the tests of what a rerun does with the project's own changes.
 *
 * The project is a temporary copy of the `app` fixture with a MySQL development database in its `.env` (so the
 * setup writes the DDEV test-database hook), pint and pest required (so `scripts.test` has the setup's steps) and a
 * profile with `ci` on. Shared by several gate files: a helper class, never a function in one test file, so a
 * single-file run loads it. Every method only builds or reads files; the setup runs through OwnProjectFiles::run().
 */
final class SetupRerunProject
{
    /**
     * The DDEV post-start hook the setup writes (a setup-owned file the project can delete).
     */
    public const HOOK = '.ddev/config.claude-skills.yaml';

    /**
     * The file the setup records what it wrote in.
     */
    public const MANIFEST = '.ai/claude-skills-setup.json';

    /**
     * The `scripts.test` step the project removes when it edits its own script.
     */
    public const DROPPED_STEP = 'pint --test';

    /**
     * The PHPUnit pin the project removes from its `phpunit.xml`.
     */
    public const DROPPED_PIN = '        <env name="SESSION_DRIVER" value="array" force="true"/>'."\n";

    /**
     * Words that name a file as the project's own in the setup's output.
     */
    private const PROJECT_WORDS = '/project|yours|your own/i';

    /**
     * Build the project and run the setup once with `--yes`.
     *
     * Returns the project directory, the paths that run created (the manifest excluded) and the `scripts.test` steps it
     * left in composer.json.
     *
     * @param ProfileTestCase $test The Pest test case (its `project()` and `writeProfile()` are public).
     * @param array<string, mixed> $laravel Extra `laravel` profile options besides `ci`.
     * @return array{dir: string, created: list<string>, scripts: list<string>}
     */
    public static function install(object $test, array $laravel = []): array
    {
        $dir = $test->project('app', ddev: true);
        file_put_contents($dir.'/.env', "DB_CONNECTION=mysql\nDB_DATABASE=shop\n");

        $composer = json_decode((string) file_get_contents($dir.'/composer.json'), true);
        $composer['require-dev'] = ['laravel/pint' => '^1.0', 'pestphp/pest' => '^4.0'];
        self::writeComposer($dir, $composer);

        $test->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true] + $laravel]);

        $before = self::files($dir);
        [$code] = OwnProjectFiles::run($dir, ['--yes']);
        expect($code)->toBe(0);

        return [
            'dir' => $dir,
            'created' => array_values(array_diff(self::files($dir), $before, [self::MANIFEST])),
            'scripts' => self::scripts($dir),
        ];
    }

    /**
     * Write the profile again with the given `laravel` options (and `ci` on), as the owner edits it between two runs.
     *
     * @param array<string, mixed> $laravel
     */
    public static function rewriteProfile(string $dir, array $laravel = []): void
    {
        $profile = ['version' => 1, 'laravel' => ['ci' => true] + $laravel];

        file_put_contents($dir.'/'.ProfileTestCase::PROFILE, json_encode($profile, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");
    }

    /**
     * Every file under the project, as relative paths.
     *
     * @return list<string>
     */
    public static function files(string $dir): array
    {
        $found = [];
        $iterator = new \RecursiveIteratorIterator(new \RecursiveDirectoryIterator($dir, \FilesystemIterator::SKIP_DOTS));

        foreach ($iterator as $file) {
            if ($file->isFile()) {
                $found[] = substr($file->getPathname(), strlen($dir) + 1);
            }
        }

        sort($found);

        return $found;
    }

    /**
     * The `scripts.test` steps of the project's composer.json.
     *
     * @return list<string>
     */
    public static function scripts(string $dir): array
    {
        $composer = json_decode((string) file_get_contents($dir.'/composer.json'), true);

        return $composer['scripts']['test'];
    }

    /**
     * The project edits its own `composer test` script: it drops one of the setup's steps. Returns the steps it left.
     *
     * @return list<string>
     */
    public static function dropStep(string $dir): array
    {
        $composer = json_decode((string) file_get_contents($dir.'/composer.json'), true);
        $composer['scripts']['test'] = array_values(array_filter(
            $composer['scripts']['test'],
            static fn (string $step): bool => $step !== self::DROPPED_STEP,
        ));
        self::writeComposer($dir, $composer);

        return $composer['scripts']['test'];
    }

    /**
     * The project removes one of the setup's pins from its PHPUnit file, so the file differs from the setup's plan.
     * Returns the content it left.
     */
    public static function dropPin(string $dir): string
    {
        $edited = str_replace(self::DROPPED_PIN, '', (string) file_get_contents($dir.'/phpunit.xml'), $count);
        expect($count)->toBe(1);
        file_put_contents($dir.'/phpunit.xml', $edited);

        return $edited;
    }

    /**
     * Whether one line of the output holds the path and names the file as the project's own.
     */
    public static function namesAsProjects(string $output, string $path): bool
    {
        foreach (preg_split('/\R/', $output) ?: [] as $line) {
            if (str_contains($line, $path) && preg_match(self::PROJECT_WORDS, $line) === 1) {
                return true;
            }
        }

        return false;
    }

    /**
     * Whether a line of the output reports the path as written by this run (`Created <path>` or `Updated <path>`).
     */
    public static function reportsWriting(string $output, string $path): bool
    {
        return preg_match('/^(Created|Updated) '.preg_quote($path, '/').'$/m', $output) === 1;
    }

    /**
     * The path => hash map the manifest holds.
     *
     * @return array<string, string>
     */
    public static function manifest(string $dir): array
    {
        $decoded = json_decode((string) file_get_contents($dir.'/'.self::MANIFEST), true);

        return $decoded['files'] ?? [];
    }

    /**
     * @param array<string, mixed> $composer
     */
    private static function writeComposer(string $dir, array $composer): void
    {
        file_put_contents($dir.'/composer.json', json_encode($composer, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");
    }
}
