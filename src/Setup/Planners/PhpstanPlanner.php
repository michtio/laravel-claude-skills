<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup\Planners;

use Michtio\LaravelClaudeSkills\Setup\PlannedFile;
use Michtio\LaravelClaudeSkills\Setup\Project;
use Michtio\LaravelClaudeSkills\Setup\SetupException;
use Michtio\LaravelClaudeSkills\Setup\SetupState;

/**
 * Writes `phpstan.neon` at the profile's `laravel.phpstan_level` (default 8), with
 * Larastan's extension and this pack's rules included.
 *
 * Managed only for a project on Larastan (`larastan/larastan` in `require` or
 * `require-dev`) or whose profile sets `laravel.phpstan_level` itself; any other
 * project gets nothing, so the pack stays unopinionated about PHPStan.
 *
 * Paths: for an app, those of app, config, database and routes that exist, in that
 * order; when none does, src if it exists, else app. For a Testbench package, those
 * of src, tests and workbench/app that exist, in that order, tests included when
 * this run creates tests/Pest.php: a fresh Pest package with an empty src still has
 * files to check, and no path that is missing fails the gate.
 *
 * With phpstan/extension-installer required, the file has no includes: the
 * installer already includes Larastan's and this pack's extensions, and a second
 * include makes PHPStan fail ("included multiple times").
 *
 * An existing PHPStan config the setup did not write (`phpstan.neon`,
 * `phpstan.neon.dist` or `phpstan.dist.neon`) is never changed: notice() names it
 * as left alone, and a `phpstan.neon` the setup wrote earlier is removed (when
 * still its own output) so it cannot shadow that config. The written file is owned
 * like every setup file, so a level change plans only that file.
 *
 * @author michtio
 */
final class PhpstanPlanner implements Planner
{
    // Constants
    // =========================================================================

    /**
     * Path of the config the setup writes.
     */
    public const PATH = 'phpstan.neon';

    /**
     * Every file name PHPStan reads its config from by default.
     */
    public const CONFIG_FILES = ['phpstan.neon', 'phpstan.neon.dist', 'phpstan.dist.neon'];

    /**
     * The Larastan package.
     */
    public const LARASTAN = 'larastan/larastan';

    /**
     * The installer that includes PHPStan extensions on its own.
     */
    public const EXTENSION_INSTALLER = 'phpstan/extension-installer';

    /**
     * The includes, in order: Larastan's extension, then this pack's rules.
     */
    public const INCLUDES = [
        'vendor/larastan/larastan/extension.neon',
        'vendor/michtio/laravel-claude-skills/extension.neon',
    ];

    /**
     * Pest's PHPStan plugin, which types `$this` in test closures as the test case
     * (pestphp/pest-plugin-phpstan 5.x, Pest 5 only; no version supports Pest 4:
     * https://packagist.org/packages/pestphp/pest-plugin-phpstan). Its extension is
     * included after INCLUDES when the project requires it
     * (tests/Profile/PestAwarePhpstanTest.php).
     */
    public const PEST_PLUGIN = 'pestphp/pest-plugin-phpstan';

    /**
     * The plugin's extension, as the written phpstan.neon includes it.
     */
    public const PEST_PLUGIN_INCLUDE = 'vendor/pestphp/pest-plugin-phpstan/extension.neon';

    /**
     * The app directories analysed when they exist, in order.
     */
    public const APP_PATHS = ['app', 'config', 'database', 'routes'];

    // Public Methods
    // =========================================================================

    /**
     * Take the level and whether the profile sets it itself.
     *
     * @author michtio
     */
    public function __construct(
        private readonly int $level,
        private readonly bool $levelInProfile,
    ) {
    }

    /**
     * Plan phpstan.neon, or its absence.
     *
     * @throws SetupException When the state file holds a tampered step.
     * @author michtio
     */
    public function plan(Project $project): PlannedFile
    {
        return PlannedFile::whole(
            $project->root,
            self::PATH,
            $this->writes($project) ? $this->content($project) : null,
            replaceNote: self::PATH.': applying replaces your changes with level '.$this->level,
        );
    }

