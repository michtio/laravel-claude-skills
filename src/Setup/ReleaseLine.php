<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

use Michtio\LaravelClaudeSkills\Profile\ProfileValidator;

/**
 * The default long-lived branches by project kind, used when the profile sets no
 * `laravel.branches`.
 *
 * An application (composer.json `type` `project`, or an `artisan` file) is deployed
 * and keeps `develop`, `uat` and `production` (ProfileValidator::BRANCHES). Every
 * other repository is a package: a Testbench package (even with `type` `project`), a
 * `library`, a `laravel-package`, a composer.json without `type` (Composer's default
 * `library`). A package works on `develop` and releases from `v<major>`: the major of
 * composer.json `version`, else of the highest version tag over all tags, else 1; a
 * 0.x major gives `v1`, and a major above 999 (a calendar version) is ignored. Proven by tests/Profile/PackageReleaseLinesTest.php and
 * tests/Profile/ReleaseLinesAppDetectionTest.php.
 *
 * @author michtio
 */
final class ReleaseLine
{
    // Constants
    // =========================================================================

    /**
     * The work line of a package's current major.
     */
    public const WORK_LINE = 'develop';

    /**
     * A version tag: `v2.1.0` or `2.1.0`, a pre-release or build suffix allowed.
     */
    private const VERSION_TAG = '/^v?(\d+)\.\d+\.\d+(?:[-+.].*)?$/';

    /**
     * The highest major a release line takes; a larger one is a calendar version
     * (`2024.11.0`) and is ignored.
     */
    public const MAX_MAJOR = 999;

    // Public Methods
    // =========================================================================

    /**
     * The branches the CI workflow pushes on when the profile names none: the
     * environment branches for an application, the work line and the release line
     * for a package.
     *
     * @return list<string>
     * @author michtio
     */
    public static function defaultBranches(Project $project): array
    {
        return self::isApplication($project)
            ? ProfileValidator::BRANCHES
            : [self::WORK_LINE, 'v'.self::major($project)];
    }

    /**
     * Whether the project is an application: not a Testbench package, and composer.json
     * `type` is `project` or the root has an `artisan` file.
     *
     * @author michtio
     */
    public static function isApplication(Project $project): bool
    {
        if ($project->isPackage()) {
            return false;
        }

        return ($project->composerJson()['type'] ?? null) === 'project' || is_file($project->root.'/artisan');
    }

    /**
     * The package's major version: from composer.json `version`, else the highest
     * version tag, else 1; never below 1. A major above MAX_MAJOR (a calendar
     * version) is ignored, in composer.json and in tags.
     *
     * @author michtio
     */
    public static function major(Project $project): int
    {
        $version = $project->composerJson()['version'] ?? null;
        $major = is_string($version) && preg_match('/^v?(\d+)\./', $version, $match) === 1 && (int) $match[1] <= self::MAX_MAJOR
            ? (int) $match[1]
            : self::highestTagMajor($project->root);

        return max(1, $major ?? 1);
    }

    // Private Methods
    // =========================================================================

    /**
     * The major of the highest version tag in the repository at the root, or null
     * when it is no git repository or has no version tag.
     *
     * @author michtio
     */
    private static function highestTagMajor(string $root): ?int
    {
        $tags = Git::run($root, ['tag', '--list']);

        if ($tags === null || $tags === '') {
            return null;
        }

        $majors = [];

        foreach (preg_split('/\R/', $tags) ?: [] as $tag) {
            if (preg_match(self::VERSION_TAG, trim($tag), $match) === 1 && (int) $match[1] <= self::MAX_MAJOR) {
                $majors[] = (int) $match[1];
            }
        }

        return $majors === [] ? null : max($majors);
    }
}
