<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

use Michtio\LaravelClaudeSkills\Profile\Profile;
use Michtio\LaravelClaudeSkills\Profile\ProfileValidator;
use stdClass;

/**
 * The answer to "Report learnings to the pack?", written by `claude-skills:setup
 * --pack-learnings=report|off` (R2, R3 of the learning-loop spec).
 *
 * It plans two changes, shown and applied like any other file: `laravel.pack_learnings`
 * in `.ai/skills-profile.json` (a new profile `{"version": 1, "laravel": {...}}`, or
 * merged into the existing one with every other key kept, unknown ones too) and the
 * local learning queue `.ai/pack-learnings.jsonl` as one line of the project's
 * `.gitignore` (created, or appended once with every existing line kept). Both are
 * merges into files the project owns, so neither is recorded in the setup state: a
 * later run without the option plans nothing for them, and a later edit by hand (or
 * `scripts/learnings.py setting off`) is the project's own.
 *
 * Proven by tests/Profile/PackLearningsSetupTest.php.
 *
 * @author michtio
 */
final class PackLearnings
{
    // Constants
    // =========================================================================

    /**
     * The local queue the session fills from hand-back `Learnings:` lines.
     */
    public const QUEUE = '.ai/pack-learnings.jsonl';

    /**
     * The project's ignore file the queue is listed in.
     */
    public const GITIGNORE = '.gitignore';

    /**
     * The paths a run with the option writes, checked for symlinks first.
     */
    public const PATHS = [Profile::PATH, self::GITIGNORE];

    // Public Methods
    // =========================================================================

    /**
     * Whether a `--pack-learnings` value is one the option takes.
     *
     * @author michtio
     */
    public static function accepts(mixed $value): bool
    {
        return in_array($value, ProfileValidator::PACK_LEARNINGS, true);
    }

    /**
     * The changes that write the value and list the queue in `.gitignore`; empty when
     * both are in place already. The profile was validated by Profile::load() before.
     *
     * @return list<FileChange>
     * @throws SetupException When the profile is not a JSON object (it was validated, so only a race gets here).
     * @author michtio
     */
    public static function changes(string $root, string $value): array
    {
        $changes = [];
        $profile = PlannedFile::read($root, Profile::PATH);
        $data = JsonFile::decode(Profile::PATH, $profile);

        if ($profile === null) {
            $data->version = 1;
        }

        $laravel = property_exists($data, 'laravel') && $data->laravel instanceof stdClass ? $data->laravel : new stdClass();

        if (($laravel->pack_learnings ?? null) !== $value) {
            $laravel->pack_learnings = $value;
            $data->laravel = $laravel;
            $changes[] = new FileChange(Profile::PATH, $profile, JsonFile::encode($data, $profile));
        }

        $ignore = PlannedFile::read($root, self::GITIGNORE);

        if (! self::ignores($ignore)) {
            $changes[] = new FileChange(self::GITIGNORE, $ignore, self::withQueue($ignore));
        }

        return $changes;
    }

    // Private Methods
    // =========================================================================

    /**
     * Whether the ignore file already lists the queue on a line of its own.
     *
     * @author michtio
     */
    private static function ignores(?string $content): bool
    {
        foreach (preg_split('/\R/', (string) $content) ?: [] as $line) {
            if (in_array(trim($line), [self::QUEUE, '/'.self::QUEUE], true)) {
                return true;
            }
        }

        return false;
    }

    /**
     * The ignore file with the queue appended as its last line, in the file's line ending.
     *
     * @author michtio
     */
    private static function withQueue(?string $content): string
    {
        if ($content === null || $content === '') {
            return self::QUEUE."\n";
        }

        $eol = str_contains($content, "\r\n") ? "\r\n" : "\n";

        return (str_ends_with($content, "\n") ? $content : $content.$eol).self::QUEUE.$eol;
    }
}
