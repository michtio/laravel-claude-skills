<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

use FilesystemIterator;
use RecursiveDirectoryIterator;
use RecursiveIteratorIterator;
use SplFileInfo;

/**
 * Finds the doubled namespace orchestra/workbench's `workbench:install --devtool`
 * writes into a package's workbench: its stub replacement maps
 * `Database\Factories\UserFactory` again inside the already qualified
 * `Workbench\Database\Factories\UserFactory`, leaving
 * `use Workbench\Workbench\Database\Factories\UserFactory;` in
 * `workbench/app/Models/User.php` and `workbench/database/seeders/DatabaseSeeder.php`
 * (orchestra/workbench v11.3.0, `src/Actions/ReplaceNamespaces.php`). Read-only: the
 * setup names the files, the fix is the user's. Proven by
 * tests/Profile/FirstInstallSetupTest.php.
 *
 * @author michtio
 */
final class WorkbenchImports
{
    // Constants
    // =========================================================================

    /**
     * The folder searched, relative to the project root.
     */
    public const DIRECTORY = 'workbench';

    /**
     * A `use` line with the doubled namespace.
     */
    public const DOUBLED = '/^\s*use\s+Workbench\\\\Workbench\\\\/m';

    // Public Methods
    // =========================================================================

    /**
     * The PHP files under `workbench/` holding a doubled `use Workbench\Workbench\`
     * import, as project-relative paths, sorted.
     *
     * @return list<string>
     * @author michtio
     */
    public static function doubled(string $root): array
    {
        $dir = $root.'/'.self::DIRECTORY;

        if (! is_dir($dir) || is_link($dir)) {
            return [];
        }

        $found = [];
        $iterator = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($dir, FilesystemIterator::SKIP_DOTS));

        /** @var SplFileInfo $file */
        foreach ($iterator as $file) {
            if (! $file->isFile() || $file->getExtension() !== 'php') {
                continue;
            }

            $content = file_get_contents($file->getPathname());

            if (is_string($content) && preg_match(self::DOUBLED, $content) === 1) {
                $found[] = substr($file->getPathname(), strlen($root) + 1);
            }
        }

        sort($found);

        return $found;
    }

    /**
     * One line per file with the doubled import.
     *
     * @param list<string> $paths
     * @return list<string>
     * @author michtio
     */
    public static function lines(array $paths): array
    {
        return array_map(
            static fn (string $path): string => $path.': doubled import `use Workbench\\Workbench\\...` from workbench:install --devtool; change it to `use Workbench\\Database\\Factories\\...`.',
            $paths,
        );
    }
}
