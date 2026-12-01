<?php

declare(strict_types=1);

/**
 * A test database pin that names the development database is reported, and changed only on a yes.
 *
 * Requirement R86, AC191. The PHPUnit file keeps the project's own env values, the test database name included; the
 * one exception is a test database pin equal to the development database (the one `.env` names), which a suite
 * would then run against and wipe. The setup reports that pin and changes it only after a yes at the prompt. The
 * project here names `storefront` in `.env` and in its composer name, so the setup's own pin would be
 * `storefront_test`. What `--yes` does with such a pin is not stated by the criteria and is not pinned here.
 * Contract: tests/S12r/CONTRACT.md, section 4.
 */

use Michtio\LaravelClaudeSkills\Tests\Support\OwnProjectFiles;

/**
 * The `app` fixture with a PHPUnit file that pins $database, not yet set up.
 */
function devPinProject($test, string $database): string
{
    $dir = $test->project('app');
    OwnProjectFiles::install($dir, OwnProjectFiles::stepsComplete(), OwnProjectFiles::strictHook(), $database);

    return $dir;
}

/**
 * The output lines, outside the diffs, that name the pin and the development database.
 *
 * @return list<string>
 */
function devPinReportLines(string $output): array
{
    return array_values(array_filter(
        OwnProjectFiles::reportLines($output),
        static fn (string $line): bool => str_contains($line, 'DB_DATABASE') && str_contains($line, OwnProjectFiles::DEV_DATABASE),
    ));
}

it('reports a test database pin that names the development database and leaves the file alone without a yes', function (array $options, int $exit) {
    $dir = devPinProject($this, OwnProjectFiles::DEV_DATABASE);
    $before = (string) file_get_contents($dir.'/phpunit.xml');

    [$code, $output] = OwnProjectFiles::run($dir, array_values($options));

    expect(devPinReportLines($output))->not->toBe([])
        ->and(file_get_contents($dir.'/phpunit.xml'))->toBe($before)
        ->and($code)->toBe($exit);
})->with([
    '--check' => [['--check'], 1],
    'no answer to the prompt (-n)' => [['--no-interaction'], 2],
])->group('R86', 'AC191');

it('changes a pin that names the development database after a yes at the prompt, and only that pin', function () {
    $dir = devPinProject($this, OwnProjectFiles::DEV_DATABASE);

    $this->artisan('claude-skills:setup', ['--path' => $dir])
        ->expectsConfirmation('Apply these changes?', 'no')
        ->assertExitCode(0);

    expect(OwnProjectFiles::pinned((string) file_get_contents($dir.'/phpunit.xml'), 'DB_DATABASE'))
        ->toBe(['env:'.OwnProjectFiles::DEV_DATABASE, 'server:'.OwnProjectFiles::DEV_DATABASE]);

    $this->artisan('claude-skills:setup', ['--path' => $dir])
        ->expectsConfirmation('Apply these changes?', 'yes')
        ->assertExitCode(0);

    $after = (string) file_get_contents($dir.'/phpunit.xml');

    expect(OwnProjectFiles::pinned($after, 'DB_DATABASE'))
        ->toBe(['env:'.OwnProjectFiles::SETUP_TEST_DATABASE, 'server:'.OwnProjectFiles::SETUP_TEST_DATABASE])
        ->and(OwnProjectFiles::pinned($after, 'APP_NAME'))->toBe(['env:Storefront']);
})->group('R86', 'AC191');

it('reports nothing about a test database pin that differs from the development database', function () {
    $dir = devPinProject($this, OwnProjectFiles::OWN_TEST_DATABASE);

    [, $output] = OwnProjectFiles::run($dir, ['--check']);

    expect(devPinReportLines($output))->toBe([]);
})->group('R86', 'AC191');