    /**
     * Whether the setup writes phpstan.neon for this project: it manages PHPStan
     * here and no config of the project's own exists.
     *
     * @throws SetupException When the state file holds a tampered step.
     * @author michtio
     */
    public function writes(Project $project): bool
    {
        return $this->manages($project) && $this->foreignConfig($project) === null;
    }

    /**
     * The line saying an existing config is left alone, or null.
     *
     * @throws SetupException When the state file holds a tampered step.
     * @author michtio
     */
    public function notice(Project $project): ?string
    {
        if (! $this->manages($project)) {
            return null;
        }

        $file = $this->foreignConfig($project);

        return $file === null ? null : 'Left alone: '.$file.' (laravel.phpstan_level is not applied to an existing PHPStan config)';
    }

    /**
     * The line saying the written phpstan.neon analyzes a Pest package's tests
     * without Pest's PHPStan plugin, or null. On Pest 5 it names the plugin to
     * require; on Pest 4, which no plugin version supports, it says so and never
     * recommends installing it. A notice, never a finding.
     *
     * @throws SetupException When the state file holds a tampered step.
     * @author michtio
     */
    public function pestNotice(Project $project): ?string
    {
        if (! $this->writes($project) || ! $project->requires('pestphp/pest') || $project->requires(self::PEST_PLUGIN)
            || ! in_array('tests', $this->paths($project), true)) {
            return null;
        }

        $major = self::pestMajor($project);

        return match (true) {
            $major !== null && $major >= 5 => 'phpstan.neon analyzes tests without Pest\'s PHPStan support: require '.self::PEST_PLUGIN.' (Pest 5) so $this in test closures is typed as the test case; the setup then includes it.',
            $major === 4 => 'phpstan.neon analyzes tests, and '.self::PEST_PLUGIN.' needs Pest 5 (no version supports Pest 4): write tests without $this (app(), the test() helpers), or move to Pest 5 and require the plugin.',
            $major === null => 'phpstan.neon analyzes tests, and the Pest version is unknown: '.self::PEST_PLUGIN.' types $this in test closures on Pest 5 only; on another major write tests without $this.',
            default => 'phpstan.neon analyzes tests on Pest '.$major.', which no '.self::PEST_PLUGIN.' version supports (it needs Pest 5): write tests without $this, or move to Pest 5 and require the plugin.',
        };
    }

    /**
     * The warning that a hand-edited copy of the setup's phpstan.neon shadows the
     * project's own `.dist` config, or null. PHPStan reads phpstan.neon first, so
     * the `.dist` is ignored while it exists. A setup copy carries the setup's
     * header; one still as the setup recorded it is removed by the plan instead.
     * A phpstan.neon the person wrote (one that includes the `.dist`, PHPStan's
     * local-override pattern) is never named. Warn only: a hand edit is never deleted.
     * Proven by tests/Profile/S9d1OutputTest.php ("warns that a hand-edited setup
     * copy shadows the .dist", "prints no shadow warning for a config the person wrote").
     *
     * @throws SetupException When the state file holds a tampered step.
     * @author michtio
     */
    public function shadowNotice(Project $project): ?string
    {
        $current = PlannedFile::read($project->root, self::PATH);

        if ($current === null || ! str_contains($current, 'Written by claude-skills:setup')) {
            return null;
        }

        $recorded = SetupState::load($project->root)->recorded(self::PATH);

        if ($recorded !== null && $recorded === SetupState::fingerprint($current)) {
            return null;
        }

        foreach (array_slice(self::CONFIG_FILES, 1) as $dist) {
            if (file_exists($project->root.'/'.$dist)) {
                return sprintf(
                    '%1$s shadows %2$s: PHPStan reads %1$s first, and this copy the setup wrote was edited by hand. Move your edits into %2$s and delete %1$s in the same change (docs/profile.md, PHPStan); the setup never deletes a hand edit.',
                    self::PATH,
                    $dist,
                );
            }
        }

        return null;
    }

