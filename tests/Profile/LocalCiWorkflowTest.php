<?php

declare(strict_types=1);

/**
 * The setup-owned CI workflow runs on a local Docker runner (act, or a runner on a private network) as it runs on a
 * GitHub-hosted runner: no fixed host port that collides with a local MySQL, DDEV or Redis, service hosts and ports a
 * local runner can override through workflow variables, and gitleaks installed for the runner's architecture.
 * Requirement R28 (AC33, AC34). Gaps row 349. Contract: tests/S12e/CONTRACT.md, section 2.
 *
 * Pinned: each service's `ports` entry is `${{ vars.CI_<KEY>_HOST_PORT || <port> }}:<port>` (the host port from its own
 * optional variable, the engine's port by default), and the env the `composer test` step runs with (its own `env`
 * over the job's) reads `vars.CI_DB_HOST`, `vars.CI_DB_PORT`, `vars.CI_REDIS_HOST` and `vars.CI_REDIS_PORT` with the
 * GitHub-hosted defaults (`127.0.0.1` and the engine's port). The job-level env keeps its literal values, which
 * tests/Profile/S9bTestDatabaseTest.php locks. The gitleaks step picks its archive by `uname -m` and checks it with
 * `sha256sum -c` against gitleaks' own checksums (gitleaks_8.30.1_checksums.txt); the step's script runs here with
 * stubbed `uname`, `curl`, `sha256sum` and `tar`, so no network is used.
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;
use Symfony\Component\Yaml\Yaml;

const LOCAL_CI_GITLEAKS_VERSION = '8.30.1';

const LOCAL_CI_GITLEAKS_X64 = '551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb';

const LOCAL_CI_GITLEAKS_ARM64 = 'e4a487ee7ccd7d3a7f7ec08657610aa3606637dab924210b3aee62570fb4b080';

/**
 * A package on the DDEV test database (engine and version faked) with a redis service and CI on; the caller runs
 * the setup (setupRun is protected) and reads the gate job with localCiGateJob().
 */
function localCiProject($test, string $engine, string $version): string
{
    $test->fakeDdevDatabase(['type' => $engine, 'version' => $version]);
    $dir = $test->project('package', ddev: true);
    $test->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'test_database' => 'ddev', 'ci_services' => ['redis']]]);

    return $dir;
}

/**
 * The gate job of the written workflow.
 *
 * @return array<string, mixed>
 */
function localCiGateJob(string $dir): array
{
    $workflow = Yaml::parse((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW));

    return is_array($workflow['jobs']['gate'] ?? null) ? $workflow['jobs']['gate'] : [];
}

/**
 * The env the `composer test` step runs with: the job's env with the step's own env on top.
 *
 * @param array<string, mixed> $job
 * @return array<string, string>
 */
function localCiGateEnv(array $job): array
{
    foreach ($job['steps'] ?? [] as $step) {
        if (is_array($step) && trim((string) ($step['run'] ?? '')) === 'composer test') {
            return array_map('strval', array_merge($job['env'] ?? [], $step['env'] ?? []));
        }
    }

    return [];
}

/**
 * Run the workflow's gitleaks step as bash would, with `uname -m` answering $arch and curl, sha256sum and tar stubbed:
 * [exit code, every URL curl was asked for, everything sha256sum read].
 *
 * @param array<string, mixed> $job
 * @return array{int, string, string}
 */
function localCiRunGitleaksStep(array $job, string $arch): array
{
    $step = null;
    foreach ($job['steps'] ?? [] as $candidate) {
        $run = is_array($candidate) ? (string) ($candidate['run'] ?? '') : '';
        if (str_contains($run, 'gitleaks') && str_contains($run, 'curl')) {
            $step = $candidate;
        }
    }
    expect($step)->not->toBeNull('the workflow has no step that downloads gitleaks');

    $tmp = sys_get_temp_dir().'/lcs-gitleaks-'.bin2hex(random_bytes(6));
    mkdir($tmp.'/bin', 0777, true);
    mkdir($tmp.'/home', 0777, true);
    $stubs = [
        'uname' => "#!/bin/sh\nif [ \"\$1\" = \"-m\" ]; then echo \"\$FAKE_ARCH\"; else echo Linux; fi\n",
        'curl' => "#!/bin/sh\nout=''\nprev=''\nfor a in \"\$@\"; do\n  [ \"\$prev\" = '-o' ] && out=\"\$a\"\n  case \"\$a\" in https://*) echo \"\$a\" >> \"\$STUB_DIR/curl.log\" ;; esac\n  prev=\"\$a\"\ndone\n[ -n \"\$out\" ] && : > \"\$out\"\nexit 0\n",
        'sha256sum' => "#!/bin/sh\ncat >> \"\$STUB_DIR/sha.log\"\necho \"\$@\" >> \"\$STUB_DIR/sha.log\"\nexit 0\n",
        'tar' => "#!/bin/sh\nexit 0\n",
    ];
    foreach ($stubs as $name => $body) {
        file_put_contents($tmp.'/bin/'.$name, $body);
        chmod($tmp.'/bin/'.$name, 0755);
    }
    file_put_contents($tmp.'/step.sh', (string) $step['run']);

    $env = array_map('strval', $step['env'] ?? []) + [
        'PATH' => $tmp.'/bin:/usr/bin:/bin',
        'FAKE_ARCH' => $arch,
        'STUB_DIR' => $tmp,
        'RUNNER_TEMP' => $tmp,
        'HOME' => $tmp.'/home',
        'GITHUB_PATH' => $tmp.'/github_path',
        'GITHUB_ENV' => $tmp.'/github_env',
    ];
    $vars = '';
    foreach ($env as $key => $value) {
        $vars .= ' '.$key.'='.escapeshellarg($value);
    }
    exec('env -i'.$vars.' bash -e '.escapeshellarg($tmp.'/step.sh').' 2>&1', $out, $code);

    $curl = (string) @file_get_contents($tmp.'/curl.log');
    $sha = (string) @file_get_contents($tmp.'/sha.log');
    exec('rm -rf '.escapeshellarg($tmp));

    return [$code, $curl, $sha];
}

