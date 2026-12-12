<?php

declare(strict_types=1);

/**
 * What the setup says on a first install: a run with no TTY and no --yes fails loudly, a run that writes DDEV
 * files says to restart DDEV, and --check reports the doubled workbench import. Requirements R4, R8.
 * Gaps rows 305, 306 and 307 (a package's first install; orchestrator rulings on S12a, pending the owner).
 * Contract: tests/S12a/CONTRACT.md, sections 7 to 9.
 *
 * Output lines are read one by one; a line that starts with `+`, `-`, `@` or a space belongs to a diff (the
 * gitleaks Dockerfile and the gitleaks-check script both say `ddev restart` in their own text), so only the
 * other lines count as something the setup printed. A declined prompt leaves ` > ` in front of the line printed
 * after it; that marker is dropped first.
 */

use Michtio\LaravelClaudeSkills\Setup\Planners\DdevDatabasePlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\RunnerGuidelinePlanner;
use Michtio\LaravelClaudeSkills\Setup\GitFiles;
use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;

/**
 * The printed lines of an output (not diff lines) that match every pattern.
 *
 * @return list<string>
 */
function firstInstallLines(string $output, string ...$patterns): array
{
    $found = [];

    foreach (preg_split('/\R/', $output) ?: [] as $line) {
        // A declined prompt leaves its answer marker (` > `) in front of the next line printed.
        $line = (string) preg_replace('/^ > /', '', $line);

        if ($line === '' || preg_match('/^[+\-@ ]/', $line) === 1) {
            continue;
        }

        foreach ($patterns as $pattern) {
            if (preg_match($pattern, $line) !== 1) {
                continue 2;
            }
        }

        $found[] = $line;
    }

    return $found;
}

/**
 * Run the setup through Testbench in a child process whose stdin is /dev/null (no TTY), from this repository's
 * root, with only PATH and HOME, as an agent shell runs `ddev exec ... claude-skills:setup`. One more variable,
 * APP_SERVICES_CACHE, gives the child its own services manifest: the Testbench CLI boots the shared skeleton with
 * other providers than the suite does, and rewriting the skeleton's manifest races the other `--parallel` workers
 * reading it. It moves a cache file (outside the project, removed afterwards) only; the setup never reads it.
 *
 * @param list<string> $options
 * @return array{int, string}
 */
function firstInstallNoTty(string $dir, array $options = []): array
{
    $services = sys_get_temp_dir().'/lcs-testbench-cli-services-'.getmypid().'.php';
    $env = [
        'PATH' => getenv('PATH') ?: '/usr/local/bin:/usr/bin:/bin',
        'HOME' => getenv('HOME') ?: sys_get_temp_dir(),
        'APP_SERVICES_CACHE' => $services,
    ];
    $command = [PHP_BINARY, 'vendor/bin/testbench', 'claude-skills:setup', '--path='.$dir, ...$options];
    $process = proc_open($command, [0 => ['file', '/dev/null', 'r'], 1 => ['pipe', 'w'], 2 => ['redirect', 1]], $pipes, dirname(__DIR__, 2), $env);

    if (! is_resource($process)) {
        return [-1, 'could not start the child process'];
    }

    $output = (string) stream_get_contents($pipes[1]);
    fclose($pipes[1]);
    $code = proc_close($process);
    @unlink($services);

    return [$code, $output];
}

/**
 * The workbench files `workbench:install --basic --devtool` writes (orchestra/workbench 11.3.0), with the import
 * its ReplaceNamespaces action doubles, or the corrected one.
 */
function firstInstallWorkbench(string $dir, string $factoryNamespace): void
{
    @mkdir($dir.'/workbench/app/Models', 0777, true);
    @mkdir($dir.'/workbench/database/seeders', 0777, true);
    file_put_contents($dir.'/workbench/app/Models/User.php', <<<PHP
        <?php

        namespace Workbench\\App\\Models;

        use {$factoryNamespace}\\UserFactory;
        use Illuminate\\Database\\Eloquent\\Factories\\HasFactory;
        use Illuminate\\Foundation\\Auth\\User as Authenticatable;

        class User extends Authenticatable
        {
            /** @use HasFactory<UserFactory> */
            use HasFactory;
        }

        PHP);
    file_put_contents($dir.'/workbench/database/seeders/DatabaseSeeder.php', <<<PHP
        <?php

        namespace Workbench\\Database\\Seeders;

        use {$factoryNamespace}\\UserFactory;
        use Illuminate\\Database\\Seeder;

        class DatabaseSeeder extends Seeder
        {
            public function run(): void
            {
                UserFactory::new()->create();
            }
        }

        PHP);
}

// 1. No TTY and no --yes: nothing written, one line, exit 2 (row 305)
// =========================================================================

it('writes nothing, says there is no TTY and to rerun with --yes, and exits 2 when no TTY answers the prompt', function () {
    $dir = $this->project('app');
    $before = $this->snapshot($dir);

    [$code, $output] = firstInstallNoTty($dir);

    expect(firstInstallLines($output, '/\bTTY\b/', '/--yes\b/'))->toHaveCount(1)
        ->and($this->snapshot($dir))->toBe($before)
        ->and($code)->toBe(2);
})->group('R4', 'R8');

it('applies with --yes when no TTY is attached, and prints no TTY line', function () {
    $dir = $this->project('app');

    [$code, $output] = firstInstallNoTty($dir, ['--yes']);

    expect($code)->toBe(0)
        ->and(is_file($dir.'/.mcp.json'))->toBeTrue()
        ->and(firstInstallLines($output, '/\bTTY\b/'))->toBe([]);
})->group('R4', 'R8');

