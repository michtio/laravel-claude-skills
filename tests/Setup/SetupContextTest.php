<?php

declare(strict_types=1);

/**
 * Gate tests for the context-optimisation part of `claude-skills:setup`: AC15 (R13, Boost's
 * server under another name: the report says the pack's agents expect `laravel-boost` and gives
 * the rename), the setup half of AC21 (R20, no `gh` on PATH: the report offers to install it
 * with the platform's command and installs nothing without the person's yes), and the one line
 * that gives the host command of the inventory.
 *
 * Output lines are matched with the patterns below; a line carries all of a rule's words. The
 * runs are non-interactive: with --check (never asks, never writes) and with --yes (applies the
 * plan; that is the plan's yes, never a yes to installing `gh`). The inventory half of AC21 is
 * tests/Context/ContextWriteGhFallbackTest.php.
 */

use Illuminate\Support\Facades\Artisan;

const SETUP_CONTEXT_INSTALLERS = ['brew', 'apt', 'apt-get', 'sudo', 'dnf', 'yum', 'winget', 'scoop', 'choco', 'pacman', 'zypper', 'port', 'gh'];

/**
 * Runs the setup with a given PATH (restored afterwards) and returns the exit code and output.
 *
 * @param array<string, mixed> $options
 *
 * @return array{0: int, 1: string}
 */
function setup_context_run(string $dir, array $options, ?string $path = null): array
{
    $original = getenv('PATH');
    if ($path !== null) {
        putenv('PATH='.$path);
    }
    try {
        $code = Artisan::call('claude-skills:setup', ['--path' => $dir] + $options);

        return [$code, Artisan::output()];
    } finally {
        putenv($original === false ? 'PATH' : 'PATH='.$original);
    }
}

/**
 * A directory of stub executables that log their own invocation to $log, one per name given.
 *
 * @param list<string> $names
 */
function setup_context_stubs(array $names, string $log): string
{
    $dir = sys_get_temp_dir().'/lcs-stubs-'.bin2hex(random_bytes(6));
    mkdir($dir, 0777, true);
    foreach ($names as $name) {
        file_put_contents($dir.'/'.$name, "#!/bin/sh\necho \"{$name} \$*\" >> ".escapeshellarg($log)."\nexit 0\n");
        chmod($dir.'/'.$name, 0755);
    }

    return $dir;
}

/**
 * Removes a stub directory made by setup_context_stubs().
 */
function setup_context_remove(string $dir): void
{
    foreach (glob($dir.'/*') ?: [] as $file) {
        unlink($file);
    }
    rmdir($dir);
}

/**
 * Whether one output line matches every pattern.
 *
 * @param list<string> $patterns
 */
function setup_context_has(string $output, array $patterns): bool
{
    foreach (explode("\n", $output) as $line) {
        foreach ($patterns as $pattern) {
            if (preg_match($pattern, $line) !== 1) {
                continue 2;
            }
        }

        return true;
    }

    return false;
}

it('says the pack\'s agents expect laravel-boost and gives the rename when Boost\'s server has another name', function (array $server, array $options) {
    $dir = $this->project('app');
    file_put_contents($dir.'/.mcp.json', json_encode(['mcpServers' => ['boost' => $server]], JSON_PRETTY_PRINT));

    [, $output] = setup_context_run($dir, $options);

    expect(setup_context_has($output, ['/agents/i', '/expect/i', '/laravel-boost/']))->toBeTrue("no line says the agents expect laravel-boost:\n".$output)
        ->and(setup_context_has($output, ['/rename/i', '/[`"\']boost[`"\']/', '/laravel-boost/']))->toBeTrue("no line gives the rename:\n".$output);
})->with([
    'host form, check' => [['command' => 'php', 'args' => ['artisan', 'boost:mcp']], ['--check' => true]],
    'host form, yes' => [['command' => 'php', 'args' => ['artisan', 'boost:mcp']], ['--yes' => true]],
    'ddev form, check' => [['command' => 'ddev', 'args' => ['exec', 'php', 'artisan', 'boost:mcp']], ['--check' => true]],
    'ddev form, yes' => [['command' => 'ddev', 'args' => ['exec', 'php', 'artisan', 'boost:mcp']], ['--yes' => true]],
])->group('Setup', 'R13', 'AC15');

