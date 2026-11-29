<?php

declare(strict_types=1);

/**
 * The default BoostCommandsSource reads the boost commands with the runner form's
 * `APP_DEBUG=true` in the process environment, tells an empty namespace from an
 * unreadable list, and needs no real Testbench to prove it.
 *
 * Requirements R4, R8. Skills-gaps row 302. Builder-written under G3 (S11e): the gate's
 * default-source case runs in a suite whose environment may already set APP_DEBUG, so
 * these cases pin the prefix and the null result with a fake `vendor/bin/testbench`.
 */

use Michtio\LaravelClaudeSkills\Setup\TestbenchBoostCommandsSource;

/**
 * A project root whose vendor/bin/testbench is the given PHP script. Returns the root.
 */
function boostSourceProject(string $script): string
{
    $root = sys_get_temp_dir().'/boost-source-'.bin2hex(random_bytes(6));
    mkdir($root.'/vendor/bin', 0777, true);
    file_put_contents($root.'/vendor/bin/testbench', $script);
    $GLOBALS['boostSourceRoots'][] = $root;

    return $root;
}

/**
 * Set APP_DEBUG in every place a child process inherits it from; returns a restore closure.
 */
function boostSourceDebugOff(): Closure
{
    $before = [getenv('APP_DEBUG'), $_ENV['APP_DEBUG'] ?? null, $_SERVER['APP_DEBUG'] ?? null];
    putenv('APP_DEBUG=false');
    $_ENV['APP_DEBUG'] = 'false';
    $_SERVER['APP_DEBUG'] = 'false';

    return static function () use ($before): void {
        $before[0] === false ? putenv('APP_DEBUG') : putenv('APP_DEBUG='.$before[0]);

        foreach (['_ENV' => 1, '_SERVER' => 2] as $global => $index) {
            if ($before[$index] === null) {
                unset($GLOBALS[$global]['APP_DEBUG']);
            } else {
                $GLOBALS[$global]['APP_DEBUG'] = $before[$index];
            }
        }
    };
}

beforeEach(function () {
    $GLOBALS['boostSourceRoots'] = [];
});

afterEach(function () {
    foreach ($GLOBALS['boostSourceRoots'] ?? [] as $root) {
        exec('rm -rf '.escapeshellarg($root));
    }
});

it('runs the command list with APP_DEBUG=true even when the parent environment says false', function () {
    $root = boostSourceProject(<<<'PHP'
        <?php
        if (getenv('APP_DEBUG') === 'true') {
            echo "boost:install  Install Boost\nboost:mcp      Start the MCP server\nboost:update   Update Boost\n";
            exit(0);
        }
        fwrite(STDERR, 'There are no commands defined in the "boost" namespace.');
        exit(1);
        PHP);
    $restore = boostSourceDebugOff();

    try {
        $commands = (new TestbenchBoostCommandsSource())->read($root);
    } finally {
        $restore();
    }

    expect($commands)->toBe(['boost:install', 'boost:mcp', 'boost:update']);
})->group('R4', 'R8');

it('returns an empty list when the boost namespace has no commands', function () {
    $root = boostSourceProject("<?php\nfwrite(STDERR, 'There are no commands defined in the \"boost\" namespace.');\nexit(1);\n");

    expect((new TestbenchBoostCommandsSource())->read($root))->toBe([]);
})->group('R4', 'R8');

it('returns null when a successful run lists no boost command', function () {
    $root = boostSourceProject("<?php\necho \"Laravel Framework 13\\n\\nUsage:\\n  command [options]\\n\";\nexit(0);\n");

    expect((new TestbenchBoostCommandsSource())->read($root))->toBeNull();
})->group('R4', 'R8');

it('returns null when the command list fails for another reason, or there is no testbench', function () {
    $root = boostSourceProject("<?php\nfwrite(STDERR, 'Fatal: something else');\nexit(255);\n");

    expect((new TestbenchBoostCommandsSource())->read($root))->toBeNull()
        ->and((new TestbenchBoostCommandsSource())->read(sys_get_temp_dir().'/boost-source-missing'))->toBeNull();
})->group('R4', 'R8');
