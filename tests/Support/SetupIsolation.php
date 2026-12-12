<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Tests\Support;

use Illuminate\Support\Facades\Artisan;

/**
 * Helpers for the setup's test-isolation tests: run the setup on a project copy, write project files, read the
 * PHPUnit pins it wrote and run git or a project script there.
 *
 * Shared by several test files: a helper class, never functions in one test file, so a single-file or parallel
 * run loads it.
 */
final class SetupIsolation
{
    // Constants
    // =========================================================================

    /**
     * The DDEV post-start hook the setup writes.
     */
    public const DDEV_HOOK = '.ddev/config.claude-skills.yaml';

    /**
     * The forced pins every PHPUnit file the setup writes carries.
     */
    public const STANDARD_PINS = [
        'APP_ENV' => 'testing',
        'CACHE_STORE' => 'array',
        'QUEUE_CONNECTION' => 'sync',
        'MAIL_MAILER' => 'array',
        'SESSION_DRIVER' => 'array',
        'DB_URL' => '',
    ];

    // Methods
    // =========================================================================

    /**
     * Run the command and return [exit code, output].
     *
     * @return array{0: int, 1: string}
     */
    public static function setup(string $dir, array $options = []): array
    {
        $code = Artisan::call('claude-skills:setup', ['--path' => $dir] + $options);

        return [$code, Artisan::output()];
    }

    /**
     * Write a project file, creating directories.
     */
    public static function put(string $dir, string $relative, string $content): void
    {
        if (! is_dir(dirname($dir.'/'.$relative))) {
            mkdir(dirname($dir.'/'.$relative), 0777, true);
        }
        file_put_contents($dir.'/'.$relative, $content);
    }

    /**
     * Set composer.json keys of a project copy.
     *
     * @param  array<string, mixed>  $merge  Top-level keys replaced.
     */
    public static function composer(string $dir, array $merge): void
    {
        $composer = json_decode(file_get_contents($dir.'/composer.json'), true);
        foreach ($merge as $key => $value) {
            $composer[$key] = $value;
        }
        file_put_contents($dir.'/composer.json', json_encode($composer, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");
    }

    /**
     * Parse the env elements of a PHPUnit file as name => [value, force].
     *
     * @return array<string, array{0: string, 1: string|null}>
     */
    public static function env(?string $xml): array
    {
        expect($xml)->not->toBeNull('the PHPUnit file was not written');
        $doc = simplexml_load_string($xml);
        $out = [];
        foreach ($doc->php->env ?? [] as $env) {
            $out[(string) $env['name']] = [(string) $env['value'], isset($env['force']) ? (string) $env['force'] : null];
        }

        return $out;
    }

    /**
     * Parse the server elements of a PHPUnit file as name => value.
     *
     * @return array<string, string>
     */
    public static function server(?string $xml): array
    {
        $doc = simplexml_load_string((string) $xml);
        $out = [];
        foreach ($doc->php->server ?? [] as $server) {
            $out[(string) $server['name']] = (string) $server['value'];
        }

        return $out;
    }

    /**
     * Assert the `<server name="X" value="v"/>` twin of a pin. Laravel reads $_SERVER
     * before $_ENV, so a forced env alone does not beat a variable the process
     * already has. Required for DB_URL, DB_CONNECTION, DB_DATABASE and live flags.
     */
    public static function twin(?string $xml, string $name, string $value): void
    {
        $server = self::server($xml);
        expect(array_key_exists($name, $server))->toBeTrue("no <server> twin for $name");
        expect($server[$name])->toBe($value);
    }

    /**
     * Assert a forced pin.
     */
    public static function pinned(array $env, string $name, string $value): void
    {
        expect($env)->toHaveKey($name);
        expect($env[$name])->toBe([$value, 'true']);
    }

    /**
     * Run git in a project directory.
     *
     * @return array{0: int, 1: string}
     */
    public static function git(string $dir, string $args): array
    {
        exec('git -C '.escapeshellarg($dir).' '.$args.' 2>&1', $out, $code);

        return [$code, trim(implode("\n", $out))];
    }

    /**
     * Run a project script with sh and a clean environment.
     *
     * @param  array<string, string>  $env
     * @return array{0: int, 1: string}
     */
    public static function run(string $dir, string $script, array $env = [], string $arg = ''): array
    {
        $vars = '';
        foreach ($env + ['PATH' => '/usr/bin:/bin'] as $key => $value) {
            $vars .= ' '.$key.'='.escapeshellarg($value);
        }
        exec('cd '.escapeshellarg($dir).' && env -i'.$vars.' sh '.escapeshellarg($script).($arg === '' ? '' : ' '.escapeshellarg($arg)).' 2>&1', $out, $code);

        return [$code, implode("\n", $out)];
    }
}
