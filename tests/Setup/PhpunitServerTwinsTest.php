<?php

declare(strict_types=1);

/**
 * Gate tests for the `<server>` twins of the forced database pins (R111, AC216). Contract: tests/S12w/CONTRACT.md.
 *
 * Laravel reads $_SERVER before $_ENV, and PHPUnit's forced `<env>` cannot beat a variable the process already
 * carries (an exported DB_DATABASE in the container). Every forced DB_* pin the setup writes to the PHPUnit file
 * therefore has a `<server name="X" value="v"/>` twin with the same value, and a second run changes nothing.
 *
 * The pins counted are the forced `<env>` elements named DB_URL, DB_CONNECTION and DB_DATABASE, the ones the setup
 * writes; a DB_ element a project forces itself (DB_HOST) is not written by the setup and is not counted. The pins
 * that are not DB_* (APP_ENV, CACHE_STORE, SESSION_DRIVER, BCRYPT_ROUNDS) are not part of this gate: locked tests
 * pin their twins as absent or free.
 *
 * Green by design: the twins are written today; mutation line: dropping DB_URL, DB_CONNECTION or DB_DATABASE from
 * PhpunitPlanner::SERVER_TWINS turns the tests below red.
 */

use Illuminate\Support\Facades\Artisan;

const TWIN_DATABASE_PINS = ['DB_URL', 'DB_CONNECTION', 'DB_DATABASE'];

/**
 * Run the setup and return [exit code, output].
 *
 * @param  array<string, mixed>  $options
 * @return array{0: int, 1: string}
 */
function twinSetup(string $dir, array $options): array
{
    $code = Artisan::call('claude-skills:setup', ['--path' => $dir] + $options);

    return [$code, Artisan::output()];
}

/**
 * The elements of the PHPUnit file's `<php>` block: forced `<env>` values by name, and `<server>` values by name.
 *
 * @return array{env: array<string, string>, server: array<string, string>}
 */
function twinPins(string $path): array
{
    expect(is_file($path))->toBeTrue("no PHPUnit file at $path");
    $document = simplexml_load_string((string) file_get_contents($path));
    $pins = ['env' => [], 'server' => []];

    foreach ($document->php->env ?? [] as $element) {
        if ((string) ($element['force'] ?? '') === 'true') {
            $pins['env'][(string) $element['name']] = (string) $element['value'];
        }
    }

    foreach ($document->php->server ?? [] as $element) {
        $pins['server'][(string) $element['name']] = (string) $element['value'];
    }

    return $pins;
}

/**
 * Assert each forced database pin the setup writes has a `<server>` twin with the same value.
 */
function twinExpectEveryDatabasePinTwinned(string $path): void
{
    $pins = twinPins($path);

    foreach (TWIN_DATABASE_PINS as $name) {
        expect($pins['env'])->toHaveKey($name);
        expect(array_key_exists($name, $pins['server']))->toBeTrue("no <server> twin for $name");
        expect($pins['server'][$name])->toBe($pins['env'][$name]);
    }
}

it('gives every forced database pin a server twin with the same value', function (string $fixture, bool $ddev, ?string $connection, string $file) {
    $dir = $this->project($fixture, ddev: $ddev);

    if ($connection !== null) {
        file_put_contents($dir.'/.env.example', "DB_CONNECTION={$connection}\n");
    }

    [$code] = twinSetup($dir, ['--yes' => true]);

    expect($code)->toBe(0);
    twinExpectEveryDatabasePinTwinned($dir.'/'.$file);
})->with([
    'app on mysql under DDEV' => ['app', true, null, 'phpunit.xml'],
    'app on pgsql from .env.example' => ['app', false, 'pgsql', 'phpunit.xml'],
    'app on sqlite' => ['app', false, null, 'phpunit.xml'],
    'package' => ['package', false, null, 'phpunit.xml.dist'],
])->group('R111', 'AC216');

it('adds the missing twins to a file an earlier setup wrote with forced pins and only the queue twin', function () {
    $dir = $this->project('app', ddev: true);
    file_put_contents($dir.'/phpunit.xml', <<<'XML'
<?xml version="1.0" encoding="UTF-8"?>
<phpunit xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" bootstrap="vendor/autoload.php">
    <testsuites>
        <testsuite name="Unit">
            <directory>tests/Unit</directory>
        </testsuite>
    </testsuites>
    <php>
        <env name="APP_ENV" value="testing" force="true"/>
        <env name="CACHE_STORE" value="array" force="true"/>
        <env name="DB_CONNECTION" value="mysql" force="true"/>
        <env name="DB_DATABASE" value="shop_test" force="true"/>
        <env name="QUEUE_CONNECTION" value="sync" force="true"/>
        <env name="SESSION_DRIVER" value="array" force="true"/>
        <server name="QUEUE_CONNECTION" value="sync"/>
    </php>
</phpunit>
XML);

    [$checkCode] = twinSetup($dir, ['--check' => true]);
    [$code] = twinSetup($dir, ['--yes' => true]);
    $pins = twinPins($dir.'/phpunit.xml');

    expect($checkCode)->toBe(1)
        ->and($code)->toBe(0)
        ->and($pins['env']['DB_DATABASE'])->toBe('shop_test')
        ->and($pins['server']['DB_DATABASE'])->toBe('shop_test')
        ->and($pins['server']['DB_CONNECTION'])->toBe('mysql');
    twinExpectEveryDatabasePinTwinned($dir.'/phpunit.xml');
})->group('R111', 'AC216');

it('changes nothing on a rerun', function (string $fixture, bool $ddev, string $file) {
    $dir = $this->project($fixture, ddev: $ddev);
    twinSetup($dir, ['--yes' => true]);
    $before = (string) file_get_contents($dir.'/'.$file);

    [$code, $output] = twinSetup($dir, ['--yes' => true]);
    [$checkCode, $checkOutput] = twinSetup($dir, ['--check' => true]);

    expect($code)->toBe(0)
        ->and($output)->toContain('No changes.')
        ->and((string) file_get_contents($dir.'/'.$file))->toBe($before)
        ->and($checkCode)->toBe(0)
        ->and($checkOutput)->toContain('No changes.');
    twinExpectEveryDatabasePinTwinned($dir.'/'.$file);
})->with([
    'app under DDEV' => ['app', true, 'phpunit.xml'],
    'package' => ['package', false, 'phpunit.xml.dist'],
])->group('R111', 'AC216');
