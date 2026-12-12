<?php

declare(strict_types=1);

/**
 * In a Testbench package, the commands the setup documents for Boost (`boost:update`, `boost:mcp`) must reach
 * Boost's commands, and `claude-skills:setup --check` must fail when the `boost` namespace has no commands.
 *
 * Requirements R4, R8. Skills-gaps row 302 (an auth package, S11d-b setup rerun): with orchestra/testbench-core 11.6.1
 * the setup's testbench.yaml `env: {APP_DEBUG: true}` reaches `env()` but not `config('app.debug')` in a package
 * that has its own `config/` directory, so Boost's `shouldRun()` is false, it registers no commands, and the
 * documented `ddev exec php vendor/bin/testbench boost:update` and the `.mcp.json` server fail with "There are no
 * commands defined in the "boost" namespace", while `--check` exits 0. The mechanism, with file and line evidence,
 * is in tests/S11e/CONTRACT.md section 4.
 *
 * The runnable package: the committed package fixture, plus a `config/` file (as an auth package has), set up with
 * `--yes`, its `vendor` a symlink to this pack's own vendor (testbench-core 11.6.1, laravel/boost), and the
 * bootstrap and storage directories Laravel needs. The runner forms are read from what the setup and the pack ship
 * (the runner guideline, `.mcp.json`, the README's Upgrading section) and run inside this container: a leading
 * `ddev exec` is dropped (the suite already runs in the DDEV web container), and the trailing Boost command becomes
 * `list boost`, which prints the namespace's commands or the "no commands" error. Every child process gets a
 * clean environment (PATH and HOME only), as a developer's shell would, never this suite's variables.
 *
 * The `--check` half reads the commands through `Michtio\LaravelClaudeSkills\Setup\BoostCommandsSource`
 * (`read(string $root): ?array`, the `boost:` command names, or null when the list cannot be read), resolved from
 * the container like `DdevDatabaseSource`, so a test can bind its own.
 * Contract: tests/S11e/CONTRACT.md, sections 4 to 6.
 */

use Illuminate\Support\Facades\Artisan;
use Michtio\LaravelClaudeSkills\Setup\Planners\RunnerGuidelinePlanner;

const BOOST_COMMANDS_SOURCE = 'Michtio\\LaravelClaudeSkills\\Setup\\BoostCommandsSource';

const BOOST_COMMANDS_README = __DIR__.'/../../README.md';

const BOOST_COMMANDS_VENDOR = __DIR__.'/../../vendor';

/**
 * The package fixture set up with --yes and made runnable through this pack's vendor. Returns the project root.
 */
function boostCommandsPackage(object $test, bool $ddev): string
{
    $dir = $test->project('package', ddev: $ddev);
    @mkdir($dir.'/config', 0777, true);
    file_put_contents($dir.'/config/example.php', "<?php\n\nreturn ['enabled' => true];\n");

    $code = Artisan::call('claude-skills:setup', ['--path' => $dir, '--yes' => true]);
    expect($code)->toBe(0, Artisan::output());

    boostCommandsRunnable($dir);

    return $dir;
}

/**
 * Link the pack's vendor into the project and create the directories Laravel writes to.
 */
function boostCommandsRunnable(string $dir): void
{
    foreach (['bootstrap/cache', 'storage/framework/cache', 'storage/framework/sessions', 'storage/framework/views', 'storage/logs'] as $path) {
        @mkdir($dir.'/'.$path, 0777, true);
    }

    if (! file_exists($dir.'/vendor')) {
        symlink((string) realpath(BOOST_COMMANDS_VENDOR), $dir.'/vendor');
    }

    $GLOBALS['boostCommandsLinks'][] = $dir.'/vendor';
}

/**
 * Run a command line or an argv list in $dir with a clean environment. Returns the exit code and stdout plus stderr.
 *
 * @param string|list<string> $command
 * @param array<string, string> $extraEnv Variables added for the child (an `.mcp.json` entry's `env`).
 * @return array{int, string}
 */
