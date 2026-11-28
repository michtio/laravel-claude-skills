<?php

declare(strict_types=1);

/**
 * `claude-skills:setup --check` compares the skills Boost installed for Claude Code with the
 * pack's own copy, and fails on a missing or stale file, without ever writing into them.
 *
 * Requirements R4, R8, R9. Skills-gaps row 204: a project's `.claude/skills/laravel-pitfalls`
 * held eight references while its locked pack shipped twelve, so a builder working from the
 * project copy never saw four of them, and nothing reported it. Boost copies Markdown skill
 * files byte for byte (Laravel\Boost\Install\SkillWriter::copyFile, only `.blade.php` is
 * rendered), so the installed copy of each pack skill must equal the pack's
 * `resources/boost/skills/<name>/` file for file. A pack skill with no directory under
 * `.claude/skills/` is not checked (Boost has not run, or is not set up for Claude Code).
 * The fix is Boost's own update, which the output names in the project's runner form
 * (skills-gaps row 282: `php artisan boost:update`, `ddev artisan boost:update`, or
 * `ddev exec php vendor/bin/testbench boost:update` for a package on DDEV); the setup never
 * edits files Boost generates (R4).
 * Contract: tests/S11d/CONTRACT.md, section 9.
 */

const INSTALLED_SKILLS_PACK = __DIR__.'/../../resources/boost/skills';

/**
 * Copy one pack skill into a project's `.claude/skills/`, as Boost installs it.
 */
function installedSkillsCopy(string $dir, string $skill): void
{
    $source = INSTALLED_SKILLS_PACK.'/'.$skill;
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

it('passes --check when the installed skill equals the pack copy', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    installedSkillsCopy($dir, 'laravel-pitfalls');

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(0)
        ->and($output)->toContain('No changes')
        ->and($output)->not->toContain('.claude/skills/laravel-pitfalls');
})->group('R4', 'R8', 'R9');

it('fails --check on a stale installed reference and names it with boost:update', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    installedSkillsCopy($dir, 'laravel-pitfalls');
    $stale = $dir.'/.claude/skills/laravel-pitfalls/references/testing.md';
    file_put_contents($stale, "# testing\n\nAn older copy.\n");

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->not->toBe(0)
        ->and($output)->toContain('.claude/skills/laravel-pitfalls/references/testing.md')
        ->and($output)->toContain('boost:update');
})->group('R4', 'R8', 'R9');

it('fails --check on a reference missing from the installed skill', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    installedSkillsCopy($dir, 'laravel-pitfalls');
    unlink($dir.'/.claude/skills/laravel-pitfalls/references/sessions.md');

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->not->toBe(0)
        ->and($output)->toContain('.claude/skills/laravel-pitfalls/references/sessions.md')
        ->and($output)->toContain('boost:update');
})->group('R4', 'R8', 'R9');

it('does not check a pack skill Boost has not installed', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    installedSkillsCopy($dir, 'laravel-pitfalls');

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(is_dir($dir.'/.claude/skills/laravel-package-verdicts'))->toBeFalse()
        ->and($code)->toBe(0)
        ->and($output)->not->toContain('laravel-package-verdicts');
})->group('R4', 'R8', 'R9');

it('never writes into the installed skills, even with --yes', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    installedSkillsCopy($dir, 'laravel-pitfalls');
    $stale = $dir.'/.claude/skills/laravel-pitfalls/references/testing.md';
    file_put_contents($stale, "# testing\n\nAn older copy.\n");

    [, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect(file_get_contents($stale))->toBe("# testing\n\nAn older copy.\n")
        ->and($output)->toContain('.claude/skills/laravel-pitfalls/references/testing.md')
        ->and($this->diffPaths($output))->not->toContain('.claude/skills/laravel-pitfalls/references/testing.md');
})->group('R4', 'R8', 'R9');

it('names boost:update in the project\'s runner form', function (string $fixture, bool $ddev, string $form) {
    $dir = $this->project($fixture, ddev: $ddev);
    $this->setupRun($dir, ['--yes' => true]);
    installedSkillsCopy($dir, 'laravel-pitfalls');
    file_put_contents($dir.'/.claude/skills/laravel-pitfalls/references/testing.md', "# testing\n\nAn older copy.\n");

    [, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain($form);
})->with([
    'host app' => ['app', false, 'php artisan boost:update'],
    'ddev app' => ['app', true, 'ddev artisan boost:update'],
    'ddev package' => ['package', true, 'ddev exec php vendor/bin/testbench boost:update'],
])->group('R4', 'R8', 'R9');
