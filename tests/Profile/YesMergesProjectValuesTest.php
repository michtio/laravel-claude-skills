<?php

declare(strict_types=1);

/**
 * Under `--yes` the setup still merges into the PHPUnit file, keeping the project's own values, and every file that
 * follows the test database follows the one the project keeps.
 *
 * Requirements R86 and R87 (amended 2026-12-01). A test database pin that names the development database is changed
 * on a yes, `--yes` included, and reported. The DDEV post-start hook and the CI database service create the kept
 * test database, not only `<slug>_test`. A pin the project forced to a value of its own is kept under `--yes` while
 * the missing pins are still added; `--restore=phpunit.xml` on the next run writes the setup's values.
 *
 * Requirement R133 narrows that to a first install, a project the setup never ran on. On a rerun (the setup wrote a
 * manifest before) a PHPUnit file the project changed is left as it is under `--yes`, with no merge and no missing pin
 * added; `--restore=phpunit.xml` writes the setup's version, and `--replace` writes nothing there.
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
    'a name with digits and underscores' => ['shop_2_test'],
])->group('R86');

it('puts no kept test database name into the CI workflow when it is not a plain identifier', function (string $database) {
    $dir = yesMergesProject($this, $database);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);
    $workflow = (string) file_get_contents($dir.'/.github/workflows/claude-skills-gate.yml');

    expect($code)->toBe(0)
        ->and($workflow)->not->toContain('secrets.A')
        ->and($workflow)->not->toContain("shop's")
        ->and($workflow)->not->toContain('MYSQL_DATABASE')
        ->and(OwnProjectFiles::pinned((string) file_get_contents($dir.'/phpunit.xml'), 'DB_DATABASE'))->toBe(['env:'.$database, 'server:'.$database])
        ->and($output)->toContain('is not a plain identifier')
        ->and($output)->toContain('the CI database service do not create it');
})->with([
    'an expression' => ['x${{ secrets.A }}'],
    'a quote' => ["shop's_test"],
    'a hyphen' => ['app-test'],
])->group('R86');

it('keeps a non-stock unforced PHPUnit value of the project under --yes and replaces a stock one', function () {
    // A first install: the setup never ran here. The project's own queue and a stock cache and session, all three unforced.
    $dir = yesMergesProject($this, OwnProjectFiles::OWN_TEST_DATABASE);
    $phpunit = preg_replace(
        [
            '#<env name="QUEUE_CONNECTION" value="sync" force="true"/>#',
            '#<env name="CACHE_STORE" value="array" force="true"/>#',
            '#<env name="SESSION_DRIVER" value="array" force="true"/>#',
        ],
        [
            '<env name="QUEUE_CONNECTION" value="database"/>',
            '<env name="CACHE_STORE" value="file"/>',
            '<env name="SESSION_DRIVER" value="redis"/>',
        ],
        (string) file_get_contents($dir.'/phpunit.xml'),
    );
    file_put_contents($dir.'/phpunit.xml', $phpunit);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);
    $after = (string) file_get_contents($dir.'/phpunit.xml');

    expect($code)->toBe(0)
        ->and(OwnProjectFiles::pinned($after, 'QUEUE_CONNECTION'))->toContain('env:database')
        ->and($after)->toContain('<env name="QUEUE_CONNECTION" value="database"/>')
        ->and(OwnProjectFiles::pinned($after, 'SESSION_DRIVER'))->toContain('env:redis')
        ->and(OwnProjectFiles::pinned($after, 'CACHE_STORE'))->toBe(['env:array'])
        ->and($output)->toContain('--restore=phpunit.xml');

    [$code] = $this->setupRun($dir, ['--yes' => true, '--restore' => ['phpunit.xml']]);
    $replaced = (string) file_get_contents($dir.'/phpunit.xml');

    expect($code)->toBe(0)
        ->and(OwnProjectFiles::pinned($replaced, 'QUEUE_CONNECTION'))->toBe(['env:sync', 'server:sync'])
        ->and(OwnProjectFiles::pinned($replaced, 'SESSION_DRIVER'))->toBe(['env:array']);
})->group('R86', 'R87');

it('leaves a PHPUnit file the project changed after a setup run as it is under --yes and writes the setup\'s with --restore', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    $edited = preg_replace(
        [
            '#<env name="QUEUE_CONNECTION" value="sync" force="true"/>#',
            '#<env name="CACHE_STORE" value="array" force="true"/>#',
        ],
        [
            '<env name="QUEUE_CONNECTION" value="database"/>',
            '<env name="CACHE_STORE" value="file"/>',
        ],
        (string) file_get_contents($dir.'/phpunit.xml'),
    );
    file_put_contents($dir.'/phpunit.xml', $edited);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and((string) file_get_contents($dir.'/phpunit.xml'))->toBe($edited)
        ->and($output)->toContain('--restore=phpunit.xml');

    $this->setupRun($dir, ['--yes' => true]);

    expect((string) file_get_contents($dir.'/phpunit.xml'))->toBe($edited);

    [$code] = $this->setupRun($dir, ['--yes' => true, '--restore' => ['phpunit.xml']]);
    $restored = (string) file_get_contents($dir.'/phpunit.xml');

    expect($code)->toBe(0)
        ->and(OwnProjectFiles::pinned($restored, 'QUEUE_CONNECTION'))->toBe(['env:sync', 'server:sync'])
        ->and(OwnProjectFiles::pinned($restored, 'CACHE_STORE'))->toBe(['env:array']);
})->group('R133', 'AC244');

/**
 * The project's own files on a MySQL development database, with a PHPUnit file whose `<php>` block is the given
 * unforced `<env>` lines (the shape of Laravel's skeleton).
 *
 * @param list<array{string, string}> $env
 */
