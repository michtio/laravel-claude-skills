<?php

declare(strict_types=1);

/**
 * The setup plans Boost's own `boost:update` as a consented action when an installed pack skill is stale.
 *
 * Requirement R83 (AC185), with R4 kept (AC5): the setup never writes the installed files itself. Skills-gaps row 469:
 * the consuming repositories' installed skills were never refreshed, since a setup rerun updated the runner guideline
 * and the workflow but not `.claude/skills`, so the pack's later learnings never reached the agents that read them.
 * The action is shown as `Run: <runner form> boost:update` in the plan and runs only on a yes or `--yes`.
 * Contract: tests/S12q/CONTRACT.md, section 5.
 */

const BOOST_UPDATE_PACK = __DIR__.'/../../resources/boost/skills';

/**
 * Copy one pack skill into a project's `.claude/skills/`, as Boost installs it.
 */
function boostUpdateInstall(string $dir, string $skill): void
{
    $source = BOOST_UPDATE_PACK.'/'.$skill;
    $iterator = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($source, FilesystemIterator::SKIP_DOTS), RecursiveIteratorIterator::SELF_FIRST);

    foreach ($iterator as $item) {
        $target = $dir.'/.claude/skills/'.$skill.'/'.substr($item->getPathname(), strlen($source) + 1);

        if ($item->isDir()) {
            @mkdir($target, 0777, true);

            continue;
        }

        @mkdir(dirname($target), 0777, true);
        copy($item->getPathname(), $target);
    }
}

/**
 * Make an installed skill file stale.
 */
function boostUpdateStale(string $dir, string $skill, string $relative): void
{
    file_put_contents($dir.'/.claude/skills/'.$skill.'/'.$relative, "# stale\n\nAn older copy.\n");
}

/**
 * The plan's `Run:` lines that run Boost's update.
 *
 * @param list<string> $runLines
 * @return list<string>
 */
function boostUpdateRunLines(array $runLines): array
{
    return array_values(array_filter($runLines, static fn (string $line): bool => str_contains($line, 'boost:update')));
}

it('plans exactly one boost:update action when an installed pack skill is stale, however many files differ', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    boostUpdateInstall($dir, 'laravel-pitfalls');
    boostUpdateInstall($dir, 'laravel-gated-build');
    boostUpdateStale($dir, 'laravel-pitfalls', 'references/testing.md');
    boostUpdateStale($dir, 'laravel-pitfalls', 'references/sessions.md');
    boostUpdateStale($dir, 'laravel-gated-build', 'SKILL.md');

    [, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(boostUpdateRunLines($this->runLines($output)))->toBe(['php artisan boost:update']);
})->group('R83', 'AC185');

it('plans the boost:update action in the project\'s runner form', function (string $fixture, bool $ddev, string $form) {
    $dir = $this->project($fixture, ddev: $ddev);
    $this->setupRun($dir, ['--yes' => true]);
    boostUpdateInstall($dir, 'laravel-pitfalls');
    boostUpdateStale($dir, 'laravel-pitfalls', 'references/testing.md');

    [, $output] = $this->setupRun($dir, ['--check' => true]);
    $lines = boostUpdateRunLines($this->runLines($output));

    expect($lines)->toHaveCount(1)
        ->and(preg_match($form, $lines[0]))->toBe(1);
})->with([
    'host app' => ['app', false, '/^php artisan boost:update$/'],
    'ddev app' => ['app', true, '/^ddev artisan boost:update$/'],
    'host package' => ['package', false, '/^env APP_DEBUG=true php vendor\/bin\/testbench boost:update$/'],
    'ddev package' => ['package', true, '/^ddev exec (env )?((APP_DEBUG=true|APP_ENV=local) )*php vendor\/bin\/testbench boost:update$/'],
])->group('R83', 'AC185');

it('runs the boost:update action with --yes and still never writes the installed files itself', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    boostUpdateInstall($dir, 'laravel-pitfalls');
    boostUpdateStale($dir, 'laravel-pitfalls', 'references/testing.md');
    $before = (string) file_get_contents($dir.'/.claude/skills/laravel-pitfalls/references/testing.md');

    [, $output] = $this->setupRun($dir, ['--yes' => true]);

    // The fixture's artisan is an empty marker file, so Boost's command is not there to rewrite the file: only the action may.
    expect($output)->toContain('Ran php artisan boost:update')
        ->and(file_get_contents($dir.'/.claude/skills/laravel-pitfalls/references/testing.md'))->toBe($before)
        ->and($this->diffPaths($output))->not->toContain('.claude/skills/laravel-pitfalls/references/testing.md');
})->group('R83', 'AC185', 'R4');

it('does not run the boost:update action without consent', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    boostUpdateInstall($dir, 'laravel-pitfalls');
    boostUpdateStale($dir, 'laravel-pitfalls', 'references/testing.md');

    // No answer to the prompt (-n): the run never waits on stdin.
    [$code, $output] = $this->setupRun($dir, ['--no-interaction' => true]);

    expect(boostUpdateRunLines($this->runLines($output)))->toBe(['php artisan boost:update'])
        ->and($code)->not->toBe(0)
        ->and($output)->not->toContain('Ran php artisan boost:update')
        ->and($output)->toContain('Nothing written');
})->group('R83', 'AC185');

it('plans no boost:update action when every installed skill is current', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    boostUpdateInstall($dir, 'laravel-pitfalls');

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(boostUpdateRunLines($this->runLines($output)))->toBe([])
        ->and($code)->toBe(0)
        ->and($output)->toContain('No changes');
})->group('R83', 'AC185');

it('plans no boost:update action when Boost has installed none of the pack skills', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(boostUpdateRunLines($this->runLines($output)))->toBe([])
        ->and($code)->toBe(0);
})->group('R83', 'AC185');