it('takes each service host port from a workflow variable, never a fixed host port', function (string $engine, string $version, string $port) {
    $dir = localCiProject($this, $engine, $version);
    $this->setupRun($dir, ['--yes' => true]);
    $job = localCiGateJob($dir);
    $services = $job['services'] ?? [];

    expect($services)->toHaveKeys(['database', 'redis']);

    $expected = ['database' => ['CI_DB_HOST_PORT', $port], 'redis' => ['CI_REDIS_HOST_PORT', '6379']];
    foreach ($expected as $service => [$variable, $containerPort]) {
        $ports = array_map('strval', $services[$service]['ports'] ?? []);

        expect($ports)->toHaveCount(1)
            ->and($ports[0])->toMatch('/^\$\{\{\s*vars\.'.$variable.'\s*\|\|\s*\'?'.$containerPort.'\'?\s*\}\}:'.$containerPort.'$/');
    }
})->with([
    'mariadb' => ['mariadb', '11.8', '3306'],
    'postgres' => ['postgres', '17', '5432'],
])->group('R28', 'AC33');

it('runs composer test with service hosts and ports a local runner can override', function (string $engine, string $version, string $port) {
    $dir = localCiProject($this, $engine, $version);
    $this->setupRun($dir, ['--yes' => true]);
    $env = localCiGateEnv(localCiGateJob($dir));

    $default = static fn (string $variable, string $value): string => '/^\$\{\{\s*vars\.'.$variable.'\s*\|\|\s*\'?'.preg_quote($value, '/').'\'?\s*\}\}$/';

    expect($env['DB_HOST'] ?? '')->toMatch($default('CI_DB_HOST', '127.0.0.1'))
        ->and($env['DB_PORT'] ?? '')->toMatch($default('CI_DB_PORT', $port))
        ->and($env['REDIS_HOST'] ?? '')->toMatch($default('CI_REDIS_HOST', '127.0.0.1'))
        ->and($env['REDIS_PORT'] ?? '')->toMatch($default('CI_REDIS_PORT', '6379'));
})->with([
    'mariadb' => ['mariadb', '11.8', '3306'],
    'postgres' => ['postgres', '17', '5432'],
])->group('R28', 'AC33');

it('downloads and checks the gitleaks archive for the runner architecture', function (string $arch, string $archive, string $sum, string $otherSum) {
    $dir = localCiProject($this, 'mariadb', '11.8');
    $this->setupRun($dir, ['--yes' => true]);
    [$code, $curl, $sha] = localCiRunGitleaksStep(localCiGateJob($dir), $arch);

    expect($curl)->toContain('/v'.LOCAL_CI_GITLEAKS_VERSION.'/gitleaks_'.LOCAL_CI_GITLEAKS_VERSION.'_'.$archive.'.tar.gz')
        ->and($sha)->toContain($sum)
        ->and($sha)->not->toContain($otherSum)
        ->and($code)->toBe(0);
})->with([
    'x86_64' => ['x86_64', 'linux_x64', LOCAL_CI_GITLEAKS_X64, LOCAL_CI_GITLEAKS_ARM64],
    'aarch64' => ['aarch64', 'linux_arm64', LOCAL_CI_GITLEAKS_ARM64, LOCAL_CI_GITLEAKS_X64],
    'arm64' => ['arm64', 'linux_arm64', LOCAL_CI_GITLEAKS_ARM64, LOCAL_CI_GITLEAKS_X64],
])->group('R28', 'AC34');

it('fails the gitleaks step on an architecture it has no pinned archive for, before downloading', function () {
    $dir = localCiProject($this, 'mariadb', '11.8');
    $this->setupRun($dir, ['--yes' => true]);
    [$code, $curl] = localCiRunGitleaksStep(localCiGateJob($dir), 's390x');

    expect($curl)->toBe('')
        ->and($code)->not->toBe(0);
})->group('R28', 'AC34');
