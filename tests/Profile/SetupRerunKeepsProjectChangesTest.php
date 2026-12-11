<?php

declare(strict_types=1);

/**
 * A rerun of the setup leaves what the project changed or deleted, and `--restore` puts the setup's version back.
 *
 * Requirement R133, AC244 and AC245 (its first sentence). The setup records what it wrote in the manifest
 * `.ai/claude-skills-setup.json` (path and content hash). On a rerun with `--yes`:
 * - a setup-owned file the project deleted (the DDEV hook) is not created again, and a file whose content differs from
 *   its recorded hash (the `composer test` script the project edited) is not written again; both are named in the
 *   output, by path, as the project's, and stay as they are on every later rerun;
 * - `--restore=<path>` (repeatable) and `--restore-all` put the setup's version back, for the paths they name only;
 * - with no manifest (an install made before it existed) a file that differs from what the setup would write is the
 *   project's the same way: `phpunit.xml` without one of the setup's pins is reported, left and not absorbed later;
 *   the manifest the rerun writes records every file the setup wrote.
 *
 * Contract: tests/S12aa/CONTRACT.md. The project fixture is tests/Support/SetupRerunProject.php.
 *
 * Reading notes: "named as the project's" is one output line that holds the path and one of `project`, `yours` or
 * `your own`; the rest of the wording is the builder's. The project's edit of the script drops one of the setup's steps
 * (an edit the old rerun put back). Without `--yes` the criteria say nothing that is pinned here.
 */

use Michtio\LaravelClaudeSkills\Tests\Support\OwnProjectFiles;
use Michtio\LaravelClaudeSkills\Tests\Support\SetupRerunProject;

const RERUN_COMPOSER = 'composer.json';

/**
 * A project the setup ran on, whose owner then edited the `composer test` script and deleted the DDEV hook.
 *
 * @return array{dir: string, created: list<string>, scripts: list<string>, edited: list<string>, hook: string}
 */
function rerunEditedProject(object $test): array
{
    $project = SetupRerunProject::install($test);
    $hook = (string) file_get_contents($project['dir'].'/'.SetupRerunProject::HOOK);
    $edited = SetupRerunProject::dropStep($project['dir']);
    unlink($project['dir'].'/'.SetupRerunProject::HOOK);

    return $project + ['edited' => $edited, 'hook' => $hook];
}

it('does not create a deleted DDEV hook again and does not write an edited composer test script again', function () {
    $project = rerunEditedProject($this);

    [$code] = OwnProjectFiles::run($project['dir'], ['--yes']);

    expect(is_file($project['dir'].'/'.SetupRerunProject::HOOK))->toBeFalse('the hook the project deleted was created again')
        ->and(SetupRerunProject::scripts($project['dir']))->toBe($project['edited'])
        ->and(SetupRerunProject::scripts($project['dir']))->not->toContain(SetupRerunProject::DROPPED_STEP)
        ->and($code)->toBe(0);
})->group('R133', 'AC244');

it('names the edited composer script and the deleted hook in the output, by path, as the project\'s', function () {
    $project = rerunEditedProject($this);

    [, $output] = OwnProjectFiles::run($project['dir'], ['--yes']);

    expect(SetupRerunProject::namesAsProjects($output, SetupRerunProject::HOOK))->toBeTrue('no output line names '.SetupRerunProject::HOOK.' as the project\'s')
        ->and(SetupRerunProject::namesAsProjects($output, RERUN_COMPOSER))->toBeTrue('no output line names composer.json as the project\'s')
        ->and(SetupRerunProject::reportsWriting($output, SetupRerunProject::HOOK))->toBeFalse('the output says it wrote the hook')
        ->and(SetupRerunProject::reportsWriting($output, RERUN_COMPOSER))->toBeFalse('the output says it wrote composer.json');
})->group('R133', 'AC244');

it('leaves both of them on every later rerun too', function () {
    $project = rerunEditedProject($this);

    OwnProjectFiles::run($project['dir'], ['--yes']);
    [$code, $output] = OwnProjectFiles::run($project['dir'], ['--yes']);

    expect(is_file($project['dir'].'/'.SetupRerunProject::HOOK))->toBeFalse('the hook came back on the second rerun')
        ->and(SetupRerunProject::scripts($project['dir']))->toBe($project['edited'])
        ->and(SetupRerunProject::namesAsProjects($output, SetupRerunProject::HOOK))->toBeTrue('the second rerun does not name the hook as the project\'s')
        ->and(SetupRerunProject::namesAsProjects($output, RERUN_COMPOSER))->toBeTrue('the second rerun does not name composer.json as the project\'s')
        ->and($code)->toBe(0);
})->group('R133', 'AC244');

