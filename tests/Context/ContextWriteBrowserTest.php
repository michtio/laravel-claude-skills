<?php

declare(strict_types=1);

use Michtio\LaravelClaudeSkills\Tests\Support\ContextWriteHarness as Write;

/**
 * Gate tests for AC20 (context-optimisation R19): when the person's browser servers have none of
 * the names the pack's agents use, the setup step offers a project `.mcp.json` entry named
 * `chrome-devtools` that runs the command of the browser server the person picks, and writes it
 * only on an explicit pick. Interface (tests/ctx-S3/CONTRACT.md section 8): `--propose` prints
 * `browser` `{offer: bool, pick_from: [{name, source}]}`; the choices file takes the key
 * `browser_server` (the picked server's name); the entry's `command` and `args` are copied from
 * that server's definition in the user's `~/.claude.json`, read-only.
 *
 * Every test hashes the whole sandbox; the only paths a run may change are the settings file, its
 * backup, the record and, for a pick, the project's `.mcp.json`.
 */

afterEach(fn () => Write::cleanup());

/**
 * Changed paths outside what a browser pick may write (`.mcp.json` is allowed).
 *
 * @return list<string>
 */
function browser_outside(array $run, array $box): array
{
    return array_values(array_filter(Write::outside($run, $box), static fn (string $path): bool => $path !== $box['project'].'/.mcp.json'));
}

it('offers the entry and lists both browser servers to pick from when none is named chrome-devtools', function () {
    $box = Write::sandbox('browsers');
    Write::inventory($box);

    $run = Write::propose($box);
    $browser = $run['json']['browser'] ?? [];

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($browser['offer'] ?? null)->toBeTrue()
        ->and(Write::sorted(array_column($browser['pick_from'] ?? [], 'name')))->toBe(['chrome-devtools-isolated', 'chrome-devtools-signed-in'])
        ->and($run['changed'])->toBe([]);
})->group('ContextWrite', 'R19', 'AC20');

it('writes nothing without a pick', function () {
    $box = Write::sandbox('browsers');
    Write::inventory($box);
    $mcp = sha1_file($box['project'].'/.mcp.json');

    $run = Write::apply($box, []);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($run['changed'])->toBe([])
        ->and(sha1_file($box['project'].'/.mcp.json'))->toBe($mcp);
})->group('ContextWrite', 'R19', 'AC20');

it('writes a chrome-devtools entry with the isolated server\'s command on a pick naming it and nothing of the signed-in one', function () {
    $box = Write::sandbox('browsers');
    Write::inventory($box);
    $before = json_decode((string) file_get_contents($box['project'].'/.mcp.json'), true);

    $run = Write::apply($box, ['browser_server' => 'chrome-devtools-isolated']);
    $text = (string) file_get_contents($box['project'].'/.mcp.json');
    $after = json_decode($text, true);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($after['mcpServers']['chrome-devtools']['command'] ?? null)->toBe('npx')
        ->and($after['mcpServers']['chrome-devtools']['args'] ?? null)->toBe(['chrome-devtools-mcp@latest', '--isolated'])
        ->and($after['mcpServers']['laravel-boost'])->toBe($before['mcpServers']['laravel-boost'])
        ->and(array_keys($after['mcpServers']))->toHaveCount(2)
        ->and($text)->not->toContain('--user-data-dir')
        ->and(browser_outside($run, $box))->toBe([]);
})->group('ContextWrite', 'R19', 'AC20');

it('copies the signed-in server only when the person names it', function () {
    $box = Write::sandbox('browsers');
    Write::inventory($box);

    $run = Write::apply($box, ['browser_server' => 'chrome-devtools-signed-in']);
    $after = json_decode((string) file_get_contents($box['project'].'/.mcp.json'), true);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($after['mcpServers']['chrome-devtools']['args'] ?? null)->toBe(['chrome-devtools-mcp@latest', '--user-data-dir', '/profiles/agent'])
        ->and(browser_outside($run, $box))->toBe([]);
})->group('ContextWrite', 'R19', 'AC20');

it('offers nothing when a server named chrome-devtools exists', function () {
    $box = Write::sandbox('browsers');
    file_put_contents($box['project'].'/.mcp.json', json_encode(['mcpServers' => [
        'laravel-boost' => ['command' => 'php', 'args' => ['artisan', 'boost:mcp']],
        'chrome-devtools' => ['command' => 'npx', 'args' => ['chrome-devtools-mcp@latest']],
    ]]));
    Write::inventory($box);

    $run = Write::propose($box);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($run['json']['browser']['offer'] ?? null)->toBeFalse()
        ->and($run['changed'])->toBe([]);
})->group('ContextWrite', 'R19', 'AC20');

it('offers nothing when there is no browser server to pick from', function () {
    $box = Write::sandbox();
    Write::inventory($box);

    $run = Write::propose($box);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($run['json']['browser']['offer'] ?? null)->toBeFalse();
})->group('ContextWrite', 'R19', 'AC20');

it('says in the skill that the entry is offered, written only on a yes, and never a signed-in browser by default', function () {
    expect(is_file(Write::skill()))->toBeTrue('resources/boost/skills/laravel-project-setup/SKILL.md must exist');
    expect(Write::skillLine(['/offer/i', '/chrome-devtools/', '/\.mcp\.json/', '/\byes\b/i']))->not->toBeNull('no line offers the chrome-devtools entry');
    expect(Write::skillLine(['/never/i', '/signed-in|persistent/i', '/unless|picks?|names?/i']))->not->toBeNull('no line refuses a signed-in browser by default');
})->group('ContextWrite', 'R19', 'AC20');
