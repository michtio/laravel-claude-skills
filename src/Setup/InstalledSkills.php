<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

use FilesystemIterator;
use RecursiveDirectoryIterator;
use RecursiveIteratorIterator;
use SplFileInfo;

/**
 * Compares the pack skills Boost installed for Claude Code with the package's own
 * copy. Boost writes a Markdown skill file as `MarkdownFormatter::format(trim($content))."\n"`
 * (Laravel\Boost\Install\SkillWriter::copyFile), so each pack skill with a directory
 * under `.claude/skills/` must hold every file of `resources/boost/skills/<name>/`,
 * current when it equals the pack file or the pack file as that formatter writes it
 * (when Boost is installed), with CRLF read as LF on the installed side. A file
 * symlink is read through to its content; a dangling one is stale. A pack skill with
 * no directory there is not checked (Boost has not installed it). Read-only: the fix is Boost's own `boost:update` (BoostUpdatePlanner plans it), and the
 * setup never writes into files Boost generates (R4). Proven by
 * tests/Profile/InstalledSkillsCheckTest.php.
 *
 * @author michtio
 */
final class InstalledSkills
{
    // Constants
    // =========================================================================

    /**
     * Where Boost installs skills for Claude Code, relative to the project root.
     */
    public const INSTALLED = '.claude/skills';

    /**
     * The pack's skills, relative to the package root.
     */
    public const PACK = 'resources/boost/skills';

    /**
     * Boost's Markdown formatter, applied to every Markdown skill file it writes.
     */
    public const FORMATTER = 'Laravel\\Boost\\Install\\MarkdownFormatter';

    // Public Methods
    // =========================================================================

    /**
     * The installed files that are missing or differ from the pack's copy, as
     * project-relative paths (`.claude/skills/<name>/<path>`), sorted.
     *
     * @param string|null $packRoot The package root; this package's own by default.
     * @return list<string>
     * @author michtio
     */
    public static function stale(string $root, ?string $packRoot = null): array
    {
        $pack = ($packRoot ?? dirname(__DIR__, 2)).'/'.self::PACK;
        $stale = [];

        foreach (glob($pack.'/*', GLOB_ONLYDIR) ?: [] as $skillDir) {
            $skill = basename($skillDir);
            $installed = $root.'/'.self::INSTALLED.'/'.$skill;

            if (! is_dir($installed)) {
                continue;
            }

            foreach (self::files($skillDir) as $relative) {
                $target = $installed.'/'.$relative;

                if (! self::current($target, (string) file_get_contents($skillDir.'/'.$relative))) {
                    $stale[] = self::INSTALLED.'/'.$skill.'/'.$relative;
                }
            }
        }

        sort($stale);

        return $stale;
    }

    /**
     * The lines that report stale installed skills, or none when every installed copy
     * is current: one per file, then Boost's update command in the runner's form.
     *
     * @param list<string> $stale
     * @return list<string>
     * @author michtio
     */
    public static function lines(Project $project, array $stale): array
    {
        if ($stale === []) {
            return [];
        }

        return [
            'Installed skills differ from this package\'s copy (missing or stale; the setup never writes them):',
            ...array_map(static fn (string $path): string => '  '.$path, $stale),
            'Boost\'s own `'.$project->artisan().' boost:update` refreshes them, planned below as an action.',
        ];
    }

    // Private Methods
    // =========================================================================

    /**
     * Whether an installed file (read through a symlink) holds the pack file's
     * content: the same text, or the text Boost's formatter writes for it, with CRLF
     * on the installed side read as LF.
     *
     * @author michtio
     */
    private static function current(string $target, string $pack): bool
    {
        $installed = is_file($target) ? file_get_contents($target) : false;

        if ($installed === false) {
            return false;
        }

        $installed = str_replace("\r\n", "\n", $installed);

        if ($installed === $pack) {
            return true;
        }

        if (! class_exists(self::FORMATTER)) {
            return false;
        }

        /** @var callable(string): string $format */
        $format = [self::FORMATTER, 'format'];

        return $installed === $format(trim($pack))."\n";
    }

    /**
     * Every file under a skill directory, relative to it, sorted.
     *
     * @return list<string>
     * @author michtio
     */
    private static function files(string $dir): array
    {
        $files = [];
        $iterator = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($dir, FilesystemIterator::SKIP_DOTS));

        /** @var SplFileInfo $item */
        foreach ($iterator as $item) {
            // Boost renders a .blade.php skill file to .md, so only Markdown is compared byte for byte.
            if ($item->isFile() && ! str_ends_with($item->getFilename(), '.blade.php')) {
                $files[] = substr($item->getPathname(), strlen($dir) + 1);
            }
        }

        sort($files);

        return $files;
    }
}