function boostCommandsRun(string $dir, string|array $command, array $extraEnv = []): array
{
    $env = ['PATH' => getenv('PATH') ?: '/usr/local/bin:/usr/bin:/bin', 'HOME' => getenv('HOME') ?: sys_get_temp_dir()] + $extraEnv;
    $process = proc_open(is_string($command) ? ['bash', '-c', $command] : $command, [1 => ['pipe', 'w'], 2 => ['redirect', 1]], $pipes, $dir, $env);
    expect($process)->not->toBeFalse();
    $output = (string) stream_get_contents($pipes[1]);
    fclose($pipes[1]);

    return [proc_close($process), $output];
}

/**
 * A documented command line as it runs inside this container: a leading `ddev exec` (or `ddev exec --raw --`)
 * dropped, one pair of surrounding double quotes removed, and the Boost command at $command (with anything after
 * it) replaced by `list boost`.
 */
function boostCommandsInContainer(string $line, string $command): string
{
    $line = trim($line);
    $inner = (string) preg_replace('/^ddev exec (--raw -- )?/', '', $line);

    if (preg_match('/^"(.*)"$/s', $inner, $m) === 1) {
        $inner = $m[1];
    }

    expect($inner)->not->toStartWith('ddev ', 'not a form that runs in the container: '.$line)
        ->and(str_contains($inner, $command))->toBeTrue('the form does not run '.$command.': '.$line);

    return (string) preg_replace('/'.preg_quote($command, '/').'.*$/s', 'list boost', $inner);
}

/**
 * The runner guideline's artisan form (the text before ` <command>` in its `- Artisan:` line).
 */
function boostCommandsGuidelineForm(string $dir): string
{
    $guideline = (string) file_get_contents($dir.'/'.RunnerGuidelinePlanner::PATH);
    $found = preg_match('/^- Artisan:.*?run `([^`]+) <command>`/m', $guideline, $m);
    expect($found)->toBe(1, "the runner guideline has no `- Artisan:` line with a `<form> <command>` example:\n".$guideline);

    return $m[1];
}

/**
 * Every backticked command or code-block line in the README's Upgrading section that runs `boost:update`
 * through vendor/bin/testbench.
 *
 * @return list<string>
 */
function boostCommandsReadmeForms(): array
{
    $readme = (string) file_get_contents(BOOST_COMMANDS_README);
    preg_match('/^## Upgrading\R(.*?)(?=^## |\z)/ms', $readme, $m);
    $section = $m[1] ?? '';
    $candidates = [];
    preg_match_all('/^```[^\n]*\R(.*?)^```/ms', $section, $blocks);

    foreach ($blocks[1] as $block) {
        array_push($candidates, ...(preg_split('/\R/', $block) ?: []));
    }

    preg_match_all('/`([^`\n]+)`/', (string) preg_replace('/^```.*?^```/ms', '', $section), $spans);
    array_push($candidates, ...$spans[1]);
    $forms = [];

    foreach ($candidates as $candidate) {
        $candidate = trim($candidate);

        if (str_contains($candidate, 'vendor/bin/testbench') && str_contains($candidate, 'boost:update')) {
            $forms[] = $candidate;
        }
    }

    return array_values(array_unique($forms));
}

/**
 * The `.mcp.json` Boost server as a command that runs inside this container, with `boost:mcp` replaced by
 * `list boost`: a `ddev exec` argv joined into one `bash -c` line (as DDEV does), a `ddev exec --raw --` argv
 * and a host argv run as they are. The entry's `env` map is applied by boostCommandsMcpEnv() for a host entry only:
 * on a `ddev` entry it would reach the DDEV binary on the host, never the container.
 *
 * @param array{command: string, args: list<string>} $server
 * @return string|list<string>
 */
function boostCommandsMcpCommand(array $server): string|array
{
    $argv = [$server['command'], ...$server['args']];
    expect(end($argv))->toBe('boost:mcp');
    array_splice($argv, -1, 1, ['list', 'boost']);

    if ($argv[0] !== 'ddev') {
        return $argv;
    }

    expect($argv[1] ?? null)->toBe('exec');
    $rest = array_slice($argv, 2);

    if (($rest[0] ?? null) === '--raw') {
        return array_values(array_slice($rest, ($rest[1] ?? null) === '--' ? 2 : 1));
    }

    return implode(' ', $rest);
}

