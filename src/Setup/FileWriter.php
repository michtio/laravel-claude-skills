<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

/**
 * Writes the setup's planned file changes to disk: each one checked again right
 * before it is written (a safe path, unchanged since the plan), then written,
 * marked executable or deleted. The setup command prints what was done.
 *
 * @author michtio
 */
final class FileWriter
{
    // Public Methods
    // =========================================================================

    /**
     * Why a change must not be written now, or null: its path became unsafe, or the
     * file no longer holds what the plan showed.
     *
     * @author michtio
     */
    public static function refusal(string $root, FileChange $change): ?string
    {
        try {
            PathGuard::assertSafe($root, $change->path);
        } catch (SetupException $exception) {
            return $exception->getMessage();
        }

        if (PlannedFile::read($root, $change->path) !== $change->before) {
            return $change->path.' changed since the plan was shown; it was not written.';
        }

        return null;
    }

    /**
     * Write or delete one file; false when the filesystem refused.
     *
     * @author michtio
     */
    public static function write(string $root, FileChange $change): bool
    {
        $file = $root.'/'.$change->path;

        if ($change->after === null) {
            if (is_file($file) && ! unlink($file)) {
                return false;
            }

            self::removeEmptyParents($root, dirname($change->path));

            return true;
        }

        $directory = dirname($file);

        if (! is_dir($directory) && ! mkdir($directory, 0777, true) && ! is_dir($directory)) {
            return false;
        }

        if (file_put_contents($file, $change->after) === false) {
            return false;
        }

        return ! $change->executable || chmod($file, (fileperms($file) & 0777) | 0111);
    }

    // Private Methods
    // =========================================================================

    /**
     * Remove directories left empty by a deletion, up to (not including) .ai/guidelines/.
     *
     * @author michtio
     */
    private static function removeEmptyParents(string $root, string $relative): void
    {
        while (! in_array($relative, ['.', '', '.ai', '.ai/guidelines'], true)) {
            $directory = $root.'/'.$relative;

            if (! is_dir($directory) || (new \FilesystemIterator($directory))->valid()) {
                return;
            }

            rmdir($directory);
            $relative = dirname($relative);
        }
    }
}