it('says nothing about a rename when the server already has Boost\'s name', function (array $options) {
    $dir = $this->project('app');
    file_put_contents($dir.'/.mcp.json', json_encode(['mcpServers' => ['laravel-boost' => ['command' => 'php', 'args' => ['artisan', 'boost:mcp']]]], JSON_PRETTY_PRINT));

    [, $output] = setup_context_run($dir, $options);

    expect(setup_context_has($output, ['/agents/i', '/expect/i', '/laravel-boost/']))->toBeFalse("unexpected rename line:\n".$output)
        ->and(setup_context_has($output, ['/rename/i', '/laravel-boost/']))->toBeFalse("unexpected rename line:\n".$output);
})->with([
    'check' => [['--check' => true]],
    'yes' => [['--yes' => true]],
])->group('Setup', 'R13', 'AC15');

it('says nothing about a rename for a server named boost that is not Boost\'s', function () {
    $dir = $this->project('app');
    file_put_contents($dir.'/.mcp.json', json_encode(['mcpServers' => ['boost' => ['command' => 'node', 'args' => ['other.js']]]], JSON_PRETTY_PRINT));

    [, $output] = setup_context_run($dir, ['--check' => true]);

    expect(setup_context_has($output, ['/rename/i', '/laravel-boost/']))->toBeFalse("unexpected rename line:\n".$output);
})->group('Setup', 'R13', 'AC15');

it('offers to install gh with the platform\'s command and installs nothing when gh is not on PATH', function (array $options) {
    foreach (['/usr/bin/gh', '/bin/gh'] as $found) {
        if (is_file($found)) {
            $this->markTestSkipped($found.' exists, so a PATH without gh cannot be built here');
        }
    }
    $log = sys_get_temp_dir().'/lcs-stub-log-'.bin2hex(random_bytes(6));
    $stubs = setup_context_stubs(array_diff(SETUP_CONTEXT_INSTALLERS, ['gh']), $log);
    $dir = $this->project('app');

    try {
        [, $output] = setup_context_run($dir, $options, $stubs.':/usr/bin:/bin');
    } finally {
        $ran = is_file($log) ? (string) file_get_contents($log) : '';
        @unlink($log);
        setup_context_remove($stubs);
    }

    $command = PHP_OS_FAMILY === 'Darwin'
        ? 'brew install gh'
        : '(apt install gh|apt-get install gh|dnf install gh|yum install gh|pacman -S github-cli|zypper install gh|winget install|scoop install gh|choco install gh|brew install gh)';

    expect(setup_context_has($output, ['/\bgh\b/', '/install/i', '/'.$command.'/']))->toBeTrue("no line offers to install gh with a command:\n".$output)
        ->and($ran)->toBe('', 'the setup ran an installer without a yes: '.$ran);
})->with([
    'check' => [['--check' => true]],
    'yes' => [['--yes' => true]],
])->group('Setup', 'R20', 'AC21');

it('offers nothing when gh is on PATH', function () {
    foreach (['/usr/bin/gh', '/bin/gh'] as $found) {
        if (is_file($found)) {
            $this->markTestSkipped($found.' exists, so a PATH with a stub gh cannot be told apart here');
        }
    }
    $log = sys_get_temp_dir().'/lcs-stub-log-'.bin2hex(random_bytes(6));
    $stubs = setup_context_stubs(SETUP_CONTEXT_INSTALLERS, $log);
    $dir = $this->project('app');

    try {
        [, $output] = setup_context_run($dir, ['--check' => true], $stubs.':/usr/bin:/bin');
    } finally {
        @unlink($log);
        setup_context_remove($stubs);
    }

    expect(setup_context_has($output, ['/install/i', '/\bgh\b/']))->toBeFalse("unexpected gh install offer:\n".$output);
})->group('Setup', 'R20', 'AC21');

it('prints one line that gives the host command of the inventory', function () {
    $dir = $this->project('app');

    [, $output] = setup_context_run($dir, ['--check' => true]);

    expect(setup_context_has($output, ['/python3/', '/skills_inventory\.py/']))->toBeTrue("no line gives the host inventory command:\n".$output);
})->group('Setup', 'R4', 'R5');