/**
 * The variables Claude Code sets for a host `.mcp.json` entry (its `env` map); none for a `ddev` entry.
 *
 * @param array<string, mixed> $server
 * @return array<string, string>
 */
function boostCommandsMcpEnv(array $server): array
{
    if (($server['command'] ?? null) === 'ddev' || ! is_array($server['env'] ?? null)) {
        return [];
    }

    return array_map('strval', $server['env']);
}

/**
 * Bind a BoostCommandsSource that returns $commands for every root and records the roots it was asked about.
 *
 * @param list<string>|null $commands
 */
function boostCommandsFake(object $test, ?array $commands): object
{
    $interface = BOOST_COMMANDS_SOURCE;
    expect(interface_exists($interface))->toBeTrue('missing interface '.$interface);

    $fake = eval('return new class($commands) implements \\'.$interface.' {
        public array $roots = [];

        public function __construct(private readonly ?array $commands) {}

        public function read(string $root): ?array
        {
            $this->roots[] = $root;

            return $this->commands;
        }
    };');
    app()->instance($interface, $fake);

    return $fake;
}

/**
 * The output lines that say the boost namespace has no commands.
 *
 * @return list<string>
 */
function boostCommandsMissingLines(string $output): array
{
    return array_values(array_filter(
        preg_split('/\R/', $output) ?: [],
        static fn (string $line): bool => preg_match('/\bboost\b/i', $line) === 1 && preg_match('/\bno (boost )?commands\b/i', $line) === 1,
    ));
}

beforeEach(function () {
    $GLOBALS['boostCommandsLinks'] = [];
});

afterEach(function () {
    // Unlink the vendor symlinks before the base class removes the temp dirs, so nothing walks into the pack's vendor.
    foreach ($GLOBALS['boostCommandsLinks'] ?? [] as $link) {
        if (is_link($link)) {
            unlink($link);
        }
    }
    $GLOBALS['boostCommandsLinks'] = [];
});

// 1. The documented runner forms reach Boost's commands
// =========================================================================

it('lists the boost commands through the runner guideline form in a package with its own config directory', function (bool $ddev) {
    $dir = boostCommandsPackage($this, $ddev);
    $form = boostCommandsGuidelineForm($dir);

    [, $output] = boostCommandsRun($dir, boostCommandsInContainer($form.' boost:update', 'boost:update'));

    expect($output)->not->toContain('There are no commands defined')
        ->and($output)->toContain('boost:update')
        ->and($output)->toContain('boost:mcp');
})->with([
    'host package' => [false],
    'DDEV package' => [true],
])->group('R4', 'R8');

it('starts the boost MCP server command from .mcp.json in a package with its own config directory', function (bool $ddev) {
    $dir = boostCommandsPackage($this, $ddev);
    $server = $this->boostServer($dir);
    expect($server)->toBeArray();

    [, $output] = boostCommandsRun($dir, boostCommandsMcpCommand($server), boostCommandsMcpEnv($server));

    expect($output)->not->toContain('There are no commands defined')
        ->and($output)->toContain('boost:mcp');
})->with([
    'host package' => [false],
    'DDEV package' => [true],
])->group('R4', 'R8');

it('lists the boost commands through every Testbench boost:update form in the README Upgrading section', function () {
    $forms = boostCommandsReadmeForms();
    expect($forms)->not->toBeEmpty('the README Upgrading section names no vendor/bin/testbench boost:update form');
    $dir = boostCommandsPackage($this, true);

    foreach ($forms as $form) {
        [, $output] = boostCommandsRun($dir, boostCommandsInContainer($form, 'boost:update'));

        expect(str_contains($output, 'boost:update') && ! str_contains($output, 'There are no commands defined'))
            ->toBeTrue("README form: {$form}\n{$output}");
    }
})->group('R4', 'R8');

// 2. --check fails when the boost namespace has no commands
// =========================================================================

it('fails --check with a clear line when the boost namespace has no commands in a package', function (bool $ddev) {
    $dir = $this->applied('package', ['version' => 1], ddev: $ddev);
    $fake = boostCommandsFake($this, []);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(boostCommandsMissingLines($output))->toHaveCount(1, $output)
        ->and($code)->not->toBe(0)
        ->and(array_map('realpath', $fake->roots))->toContain(realpath($dir));
})->with([
    'host package' => [false],
    'DDEV package' => [true],
])->group('R4', 'R8');

