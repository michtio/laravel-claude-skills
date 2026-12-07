<?php

declare(strict_types=1);

/**
 * `claude-skills:setup --check` compares the skills Boost installed for Claude Code with the
 * pack's own copy, and fails on a missing or stale file, without ever writing into them.
 *
 * Requirements R4, R8, R9. Skills-gaps row 204: a project's `.claude/skills/laravel-pitfalls`
 * held eight references while its locked pack shipped twelve, so a builder working from the
 * project copy never saw four of them, and nothing reported it. Boost 2.10.4 writes a
 * Markdown skill file as `MarkdownFormatter::format(trim($content))."\n"`
 * (Laravel\Boost\Install\SkillWriter::copyFile; `.blade.php` is rendered first), so an
 * installed file is current when it equals the pack's `resources/boost/skills/<name>/` file,
 * or that file as the formatter writes it, with CRLF read as LF on the installed side; a file
 * symlink is read through to its content (S11d review round 1). A pack skill with no directory under
 * `.claude/skills/` is not checked (Boost has not run, or is not set up for Claude Code).
 * The fix is Boost's own update, which the output names in the project's runner form
 * (skills-gaps row 282: `php artisan boost:update`, `ddev artisan boost:update`, or
 * `ddev exec php vendor/bin/testbench boost:update` for a package on DDEV); the setup never
 * edits files Boost generates (R4).
 * Contract: tests/S11d/CONTRACT.md, section 9.
 */

use Michtio\LaravelClaudeSkills\Setup\InstalledSkills;

const INSTALLED_SKILLS_PACK = __DIR__.'/../../resources/boost/skills';

const INSTALLED_SKILLS_FORMATTER = 'Laravel\\Boost\\Install\\MarkdownFormatter';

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

    expect($output)->toMatch($form);
})->with([
    'host app' => ['app', false, '/php artisan boost:update/'],
    'ddev app' => ['app', true, '/ddev artisan boost:update/'],
    'ddev package' => ['package', true, '/ddev exec (env )?((APP_DEBUG=true|APP_ENV=local) )*php vendor\/bin\/testbench boost:update/'],
])->group('R4', 'R8', 'R9');

// Review round 1: what Boost writes is current
// =========================================================================

it('does not count a CRLF copy of a current file as stale', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    installedSkillsCopy($dir, 'laravel-pitfalls');
    $installed = $dir.'/.claude/skills/laravel-pitfalls/references/testing.md';
    $crlf = str_replace("\n", "\r\n", (string) file_get_contents(INSTALLED_SKILLS_PACK.'/laravel-pitfalls/references/testing.md'));
    file_put_contents($installed, $crlf);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(file_get_contents($installed))->toContain("\r\n")
        ->and($output)->not->toContain('.claude/skills/laravel-pitfalls/references/testing.md')
        ->and($code)->toBe(0)
        ->and($output)->toContain('No changes');
})->group('R4', 'R8', 'R9');

it('does not count a copy Boost\'s MarkdownFormatter wrote as stale', function () {
    expect(class_exists(INSTALLED_SKILLS_FORMATTER))->toBeTrue(INSTALLED_SKILLS_FORMATTER.' is absent: laravel/boost is in composer.json require, so run composer install; this test never skips the formatter path.');

    $dir = $this->project('app');
    $packRoot = $this->project('package');
    $skill = $packRoot.'/resources/boost/skills/demo-skill';
    @mkdir($skill.'/references', 0777, true);
    $files = [
        'SKILL.md' => "\n---\nname: demo-skill\n---\n# Demo skill\nIntro line.\n## Usage\n\n\n\nRun it.\n\n",
        'references/notes.md' => "# Notes\nA note.\n\n\n\n## More\nAnother note.",
    ];

    foreach ($files as $relative => $content) {
        file_put_contents($skill.'/'.$relative, $content);
        $written = call_user_func([INSTALLED_SKILLS_FORMATTER, 'format'], trim($content))."\n";
        @mkdir(dirname($dir.'/.claude/skills/demo-skill/'.$relative), 0777, true);
        file_put_contents($dir.'/.claude/skills/demo-skill/'.$relative, $written);

        expect($written)->not->toBe($content);
    }

    expect(InstalledSkills::stale($dir, $packRoot))->toBe([]);
})->group('R4', 'R8', 'R9');

it('still counts a copy that differs after formatting as stale', function () {
    $dir = $this->project('app');
    $packRoot = $this->project('package');
    @mkdir($packRoot.'/resources/boost/skills/demo-skill', 0777, true);
    file_put_contents($packRoot.'/resources/boost/skills/demo-skill/SKILL.md', "# Demo skill\n\nThe current text.\n");
    @mkdir($dir.'/.claude/skills/demo-skill', 0777, true);
    file_put_contents($dir.'/.claude/skills/demo-skill/SKILL.md', "# Demo skill\n\nAn older text.\n");

    expect(InstalledSkills::stale($dir, $packRoot))->toBe(['.claude/skills/demo-skill/SKILL.md']);
})->group('R4', 'R8', 'R9');

it('does not count a file symlink with identical content as stale', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    installedSkillsCopy($dir, 'laravel-pitfalls');
    $elsewhere = $this->project('package').'/testing.md';
    copy(INSTALLED_SKILLS_PACK.'/laravel-pitfalls/references/testing.md', $elsewhere);
    $installed = $dir.'/.claude/skills/laravel-pitfalls/references/testing.md';
    unlink($installed);
    symlink($elsewhere, $installed);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(is_link($installed))->toBeTrue()
        ->and($output)->not->toContain('.claude/skills/laravel-pitfalls/references/testing.md')
        ->and($code)->toBe(0)
        ->and($output)->toContain('No changes');
})->group('R4', 'R8', 'R9');

it('still counts a file symlink to other content, or to nothing, as stale', function (bool $dangling) {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    installedSkillsCopy($dir, 'laravel-pitfalls');
    $elsewhere = $this->project('package').'/testing.md';

    if (! $dangling) {
        file_put_contents($elsewhere, "# testing\n\nAn older copy.\n");
    }

    $installed = $dir.'/.claude/skills/laravel-pitfalls/references/testing.md';
    unlink($installed);
    symlink($elsewhere, $installed);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->not->toBe(0)
        ->and($output)->toContain('.claude/skills/laravel-pitfalls/references/testing.md')
        ->and($output)->toContain('boost:update');
})->with(['other content' => [false], 'a dangling link' => [true]])->group('R4', 'R8', 'R9');
