<?php

declare(strict_types=1);

use Michtio\LaravelClaudeSkills\Tests\Support\ContextWriteHarness as Write;

/**
 * Own tests for the guards of scripts/context_write.py (R7, R18, R19, AD6): a link never leads a
 * write into a file the script must not write, a file that changes between read and write is
 * refused, a browser pick must be one that was offered, and the settings file keeps its CRLF.
 * Every refusal is shown with the sandbox hash: nothing changed anywhere.
 */

afterEach(fn () => Write::cleanup());

/**
 * Runs the script in a Python process that patches one of its functions: before the Nth call of
 * `$hook` a concurrent writer appends a space to `$target`.
 *
 * @param array<string> $args
 *
 * @return array{code: int, stdout: string, stderr: string}
 */
function guard_race(array $box, string $hook, int $nth, string $target, array $args): array
{
    $python = trim((string) shell_exec('command -v python3'));
    $code = <<<'PY'
import sys, importlib.util
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("cw", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
target, hook, nth = sys.argv[2], sys.argv[3], int(sys.argv[4])
original = getattr(module, hook)
calls = [0]
def wrapped(*a, **k):
    calls[0] += 1
    if calls[0] == nth:
        with open(target, "a") as handle:
            handle.write(" ")
    return original(*a, **k)
setattr(module, hook, wrapped)
sys.exit(module.main(sys.argv[5:]))
PY;
    $process = proc_open(
        [$python, '-I', '-c', $code, Write::script(), $target, $hook, (string) $nth, '--project', $box['project'], ...$args],
        [1 => ['pipe', 'w'], 2 => ['pipe', 'w']],
        $pipes,
        $box['project'],
        ['HOME' => $box['home'], 'CLAUDE_CONFIG_DIR' => $box['home'].'/.claude', 'PATH' => dirname($python).':/usr/bin:/bin'],
    );
    $stdout = (string) stream_get_contents($pipes[1]);
    $stderr = (string) stream_get_contents($pipes[2]);
    fclose($pipes[1]);
    fclose($pipes[2]);

    return ['code' => proc_close($process), 'stdout' => $stdout, 'stderr' => $stderr];
}

it('refuses a settings.local.json link that leads into a file the script must not write', function (string $which) {
    $box = Write::sandbox('machine');
    Write::inventory($box);
    $managed = $box['root'].'/managed';
    mkdir($managed);
    file_put_contents($managed.'/managed-settings.json', '{"theme": "dark"}');
    $target = [
        'user settings' => $box['home'].'/.claude/settings.json',
        'claude.json' => $box['home'].'/.claude.json',
        'shared settings' => $box['project'].'/.claude/settings.json',
        'mcp.json' => $box['project'].'/.mcp.json',
        'managed settings' => $managed.'/managed-settings.json',
    ][$which];
    symlink($target, $box['project'].'/'.Write::LOCAL);
    $choices = Write::json($box, 'choices.json', ['skills_off' => ['alpha-skill'], 'deny_servers' => [['name' => 'claude.ai Gmail', 'source' => 'claude.ai']]]);

    $run = Write::run($box, ['--choices', $choices, '--inventory', $box['root'].'/inventory.json', '--managed-dir', $managed]);

    expect($run['code'])->not->toBe(0)
        ->and($run['stderr'])->toContain($target)
        ->and($run['changed'])->toBe([]);
})->with(['user settings', 'claude.json', 'shared settings', 'mcp.json', 'managed settings'])->group('TrimGuards', 'R7', 'R18');

it('refuses a .mcp.json link that leads into user settings or the local settings file', function (string $which) {
    $box = Write::sandbox('browsers');
    Write::inventory($box);
    file_put_contents($box['project'].'/.claude/settings.local.json', '{}');
    $target = $which === 'user settings' ? $box['home'].'/.claude/settings.json' : $box['project'].'/.claude/settings.local.json';
    unlink($box['project'].'/.mcp.json');
    symlink($target, $box['project'].'/.mcp.json');

    $run = Write::apply($box, ['browser_server' => 'chrome-devtools-isolated']);

    expect($run['code'])->not->toBe(0)
        ->and($run['stderr'])->toContain($target)
        ->and($run['changed'])->toBe([]);
})->with(['user settings', 'local settings'])->group('TrimGuards', 'R7', 'R18');

it('still writes through a link to a plain file outside the project', function () {
    $box = Write::sandbox();
    Write::inventory($box);
    mkdir($box['root'].'/shared');
    file_put_contents($box['root'].'/shared/team.json', '{"model": "opus"}');
    symlink($box['root'].'/shared/team.json', $box['project'].'/'.Write::LOCAL);

    $run = Write::apply($box, ['skills_off' => ['alpha-skill']]);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and(json_decode((string) file_get_contents($box['root'].'/shared/team.json'), true)['skillOverrides'] ?? null)->toBe(['alpha-skill' => 'off']);
})->group('TrimGuards', 'R7');

it('refuses to overwrite a settings file that changed between the read and the write', function (string $hook) {
    $box = Write::sandbox('manual');
    Write::inventory($box);
    $local = $box['project'].'/'.Write::LOCAL;
    $choices = Write::json($box, 'choices.json', ['skills_off' => ['alpha-skill']]);
    $before = (string) file_get_contents($local);

    $run = guard_race($box, $hook, 1, $local, ['--choices', $choices, '--inventory', $box['root'].'/inventory.json']);
    $after = (string) file_get_contents($local);

    expect($run['code'])->not->toBe(0)
        ->and($run['stderr'])->toContain('changed')
        ->and($after)->toBe($before.' ')
        ->and(file_exists($box['project'].'/'.Write::RECORD))->toBeFalse();
})->with(['back_up', 'encode'])->group('TrimGuards', 'R7', 'AD6');

it('refuses to overwrite .mcp.json or the record when they changed between the read and the write', function (string $what) {
    $box = Write::sandbox('browsers');
    Write::inventory($box);
    $path = $what === 'mcp' ? $box['project'].'/.mcp.json' : $box['project'].'/'.Write::RECORD;
    if ($what === 'record') {
        file_put_contents($path, '{}');
    }
    $choices = Write::json($box, 'choices.json', ['browser_server' => 'chrome-devtools-isolated', 'skills_off' => $what === 'record' ? ['alpha-skill'] : []]);
    $before = (string) file_get_contents($path);

    $run = guard_race($box, 'encode', $what === 'mcp' ? 1 : 3, $path, ['--choices', $choices, '--inventory', $box['root'].'/inventory.json']);

    expect($run['code'])->not->toBe(0)
        ->and($run['stderr'])->toContain('changed')
        ->and((string) file_get_contents($path))->toBe($before.' ');
})->with(['mcp', 'record'])->group('TrimGuards', 'R7', 'AD6');

it('refuses a browser pick that was not offered', function (string $case) {
    $box = Write::sandbox('browsers');
    if ($case === 'present') {
        file_put_contents($box['project'].'/.mcp.json', json_encode(['mcpServers' => [
            'laravel-boost' => ['command' => 'php', 'args' => ['artisan', 'boost:mcp']],
            'chrome-devtools' => ['command' => 'npx', 'args' => ['chrome-devtools-mcp@latest']],
        ]]));
    }
    Write::inventory($box);
    $mcp = sha1_file($box['project'].'/.mcp.json');

    $run = Write::apply($box, ['browser_server' => $case === 'present' ? 'chrome-devtools-isolated' : 'laravel-boost']);

    expect($run['code'])->not->toBe(0)
        ->and($run['stderr'])->toContain('not a browser server on offer')
        ->and($run['changed'])->toBe([])
        ->and(sha1_file($box['project'].'/.mcp.json'))->toBe($mcp);
})->with(['present', 'not a browser'])->group('TrimGuards', 'R19');

it('refuses a browser pick without an inventory', function () {
    $box = Write::sandbox('browsers');
    Write::inventory($box);

    $run = Write::apply($box, ['browser_server' => 'chrome-devtools-isolated'], null);

    expect($run['code'])->not->toBe(0)->and($run['changed'])->toBe([]);
})->group('TrimGuards', 'R19');

it('reports the copied browser entry so the person sees the arguments', function () {
    $box = Write::sandbox('browsers');
    Write::inventory($box);

    $run = Write::apply($box, ['browser_server' => 'chrome-devtools-signed-in']);

    expect($run['json']['browser_entry'] ?? null)->toBe(['name' => 'chrome-devtools', 'command' => 'npx', 'args' => ['chrome-devtools-mcp@latest', '--user-data-dir', '/profiles/agent']]);
})->group('TrimGuards', 'R19');

it('never hides the pack\'s own skills, even when asked', function () {
    $box = Write::sandbox();
    Write::inventory($box);

    $run = Write::apply($box, ['skills_off' => ['laravel-pitfalls', 'laravel-project-setup']]);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($run['changed'])->toBe([])
        ->and($run['stdout'])->toContain('pack');
})->group('TrimGuards', 'R4');

it('keeps the CRLF line endings of the settings file', function () {
    $box = Write::sandbox();
    Write::inventory($box);
    $local = $box['project'].'/'.Write::LOCAL;
    file_put_contents($local, "{\r\n  \"model\": \"opus\"\r\n}\r\n");

    $run = Write::apply($box, ['skills_off' => ['alpha-skill']]);
    $text = (string) file_get_contents($local);

    expect($run['code'])->toBe(0, $run['stderr'])
        ->and($text)->toContain("\r\n")
        ->and(preg_match('/(?<!\r)\n/', $text))->toBe(0)
        ->and(json_decode($text, true)['skillOverrides'] ?? null)->toBe(['alpha-skill' => 'off']);
})->group('TrimGuards', 'R7');

it('words the skill so it cites no git-ignored file, excludes the backups and warns about copied arguments', function () {
    $text = (string) file_get_contents(Write::skill());

    expect($text)->not->toContain('internal-docs')
        ->and($text)->toContain('git rev-parse --git-path info/exclude')
        ->and($text)->toContain('settings.local.json.*.bak')
        ->and(Write::skillLine(['/args/i', '/copied/i', '/exactly|as they are|as-is/i']))->not->toBeNull('no line warns that the args are copied as they are');
})->group('TrimGuards', 'R19');

it('says why the lexical self-test flood was raised', function () {
    $text = (string) file_get_contents(Write::ROOT.'/scripts/lexical_route.py');

    expect($text)->toContain('sensitivity');
})->group('TrimGuards');