it('passes --check when the boost namespace has its commands in a package', function () {
    $dir = $this->applied('package', ['version' => 1], ddev: true);
    boostCommandsFake($this, ['boost:install', 'boost:mcp', 'boost:update']);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(boostCommandsMissingLines($output))->toBe([])
        ->and($code)->toBe(0)
        ->and($output)->toContain('No changes');
})->group('R4', 'R8');

it('does not fail --check on the boost namespace when the command list cannot be read', function () {
    $dir = $this->applied('package', ['version' => 1], ddev: true);
    boostCommandsFake($this, null);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(boostCommandsMissingLines($output))->toBe([])
        ->and($code)->toBe(0);
})->group('R4', 'R8');

it('reads the boost commands of a runnable package through the default source', function () {
    expect(interface_exists(BOOST_COMMANDS_SOURCE))->toBeTrue('missing interface '.BOOST_COMMANDS_SOURCE);
    $dir = boostCommandsPackage($this, true);
    $source = app()->make(BOOST_COMMANDS_SOURCE);

    $commands = $source->read($dir);

    expect($commands)->toBeArray()
        ->and($commands)->toContain('boost:update')
        ->and($commands)->toContain('boost:mcp');
})->group('R4', 'R8');

it('fails --check through the default source when Boost registers no commands in a runnable package', function () {
    $dir = boostCommandsPackage($this, true);
    // An env entry the setup does not own, kept on every run: Boost's own switch, read when its provider registers.
    $yaml = (string) file_get_contents($dir.'/testbench.yaml');
    $yaml = preg_match('/^env:\R/m', $yaml) === 1
        ? (string) preg_replace('/^env:\R/m', "env:\n  BOOST_ENABLED: false\n", $yaml, 1)
        : rtrim($yaml, "\n")."\nenv:\n  BOOST_ENABLED: false\n";
    file_put_contents($dir.'/testbench.yaml', $yaml);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(boostCommandsMissingLines($output))->toHaveCount(1, $output)
        ->and($code)->not->toBe(0);
})->group('R4', 'R8');

// 3. The host .mcp.json entry is portable to Windows: php with an env map, never `env` as the command
// =========================================================================

/**
 * Replace the laravel-boost entry of a project's .mcp.json and set what the state file records for it:
 * 'earlier' records it the way an earlier setup run did (the fingerprint of its `command` and `args`, the part that
 * run owned), 'none' removes the record, and 'current' leaves the record of the current run (`applied()`), as after
 * a user edits the file by hand.
 *
 * @param array<string, mixed> $entry
 */