    /**
     * The config for the project.
     *
     * @author michtio
     */
    public function content(Project $project): string
    {
        $lines = [
            '# Written by claude-skills:setup at laravel.phpstan_level from .ai/skills-profile.json (default 8).',
            '# The setup refreshes this file when the level changes: edit it by hand only if you accept that.',
        ];

        // phpstan/extension-installer includes both extensions itself; a second include makes PHPStan fail.
        if (! $project->requires(self::EXTENSION_INSTALLER)) {
            $lines[] = 'includes:';

            foreach ($this->includes($project) as $include) {
                $lines[] = '    - '.$include;
            }

            $lines[] = '';
        }

        array_push($lines, 'parameters:', '    level: '.$this->level, '    paths:');

        foreach ($this->paths($project) as $path) {
            $lines[] = '        - '.$path;
        }

        return implode("\n", $lines)."\n";
    }

    // Private Methods
    // =========================================================================

    /**
     * Whether the setup manages PHPStan for this project.
     *
     * @author michtio
     */
    private function manages(Project $project): bool
    {
        return $this->levelInProfile || $project->requires(self::LARASTAN);
    }

    /**
     * The first PHPStan config the project has that the setup did not write, or null.
     *
     * @throws SetupException When the state file holds a tampered step.
     * @author michtio
     */
    private function foreignConfig(Project $project): ?string
    {
        $state = SetupState::load($project->root);

        foreach (self::CONFIG_FILES as $file) {
            if (! file_exists($project->root.'/'.$file)) {
                continue;
            }

            if ($file === self::PATH && $state->recorded(self::PATH) !== null) {
                continue;
            }

            return $file;
        }

        return null;
    }

    /**
     * The includes for the project: INCLUDES, then Pest's PHPStan plugin when the
     * project requires it.
     *
     * @return list<string>
     * @author michtio
     */
    private function includes(Project $project): array
    {
        return $project->requires(self::PEST_PLUGIN) ? [...self::INCLUDES, self::PEST_PLUGIN_INCLUDE] : self::INCLUDES;
    }

    /**
     * The Pest major the project runs: the installed version in composer.lock, else
     * the lowest major its constraint names (the oldest Pest it may install), else
     * null when neither can be read.
     *
     * @author michtio
     */
    private static function pestMajor(Project $project): ?int
    {
        $lock = PlannedFile::read($project->root, 'composer.lock');
        $decoded = $lock === null ? null : json_decode($lock, true);

        foreach (['packages-dev', 'packages'] as $section) {
            foreach (is_array($decoded) && is_array($decoded[$section] ?? null) ? $decoded[$section] : [] as $package) {
                if (is_array($package) && ($package['name'] ?? null) === 'pestphp/pest' && is_string($package['version'] ?? null)
                    && preg_match('/^v?(\d+)\./', $package['version'], $match) === 1) {
                    return (int) $match[1];
                }
            }
        }

        $composer = $project->composerJson();
        $constraint = $composer['require-dev']['pestphp/pest'] ?? $composer['require']['pestphp/pest'] ?? '';
        preg_match_all('/(?<![\d.])(\d+)(?=\.|\b)/', is_string($constraint) ? $constraint : '', $majors);

        return $majors[1] === [] ? null : min(array_map('intval', $majors[1]));
    }

    /**
     * The analysed paths.
     *
     * @return list<string>
     * @author michtio
     */
    private function paths(Project $project): array
    {
        if ($project->isPackage()) {
            return array_values(array_filter(
                ['src', 'tests', 'workbench/app'],
                static fn (string $path): bool => is_dir($project->root.'/'.$path)
                    || ($path === 'tests' && CreatedOnceFilePlanner::pest()->creates($project)),
            ));
        }

        $paths = array_values(array_filter(self::APP_PATHS, static fn (string $path): bool => is_dir($project->root.'/'.$path)));

        if ($paths !== []) {
            return $paths;
        }

        return is_dir($project->root.'/src') ? ['src'] : ['app'];
    }
}