function yesMergesSkeletonProject($test, array $env): string
{
    $dir = yesMergesProject($test, OwnProjectFiles::OWN_TEST_DATABASE);
    $lines = array_map(static fn (array $pair): string => '        <env name="'.$pair[0].'" value="'.$pair[1].'"/>', $env);
    $phpunit = (string) preg_replace('#<php>.*?</php>#s', "<php>\n".implode("\n", $lines)."\n    </php>", (string) file_get_contents($dir.'/phpunit.xml'));
    file_put_contents($dir.'/phpunit.xml', $phpunit);

    return $dir;
}

it('keeps an own unforced sqlite file pin on a server-database project under --yes', function () {
    $dir = yesMergesSkeletonProject($this, [['APP_ENV', 'testing'], ['DB_CONNECTION', 'sqlite'], ['DB_DATABASE', 'database/testing.sqlite']]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);
    $after = (string) file_get_contents($dir.'/phpunit.xml');

    expect($code)->toBe(0)
        ->and(OwnProjectFiles::pinned($after, 'DB_DATABASE'))->toBe(['env:database/testing.sqlite'])
        ->and(OwnProjectFiles::pinned($after, 'DB_CONNECTION'))->toBe(['env:sqlite'])
        ->and(OwnProjectFiles::pinned($after, 'CACHE_STORE'))->toBe(['env:array']);
})->group('R86', 'R87');

it('still replaces Laravel\'s stock sqlite in-memory pair on a server-database project under --yes', function () {
    $dir = yesMergesSkeletonProject($this, [['APP_ENV', 'testing'], ['DB_CONNECTION', 'sqlite'], ['DB_DATABASE', ':memory:']]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);
    $after = (string) file_get_contents($dir.'/phpunit.xml');

    expect($code)->toBe(0)
        ->and(OwnProjectFiles::pinned($after, 'DB_CONNECTION'))->toBe(['env:mysql', 'server:mysql'])
        ->and(OwnProjectFiles::pinned($after, 'DB_DATABASE'))->toBe(['env:storefront_test', 'server:storefront_test']);
})->group('R86', 'R87');

it('writes no DDEV hook for a kept test database that is not a plain identifier and says to create it', function () {
    $dir = yesMergesProject($this, 'app-test', ddev: true);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and(is_file($dir.'/.ddev/config.claude-skills.yaml'))->toBeFalse()
        ->and(OwnProjectFiles::pinned((string) file_get_contents($dir.'/phpunit.xml'), 'DB_DATABASE'))->toBe(['env:app-test', 'server:app-test'])
        ->and($output)->toContain('The test database app-test');
})->group('R86');

it('keeps a pin the project forced to its own value under --yes and still adds the missing pins', function () {
    // A first install: the setup never ran here.
    $dir = yesMergesProject($this, OwnProjectFiles::OWN_TEST_DATABASE);
    $edited = str_replace(
        ['<env name="CACHE_STORE" value="array" force="true"/>', '        <env name="MAIL_MAILER" value="array" force="true"/>'."\n"],
        ['<env name="CACHE_STORE" value="redis" force="true"/>', ''],
        (string) file_get_contents($dir.'/phpunit.xml'),
    );
    file_put_contents($dir.'/phpunit.xml', $edited);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);
    $after = (string) file_get_contents($dir.'/phpunit.xml');

    expect($code)->toBe(0)
        ->and(OwnProjectFiles::pinned($after, 'CACHE_STORE'))->toBe(['env:redis'])
        ->and(OwnProjectFiles::pinned($after, 'MAIL_MAILER'))->toBe(['env:array', 'server:array'])
        ->and($output)->toContain('--restore=phpunit.xml');

    // A second run keeps it too: the kept value never turns into a replacement.
    $this->setupRun($dir, ['--yes' => true]);

    expect(OwnProjectFiles::pinned((string) file_get_contents($dir.'/phpunit.xml'), 'CACHE_STORE'))->toBe(['env:redis']);

    [$code] = $this->setupRun($dir, ['--yes' => true, '--restore' => ['phpunit.xml']]);

    expect($code)->toBe(0)
        ->and(OwnProjectFiles::pinned((string) file_get_contents($dir.'/phpunit.xml'), 'CACHE_STORE'))->toBe(['env:array']);
})->group('R86', 'R87');

it('says when --replace names a file the run does not replace', function () {
    $dir = $this->project('app');

    [$code, $output] = $this->setupRun($dir, ['--yes' => true, '--replace' => ['README.md']]);

    expect($code)->toBe(0)
        ->and($output)->toContain('--replace=README.md: the setup does not replace that file in this run');
})->group('R87');