it('creates the deleted hook again with --restore naming it and still leaves the edited script', function () {
    $project = rerunEditedProject($this);

    [$code] = OwnProjectFiles::run($project['dir'], ['--yes', '--restore='.SetupRerunProject::HOOK]);

    expect(is_file($project['dir'].'/'.SetupRerunProject::HOOK))->toBeTrue('--restore did not create the hook again')
        ->and(file_get_contents($project['dir'].'/'.SetupRerunProject::HOOK))->toBe($project['hook'])
        ->and(SetupRerunProject::scripts($project['dir']))->toBe($project['edited'])
        ->and($code)->toBe(0);
})->group('R133', 'AC244');

it('restores every path that --restore names when it is given more than once', function () {
    $project = rerunEditedProject($this);

    [$code] = OwnProjectFiles::run($project['dir'], ['--yes', '--restore='.SetupRerunProject::HOOK, '--restore='.RERUN_COMPOSER]);

    expect(file_get_contents($project['dir'].'/'.SetupRerunProject::HOOK))->toBe($project['hook'])
        ->and(SetupRerunProject::scripts($project['dir']))->toBe($project['scripts'])
        ->and($code)->toBe(0);
})->group('R133', 'AC244');

it('restores the setup\'s version of the script with --restore and leaves the deleted hook', function () {
    $project = rerunEditedProject($this);

    OwnProjectFiles::run($project['dir'], ['--yes', '--restore='.RERUN_COMPOSER]);

    expect(SetupRerunProject::scripts($project['dir']))->toBe($project['scripts'])
        ->and(is_file($project['dir'].'/'.SetupRerunProject::HOOK))->toBeFalse('--restore of composer.json created the hook');
})->group('R133', 'AC244');

it('puts back everything the project changed or deleted with --restore-all', function () {
    $project = rerunEditedProject($this);

    [$code] = OwnProjectFiles::run($project['dir'], ['--yes', '--restore-all']);

    expect(file_get_contents($project['dir'].'/'.SetupRerunProject::HOOK))->toBe($project['hook'])
        ->and(SetupRerunProject::scripts($project['dir']))->toBe($project['scripts'])
        ->and($code)->toBe(0);
})->group('R133', 'AC244');

it('reports a phpunit.xml that differs from the setup\'s plan and leaves it, when no manifest exists yet', function () {
    $project = SetupRerunProject::install($this);
    unlink($project['dir'].'/'.SetupRerunProject::MANIFEST);
    $edited = SetupRerunProject::dropPin($project['dir']);

    [$code, $output] = OwnProjectFiles::run($project['dir'], ['--yes']);

    expect(file_get_contents($project['dir'].'/phpunit.xml'))->toBe($edited)
        ->and(SetupRerunProject::namesAsProjects($output, 'phpunit.xml'))->toBeTrue('no output line names phpunit.xml as the project\'s')
        ->and(SetupRerunProject::reportsWriting($output, 'phpunit.xml'))->toBeFalse('the output says it wrote phpunit.xml')
        ->and($code)->toBe(0);
})->group('R133', 'AC245');

it('does not take a phpunit.xml it left for its own on the next rerun', function () {
    $project = SetupRerunProject::install($this);
    unlink($project['dir'].'/'.SetupRerunProject::MANIFEST);
    $edited = SetupRerunProject::dropPin($project['dir']);

    OwnProjectFiles::run($project['dir'], ['--yes']);
    [, $output] = OwnProjectFiles::run($project['dir'], ['--yes']);

    expect(file_get_contents($project['dir'].'/phpunit.xml'))->toBe($edited)
        ->and(SetupRerunProject::namesAsProjects($output, 'phpunit.xml'))->toBeTrue('the next rerun does not name phpunit.xml as the project\'s');
})->group('R133', 'AC245');

// Green by design: the setup already writes the manifest with a hash per file (R133 keeps it). Mutation: skip writing
// the manifest, or leave a created file out of it, and this test goes red.
it('records every file the setup wrote in the manifest it writes on that rerun', function () {
    $project = SetupRerunProject::install($this);
    unlink($project['dir'].'/'.SetupRerunProject::MANIFEST);
    SetupRerunProject::dropPin($project['dir']);

    OwnProjectFiles::run($project['dir'], ['--yes']);

    expect(is_file($project['dir'].'/'.SetupRerunProject::MANIFEST))->toBeTrue('the rerun wrote no manifest');

    // phpunit.xml is the project's now, so it is the one file the manifest need not hold; composer.json was edited, not created.
    $expected = array_values(array_diff([...$project['created'], RERUN_COMPOSER], ['phpunit.xml']));
    $recorded = SetupRerunProject::manifest($project['dir']);
    sort($expected);

    expect(array_values(array_intersect($expected, array_keys($recorded))))->toBe($expected);

    // A file the setup writes as a whole is recorded with the hash of its content.
    foreach ([SetupRerunProject::HOOK, '.githooks/gitleaks-check', '.github/workflows/claude-skills-gate.yml'] as $path) {
        $content = str_replace("\r\n", "\n", (string) file_get_contents($project['dir'].'/'.$path));

        expect($recorded[$path])->toContain(hash('sha256', $content));
    }
})->group('R133', 'AC245');
