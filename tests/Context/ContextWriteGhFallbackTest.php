<?php

declare(strict_types=1);

use Michtio\LaravelClaudeSkills\Tests\Support\ContextWriteHarness as Write;
use Michtio\LaravelClaudeSkills\Tests\Support\InventoryHarness as Inventory;

/**
 * Gate test for the inventory half of AC21 (context-optimisation R20): when the person declines
 * to install the GitHub CLI, the inventory's latest-release lookup uses the plain HTTPS lookup
 * and says so.
 *
 * No network is used. The inventory runs with a PATH that holds no `gh`, and with `https_proxy`
 * pointing at a listening socket of this test; the test accepts the connection, reads the proxy
 * request line (which must name api.github.com: the lookup went over HTTPS to GitHub's API) and
 * answers 502, so the lookup fails and the inventory reports it skipped. "Says so" is read as:
 * the word HTTPS is in the inventory's diagnostics (stderr) or in a `stale` message. The decline
 * itself (what the setup prints and runs) is in tests/Setup/SetupContextTest.php.
 *
 * Green by design today: scripts/skills_inventory.py already falls back to HTTPS when `gh` is
 * absent (ruled 2026-12-02); this pins it so a regression turns red.
 */

afterEach(fn () => Write::cleanup());

it('looks the latest release up over HTTPS when gh is not on PATH and says so', function () {
    $box = Inventory::sandbox('main');
    Inventory::installPack($box, '1.0.0', str_repeat('a', 40), true);

    $python = trim((string) shell_exec('command -v python3'));
    $bin = $box['root'].'/bin';
    mkdir($bin);
    symlink($python, $bin.'/python3');

    $server = stream_socket_server('tcp://127.0.0.1:0', $errno, $error);
    expect($server)->not->toBeFalse('could not listen: '.$error);
    $port = (int) substr((string) strrchr((string) stream_socket_get_name($server, false), ':'), 1);

    $process = proc_open(
        [$python, '-I', Inventory::script(), '--project', $box['project']],
        [1 => ['pipe', 'w'], 2 => ['pipe', 'w']],
        $pipes,
        $box['project'],
        [
            'HOME' => $box['home'],
            'CLAUDE_CONFIG_DIR' => $box['home'].'/.claude',
            'PATH' => $bin,
            'https_proxy' => 'http://127.0.0.1:'.$port,
            'HTTPS_PROXY' => 'http://127.0.0.1:'.$port,
        ],
    );
    $request = '';
    $connection = @stream_socket_accept($server, 20);
    if ($connection !== false) {
        stream_set_timeout($connection, 5);
        $request = (string) fgets($connection);
        fwrite($connection, "HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n");
        fclose($connection);
    }
    $stdout = (string) stream_get_contents($pipes[1]);
    $stderr = (string) stream_get_contents($pipes[2]);
    fclose($pipes[1]);
    fclose($pipes[2]);
    $code = proc_close($process);
    fclose($server);

    $json = json_decode($stdout, true);
    $messages = implode("\n", array_map(static fn (array $item): string => (string) ($item['message'] ?? ''), $json['stale'] ?? []));

    expect($code)->toBe(0, $stderr)
        ->and($json)->toBeArray()
        ->and($request)->toContain('api.github.com')
        ->and($stderr."\n".$messages)->toMatch('/HTTPS/i');
})->group('ContextWrite', 'R20', 'AC21');