it('keeps --check at exit 1 with no TTY line when no TTY is attached', function () {
    $dir = $this->project('app');
    $before = $this->snapshot($dir);

    [$code, $output] = firstInstallNoTty($dir, ['--check']);

    expect($code)->toBe(1)
        ->and(firstInstallLines($output, '/\bTTY\b/'))->toBe([])
        ->and($this->snapshot($dir))->toBe($before);
})->group('R4', 'R8');

it('exits 0 with No changes and no TTY line when a set-up project has nothing to apply and no TTY is attached', function () {
    $dir = $this->applied('app', ['version' => 1]);

    [$code, $output] = firstInstallNoTty($dir);

    expect($output)->toContain('No changes.')
        ->and(firstInstallLines($output, '/\bTTY\b/'))->toBe([])
        ->and($code)->toBe(0);
})->group('R4', 'R8');

// 2. ddev restart after a run that writes DDEV files (row 306)
// =========================================================================

it('prints one ddev restart line after a first DDEV run writes the DDEV files', function (string $fixture, array $profile) {
    $dir = $this->project($fixture, ddev: true);
    $this->writeProfile($dir, $profile);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect(firstInstallLines($output, '/\bddev restart\b/'))->toHaveCount(1)
        ->and(is_file($dir.'/'.GitFiles::GITLEAKS_DOCKERFILE))->toBeTrue()
        ->and($code)->toBe(0);
})->with([
    'an app' => ['app', ['version' => 1]],
    'a package on the DDEV test database' => ['package', ['version' => 1, 'laravel' => ['test_database' => 'ddev']]],
])->group('R4', 'R8');

it('prints the ddev restart line when a rerun writes only one DDEV file', function (string $path) {
    $dir = $this->applied('package', ['version' => 1, 'laravel' => ['test_database' => 'ddev']], ddev: true);
    unlink($dir.'/'.$path);

    // R133: a rerun leaves a file the project deleted; --restore names the one to write again.
    [$code, $output] = $this->setupRun($dir, ['--yes' => true, '--restore' => [$path]]);

    expect(firstInstallLines($output, '/\bddev restart\b/'))->toHaveCount(1)
        ->and($this->diffPaths($output))->toBe([$path])
        ->and($code)->toBe(0);
})->with([
    'the gitleaks Dockerfile' => [GitFiles::GITLEAKS_DOCKERFILE],
    'the test database hook' => [DdevDatabasePlanner::PATH],
])->group('R4', 'R8');

it('prints no ddev restart line when a run writes no DDEV file', function (string $case) {
    if ($case === 'host') {
        $dir = $this->project('app');
        $this->writeProfile($dir, ['version' => 1]);
        [, $output] = $this->setupRun($dir, ['--yes' => true]);
    } elseif ($case === 'rerun') {
        $dir = $this->applied('package', ['version' => 1, 'laravel' => ['test_database' => 'ddev']], ddev: true);
        [, $output] = $this->setupRun($dir, ['--yes' => true]);
    } elseif ($case === 'other file') {
        $dir = $this->applied('package', ['version' => 1, 'laravel' => ['test_database' => 'ddev']], ddev: true);
        unlink($dir.'/'.RunnerGuidelinePlanner::PATH);
        // R133: --restore names the deleted file the rerun writes again.
        [, $output] = $this->setupRun($dir, ['--yes' => true, '--restore' => [RunnerGuidelinePlanner::PATH]]);
        expect($this->diffPaths($output))->toBe([RunnerGuidelinePlanner::PATH])
            ->and(is_file($dir.'/'.RunnerGuidelinePlanner::PATH))->toBeTrue();
    } else {
        $dir = $this->project('app', ddev: true);
        [, $output] = $this->setupRun($dir, ['--check' => true]);
    }

    expect(firstInstallLines($output, '/\bddev restart\b/'))->toBe([]);
})->with([
    'a host app' => ['host'],
    'a DDEV rerun with nothing to apply' => ['rerun'],
    'a DDEV rerun that writes only the runner guideline' => ['other file'],
    'a --check run, which writes nothing' => ['check'],
])->group('R4', 'R8');

// 3. --check reports the doubled workbench import (row 307)
// =========================================================================

it('reports each workbench file with the doubled Workbench\\Workbench\\ import in --check and exits 1', function () {
    $dir = $this->applied('package', ['version' => 1]);
    firstInstallWorkbench($dir, 'Workbench\\Workbench\\Database\\Factories');

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(firstInstallLines($output, '#workbench/app/Models/User\.php#', '/Workbench\\\\Workbench\\\\/'))->toHaveCount(1)
        ->and(firstInstallLines($output, '#workbench/database/seeders/DatabaseSeeder\.php#', '/Workbench\\\\Workbench\\\\/'))->toHaveCount(1)
        ->and($this->diffPaths($output))->toBe([])
        ->and($code)->toBe(1);
})->group('R4', 'R8');

it('reports nothing for the corrected workbench import, and --check exits 0', function () {
    $dir = $this->applied('package', ['version' => 1]);
    firstInstallWorkbench($dir, 'Workbench\\Database\\Factories');

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(firstInstallLines($output, '/Workbench\\\\Workbench\\\\/'))->toBe([])
        ->and($output)->toContain('No changes.')
        ->and($code)->toBe(0);
})->group('R4', 'R8');
