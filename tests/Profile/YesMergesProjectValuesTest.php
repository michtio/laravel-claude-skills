<?php

declare(strict_types=1);

/**
 * Under `--yes` the setup still merges into the PHPUnit file, keeping the project's own values, and every file that
 * follows the test database follows the one the project keeps.
 *
 * Requirements R86 and R87 (amended 2026-12-01). A test database pin that names the development database is changed
 * on a yes, `--yes` included, and reported. The DDEV post-start hook and the CI database service create the kept
 * test database, not only `<slug>_test`. A pin the project forced to a value of its own is kept under `--yes` while
 * the missing pins are still added; `--replace=phpunit.xml` writes the setup's values.
 */

use Michtio\LaravelClaudeSkills\Tests\Support\OwnProjectFiles;
use Symfony\Component\Yaml\Yaml;

/**
 * The `app` fixture with the project's own files and a PHPUnit file pinning $database (DDEV optional).
 */
function yesMergesProject($test, string $database, bool $ddev = false): string
{
    $dir = $test->project('app', ddev: $ddev);
    OwnProjectFiles::install($dir, OwnProjectFiles::stepsComplete(), OwnProjectFiles::strictHook(), $database);

    return $dir;
}

it('changes a pin that names the development database under --yes and reports it', function () {
    $dir = yesMergesProject($this, OwnProjectFiles::DEV_DATABASE);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);
    $after = (string) file_get_contents($dir.'/phpunit.xml');

    expect($code)->toBe(0)
        ->and(OwnProjectFiles::pinned($after, 'DB_DATABASE'))->toBe(['env:'.OwnProjectFiles::SETUP_TEST_DATABASE, 'server:'.OwnProjectFiles::SETUP_TEST_DATABASE])
        ->and(OwnProjectFiles::pinned($after, 'APP_NAME'))->toBe(['env:Storefront'])
        ->and($output)->toContain('phpunit.xml pins DB_DATABASE to storefront, the development database')
        ->and($output)->toContain('Updated phpunit.xml');
})->group('R86');

it('changes a server twin that names the development database under --yes, keeping the own test database', function () {
    $dir = yesMergesProject($this, OwnProjectFiles::OWN_TEST_DATABASE);
    $phpunit = str_replace('<server name="DB_DATABASE" value="app_test"/>', '<server name="DB_DATABASE" value="storefront"/>', (string) file_get_contents($dir.'/phpunit.xml'));
    file_put_contents($dir.'/phpunit.xml', $phpunit);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and(OwnProjectFiles::pinned((string) file_get_contents($dir.'/phpunit.xml'), 'DB_DATABASE'))->toBe(['env:app_test', 'server:app_test'])
        ->and($output)->toContain('pins DB_DATABASE to storefront, the development database');
})->group('R86');

it('writes a DDEV hook that creates the test database the project keeps', function () {
    $dir = yesMergesProject($this, OwnProjectFiles::OWN_TEST_DATABASE, ddev: true);

    $this->setupRun($dir, ['--yes' => true]);

    $exec = Yaml::parse((string) file_get_contents($dir.'/.ddev/config.claude-skills.yaml'))['hooks']['post-start'][0]['exec'];

    expect($exec)->toContain('CREATE DATABASE IF NOT EXISTS app_test')
        ->not->toContain(OwnProjectFiles::SETUP_TEST_DATABASE);
})->group('R86');

it('gives the CI database service the test database the project keeps', function (string $database) {
    $dir = yesMergesProject($this, $database);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    $this->setupRun($dir, ['--yes' => true]);

    $workflow = Yaml::parse((string) file_get_contents($dir.'/.github/workflows/claude-skills-gate.yml'));
    $services = $workflow['jobs']['gate']['services'] ?? [];
    $names = array_map(static fn (array $service): ?string => $service['env']['MYSQL_DATABASE'] ?? null, $services);

    expect(array_values(array_filter($names)))->toBe([$database]);
})->with([
    'a plain name' => [OwnProjectFiles::OWN_TEST_DATABASE],
    'a name with a quote' => ["shop's_test"],
])->group('R86');

it('writes no DDEV hook for a kept test database that is not a plain identifier and says to create it', function () {
    $dir = yesMergesProject($this, 'app-test', ddev: true);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and(is_file($dir.'/.ddev/config.claude-skills.yaml'))->toBeFalse()
        ->and(OwnProjectFiles::pinned((string) file_get_contents($dir.'/phpunit.xml'), 'DB_DATABASE'))->toBe(['env:app-test', 'server:app-test'])
        ->and($output)->toContain('The test database app-test');
})->group('R86');

it('keeps a pin the project forced to its own value under --yes and still adds the missing pins', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    $edited = str_replace(
        ['<env name="CACHE_STORE" value="array" force="true"/>', '<env name="MAIL_MAILER" value="array" force="true"/>'],
        ['<env name="CACHE_STORE" value="redis" force="true"/>', ''],
        (string) file_get_contents($dir.'/phpunit.xml'),
    );
    file_put_contents($dir.'/phpunit.xml', $edited);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);
    $after = (string) file_get_contents($dir.'/phpunit.xml');

    expect($code)->toBe(0)
        ->and(OwnProjectFiles::pinned($after, 'CACHE_STORE'))->toBe(['env:redis'])
        ->and(OwnProjectFiles::pinned($after, 'MAIL_MAILER'))->toBe(['env:array', 'server:array'])
        ->and($output)->toContain('--replace=phpunit.xml');

    // A second run keeps it too: the kept value never turns into a replacement.
    $this->setupRun($dir, ['--yes' => true]);

    expect(OwnProjectFiles::pinned((string) file_get_contents($dir.'/phpunit.xml'), 'CACHE_STORE'))->toBe(['env:redis']);

    [$code] = $this->setupRun($dir, ['--yes' => true, '--replace' => ['phpunit.xml']]);

    expect($code)->toBe(0)
        ->and(OwnProjectFiles::pinned((string) file_get_contents($dir.'/phpunit.xml'), 'CACHE_STORE'))->toBe(['env:array']);
})->group('R86', 'R87');

it('says when --replace names a file the run does not replace', function () {
    $dir = $this->project('app');

    [$code, $output] = $this->setupRun($dir, ['--yes' => true, '--replace' => ['README.md']]);

    expect($code)->toBe(0)
        ->and($output)->toContain('--replace=README.md: the setup does not replace that file in this run');
})->group('R87');
