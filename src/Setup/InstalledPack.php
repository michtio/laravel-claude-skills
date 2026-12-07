<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

/**
 * Reads the installed version of this pack from Composer's own record,
 * `vendor/composer/installed.json` (Composer 2's `packages` list, or Composer 1's
 * plain list), with no network call, and words the line every setup run prints:
 * the version, the source reference for a branch install (`dev-<branch>` or
 * `<x>-dev`, short form), and the two commands that move the installed skills
 * forward, `composer update` of the pack and Boost's `boost:update`, both in the
 * runner's form. The vendor copy moves only on a Composer update, so a setup rerun
 * alone never delivers a newer pack. It is a line, never an action: the setup runs
 * no `composer update` (it changes the lock and needs the network).
 * Proven by tests/Profile/SetupInstalledPackVersionTest.php.
 *
 * @author michtio
 */
final class InstalledPack
{
    // Constants
    // =========================================================================

    /**
     * This pack's Composer name.
     */
    public const NAME = 'michtio/laravel-claude-skills';

    /**
     * Composer's record of the installed packages, relative to the project root.
     */
    public const INSTALLED = 'vendor/composer/installed.json';

    // Public Methods
    // =========================================================================

    /**
     * The pack's installed version and its source reference (null when Composer
     * recorded none), or null when the record does not list the pack.
     *
     * @return array{version: string, reference: string|null}|null
     * @author michtio
     */
    public static function read(string $root): ?array
    {
        $path = $root.'/'.self::INSTALLED;
        $json = is_file($path) ? json_decode((string) file_get_contents($path), true) : null;

        if (! is_array($json)) {
            return null;
        }

        $packages = is_array($json['packages'] ?? null) ? $json['packages'] : $json;

        foreach ($packages as $package) {
            if (! is_array($package) || ($package['name'] ?? null) !== self::NAME || ! is_string($package['version'] ?? null)) {
                continue;
            }

            $reference = $package['source']['reference'] ?? $package['dist']['reference'] ?? null;

            return [
                'version' => $package['version'],
                'reference' => is_string($reference) && $reference !== '' ? $reference : null,
            ];
        }

        return null;
    }

    /**
     * The version line for the project, or null when the record does not list the pack.
     *
     * @author michtio
     */
    public static function line(Project $project): ?string
    {
        $installed = self::read($project->root);

        if ($installed === null) {
            return null;
        }

        $version = $installed['version'];
        $branch = str_starts_with($version, 'dev-') || str_ends_with($version, '-dev');

        if ($branch && $installed['reference'] !== null) {
            $version .= ' ('.substr($installed['reference'], 0, 7).')';
        }

        $composer = $project->usesDdev() ? 'ddev composer' : 'composer';

        return sprintf(
            'Installed pack: %s %s. The installed skills move forward only with `%s update %s`, then `%s boost:update`.',
            self::NAME,
            $version,
            $composer,
            self::NAME,
            $project->artisan(),
        );
    }
}