function boostCommandsMcpEntry(string $dir, array $entry, string $record): void
{
    expect($record)->toBeIn(['earlier', 'none', 'current']);
    file_put_contents($dir.'/.mcp.json', json_encode(['mcpServers' => ['laravel-boost' => $entry]], JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");

    if ($record === 'current') {
        return;
    }

    $statePath = $dir.'/.ai/claude-skills-setup.json';
    $state = json_decode((string) file_get_contents($statePath), true);

    if ($record === 'none') {
        unset($state['files']['.mcp.json']);
    } else {
        $state['files']['.mcp.json'] = 'sha256:'.hash('sha256', (string) json_encode(['command' => $entry['command'], 'args' => $entry['args']], JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
    }

    file_put_contents($statePath, json_encode($state, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n");
}

it('writes the host package entry as php with APP_DEBUG in its env map', function () {
    $dir = $this->applied('package', ['version' => 1]);
    $server = $this->boostServer($dir) ?? [];

    expect($server['command'] ?? null)->toBe('php')
        ->and($server['args'] ?? null)->toBe(['vendor/bin/testbench', 'boost:mcp'])
        ->and($server['env']['APP_DEBUG'] ?? null)->toBe('true');
})->group('R4', 'R8');

it('migrates an earlier host package entry without reporting a hand edit', function (array $entry, string $record) {
    $dir = $this->applied('package', ['version' => 1]);
    boostCommandsMcpEntry($dir, $entry, $record);

    [$check, $checkOutput] = $this->setupRun($dir, ['--check' => true]);
    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);
    $server = $this->boostServer($dir) ?? [];

    expect($checkOutput)->not->toContain('edited by hand: .mcp.json')
        ->and($output)->not->toContain('edited by hand: .mcp.json')
        ->and($check)->not->toBe(0)
        ->and($code)->toBe(0)
        ->and($server['command'] ?? null)->toBe('php')
        ->and($server['args'] ?? null)->toBe(['vendor/bin/testbench', 'boost:mcp'])
        ->and($server['env']['APP_DEBUG'] ?? null)->toBe('true');
})->with([
    'unprefixed, recorded' => [['command' => 'php', 'args' => ['vendor/bin/testbench', 'boost:mcp']], 'earlier'],
    'unprefixed, no record' => [['command' => 'php', 'args' => ['vendor/bin/testbench', 'boost:mcp']], 'none'],
    'env command, recorded' => [['command' => 'env', 'args' => ['APP_DEBUG=true', 'php', 'vendor/bin/testbench', 'boost:mcp']], 'earlier'],
    'env command, no record' => [['command' => 'env', 'args' => ['APP_DEBUG=true', 'php', 'vendor/bin/testbench', 'boost:mcp']], 'none'],
])->group('R4', 'R8');

it('reports an earlier host entry as edited by hand when the state records the current entry', function (array $entry) {
    $dir = $this->applied('package', ['version' => 1]);
    boostCommandsMcpEntry($dir, $entry, 'current');

    [, $checkOutput] = $this->setupRun($dir, ['--check' => true]);
    [, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($checkOutput)->toContain('edited by hand: .mcp.json')
        ->and($output)->toContain('edited by hand: .mcp.json');
})->with([
    'unprefixed' => [['command' => 'php', 'args' => ['vendor/bin/testbench', 'boost:mcp']]],
    'env command' => [['command' => 'env', 'args' => ['APP_DEBUG=true', 'php', 'vendor/bin/testbench', 'boost:mcp']]],
])->group('R4', 'R8');

it('keeps a key the user added to the host entry env map', function () {
    $dir = $this->applied('package', ['version' => 1]);
    $server = $this->boostServer($dir) ?? [];
    $server['env'] = ($server['env'] ?? []) + ['BOOST_LOG' => 'debug'];
    boostCommandsMcpEntry($dir, $server, 'current');

    [$check, $checkOutput] = $this->setupRun($dir, ['--check' => true]);
    $this->setupRun($dir, ['--yes' => true]);
    $after = $this->boostServer($dir) ?? [];

    expect($checkOutput)->not->toContain('edited by hand: .mcp.json')
        ->and($check)->toBe(0)
        ->and($after['env'] ?? null)->toEqual(['APP_DEBUG' => 'true', 'BOOST_LOG' => 'debug'])
        ->and($after['command'] ?? null)->toBe('php');
})->group('R4', 'R8');

it('keeps a user env key while migrating an earlier host entry', function () {
    $dir = $this->applied('package', ['version' => 1]);
    boostCommandsMcpEntry($dir, ['command' => 'php', 'args' => ['vendor/bin/testbench', 'boost:mcp'], 'env' => ['BOOST_LOG' => 'debug']], 'earlier');

    [, $output] = $this->setupRun($dir, ['--yes' => true]);
    $after = $this->boostServer($dir) ?? [];

    expect($output)->not->toContain('edited by hand: .mcp.json')
        ->and($after['env']['BOOST_LOG'] ?? null)->toBe('debug')
        ->and($after['env']['APP_DEBUG'] ?? null)->toBe('true');
})->group('R4', 'R8');

it('still reports a hand-edited command in the host entry as edited by hand', function () {
    $dir = $this->applied('package', ['version' => 1]);
    $server = $this->boostServer($dir) ?? [];
    $server['command'] = 'php8.3';
    boostCommandsMcpEntry($dir, $server, 'current');

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain('edited by hand: .mcp.json')
        ->and($code)->not->toBe(0);
})->group('R4', 'R8');
