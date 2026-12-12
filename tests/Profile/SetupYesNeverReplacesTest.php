<?php

declare(strict_types=1);

/**
 * `--yes` never replaces a project file; on a rerun `--restore=<path>` does, for the path it names (R133, readings item 3:
 * `--replace` writes nothing on a rerun).
 *
 * Requirement R87, AC192. Given `--yes` and a file the setup would replace, the file is unchanged and reported;
 * given `--replace=<that path>`, it is replaced. Two kinds of file the setup would replace are covered: a file it
 * wrote itself and the project then edited (its record no longer matches), and a file of the project's own that it
 * has no record of writing. Files that are missing are still created by the same `--yes` run (nothing is replaced
 * there). The exit code of a run that leaves a file is not stated by the criteria and is not pinned here.
 * Contract: tests/S12r/CONTRACT.md, section 5.
 */

use Michtio\LaravelClaudeSkills\Tests\Support\OwnProjectFiles;

const YES_REPLACES_SCAN = '.githooks/gitleaks-check';

const YES_REPLACES_WORKFLOW = '.github/workflows/claude-skills-gate.yml';

const YES_REPLACES_EDIT = "\n# local note kept by the project\n";

/**
 * A project the setup has run on once (workflow written, CI on), with each of $paths then edited by the project.
 * Returns the project directory and, per path, the content the setup wrote.
 *
 * @param list<string> $edited
 * @return array{0: string, 1: array<string, string>}
 */
function yesReplacesProject($test, array $edited): array
{
    $dir = $test->project('app');
    $test->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true]]);
    [$code] = OwnProjectFiles::run($dir, ['--yes']);
    expect($code)->toBe(0);
    $written = [];

    foreach ([YES_REPLACES_SCAN, YES_REPLACES_WORKFLOW] as $path) {
        $written[$path] = (string) file_get_contents($dir.'/'.$path);
    }

    foreach ($edited as $path) {
        file_put_contents($dir.'/'.$path, $written[$path].YES_REPLACES_EDIT);
    }

    return [$dir, $written];
}

it('leaves a file it would replace unchanged under --yes and reports it', function (string $path) {
    [$dir, $written] = yesReplacesProject($this, [$path]);

    [, $output] = OwnProjectFiles::run($dir, ['--yes']);

    expect(file_get_contents($dir.'/'.$path))->toBe($written[$path].YES_REPLACES_EDIT)
        ->and($output)->toContain($path)
        ->and($output)->not->toContain('Updated '.$path);
})->with([
    'a gate script the project edited' => [YES_REPLACES_SCAN],
    'the workflow the project edited' => [YES_REPLACES_WORKFLOW],
])->group('R87', 'AC192');

it('leaves a file of the project\'s own that it has no record of writing, and still creates the files that are missing', function () {
    $dir = $this->project('app');
    $own = "#!/bin/sh\nexec gitleaks protect --staged --redact\n";
    OwnProjectFiles::put($dir, YES_REPLACES_SCAN, $own, executable: true);

    [, $output] = OwnProjectFiles::run($dir, ['--yes']);

    expect(file_get_contents($dir.'/'.YES_REPLACES_SCAN))->toBe($own)
        ->and($output)->toContain(YES_REPLACES_SCAN)
        ->and($output)->not->toContain('Updated '.YES_REPLACES_SCAN)
        ->and(is_file($dir.'/.githooks/commit-msg'))->toBeTrue()
        ->and(is_file($dir.'/.gitleaks.toml'))->toBeTrue();
})->group('R87', 'AC192');

it('replaces a file under --yes when its path is named with --restore', function (string $path) {
    [$dir, $written] = yesReplacesProject($this, [$path]);

    [$code, $output] = OwnProjectFiles::run($dir, ['--yes', '--restore='.$path]);

    expect(file_get_contents($dir.'/'.$path))->toBe($written[$path])
        ->and($code)->toBe(0)
        ->and($output)->toContain('Updated '.$path);
})->with([
    'a gate script the project edited' => [YES_REPLACES_SCAN],
    'the workflow the project edited' => [YES_REPLACES_WORKFLOW],
])->group('R87', 'AC192');

it('replaces only the paths named with --restore', function () {
    [$dir, $written] = yesReplacesProject($this, [YES_REPLACES_SCAN, YES_REPLACES_WORKFLOW]);

    OwnProjectFiles::run($dir, ['--yes', '--restore='.YES_REPLACES_SCAN]);

    expect(file_get_contents($dir.'/'.YES_REPLACES_SCAN))->toBe($written[YES_REPLACES_SCAN])
        ->and(file_get_contents($dir.'/'.YES_REPLACES_WORKFLOW))->toBe($written[YES_REPLACES_WORKFLOW].YES_REPLACES_EDIT);

    OwnProjectFiles::run($dir, ['--yes', '--restore='.YES_REPLACES_WORKFLOW]);

    expect(file_get_contents($dir.'/'.YES_REPLACES_WORKFLOW))->toBe($written[YES_REPLACES_WORKFLOW]);
})->group('R87', 'AC192');

it('replaces every path named when --restore is given more than once', function () {
    [$dir, $written] = yesReplacesProject($this, [YES_REPLACES_SCAN, YES_REPLACES_WORKFLOW]);

    OwnProjectFiles::run($dir, ['--yes', '--restore='.YES_REPLACES_SCAN, '--restore='.YES_REPLACES_WORKFLOW]);

    expect(file_get_contents($dir.'/'.YES_REPLACES_SCAN))->toBe($written[YES_REPLACES_SCAN])
        ->and(file_get_contents($dir.'/'.YES_REPLACES_WORKFLOW))->toBe($written[YES_REPLACES_WORKFLOW]);
})->group('R87', 'AC192');
