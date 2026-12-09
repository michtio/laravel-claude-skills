<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

use Michtio\LaravelClaudeSkills\Setup\Planners\PhpunitPlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\RunnerGuidelinePlanner;
use Michtio\LaravelClaudeSkills\Setup\Planners\WorkflowPlanner;
use Symfony\Component\Yaml\Exception\ParseException;
use Symfony\Component\Yaml\Yaml;

/**
 * Lines the setup prints about the project that change nothing on disk: what it
 * cannot or must not fix itself, with the command or the docs that do.
 *
 * - Boost output under the Testbench skeleton: a package whose
 *   `vendor/orchestra/testbench-core/laravel/` holds CLAUDE.md, AGENTS.md or
 *   `.claude/skills/` ran `boost:install` before testbench.yaml pointed
 *   `laravel` at the package root; nothing reads those files.
 * - A PHP version change: on DDEV, when CLAUDE.md says Boost's "running on PHP
 *   X.Y" and DDEV's `php_version` is another version, `boost:update` in the
 *   runner's form refreshes the guidelines.
 * - A stale composed guideline: when Boost's block in CLAUDE.md or AGENTS.md
 *   lacks the pack's current runner guideline, `boost:update` in the runner's
 *   form composes it in.
 * - An existing suite moved to the DDEV database: a package on
 *   `laravel.test_database: ddev` with test files whose PHPUnit file still pins
 *   in-memory sqlite (the move is not applied yet) is told about tables a test
 *   creates (MySQL keeps them) and the connections per-test apps leave open.
 * - Workflows without a database: when the suite runs on a database server,
 *   every workflow the setup does not own with a job that runs the tests and has no
 *   database service (a mysql, mariadb, postgres, postgis or percona image, or one
 *   set from an expression) is named, judged per job. None is changed.
 * - Path repositories: with `laravel.ci` on, one line per Composer repository of
 *   type `path` (a list or a keyed object, entries that are not a repository with a
 *   url skipped): the workflow checks out only this repository, so it cannot
 *   resolve the sibling, and `laravel.ci_composer_auth` does not reach it. Proven
 *   by tests/Profile/PathRepositoryAdvisoryTest.php and
 *   tests/Profile/PathRepositoryShapesTest.php.
 *
 * - A front end with nothing to run: a project with a `resources/js` directory
 *   whose `package.json` is missing or has no `test` script and lists no Vitest (the
 *   gate gets no `npm run test` step and the workflow no Node steps). Proven by tests/Profile/FrontEndSetupTest.php.
 *
 * Proven by tests/Profile/S9d1OutputTest.php: "warns when Boost wrote into the
 * @testbench skeleton", "prints the runner-form boost:update", "warns when
 * test_database ddev moves a package suite", "names every workflow it does not
 * own", each with its negative case; and by tests/Profile/WorkflowAdvisoryTest.php:
 * "does not take a composer test:<name> script for the test suite", "ignores a
 * test command that only appears in a comment line", "reads a single-quoted
 * in-memory DB_DATABASE pin as not yet moved", "names a workflow whose database
 * service is on another job than its tests", "names a workflow whose test job has
 * only a redis service", "does not name a workflow whose test job has a
 * mysql/mysql-server service", "does not name a workflow whose database image comes
 * from the matrix", "names a workflow whose test job only has a database exporter
 * service", "does not name a workflow whose test job has a postgis, postgres or
 * mariadb service".
 *
 * @author michtio
 */
final class Advisories
{
    // Constants
    // =========================================================================

    /**
     * The Laravel skeleton Testbench boots with `laravel: '@testbench'`.
     */
    public const SKELETON = 'vendor/orchestra/testbench-core/laravel';

    /**
     * What Boost writes under base_path(), checked inside the skeleton.
     */
    public const BOOST_OUTPUT = ['CLAUDE.md', 'AGENTS.md', '.claude/skills'];

    /**
     * The files Boost composes its guidelines into, at the project root.
     */
    public const BOOST_GUIDELINE_FILES = ['CLAUDE.md', 'AGENTS.md'];

    /**
     * A workflow command that runs the test suite.
     */
    public const TEST_COMMAND = '/\bvendor\/bin\/(pest|phpunit|paratest)(?![\w:-])|\bartisan test(?![\w:-])|\bcomposer( run(-script)?)? test(?![\w:-])|\btestbench package:test(?![\w:-])/';

    /**
     * A service image that is a database server the suite can run on (an image
     * set from an expression, such as a matrix value, counts as one too).
     */
    public const DATABASE_IMAGE = '/(^|\/)(mysql|mariadb|postgres|postgis|percona)(-server)?(:|$)/i';

    // Public Methods
    // =========================================================================

    /**
     * Every advisory line for the project, in the order they are printed.
     *
     * @param bool $ci Whether the profile writes the CI workflow (`laravel.ci`).
     * @param list<string> $clonedPaths The paths the CI workflow clones a sibling into (`laravel.ci_siblings`).
     * @return list<string>
     * @author michtio
     */
    public static function lines(Project $project, bool $ci = false, array $clonedPaths = []): array
    {
        return array_values(array_filter([
            self::skeleton($project),
            self::boostUpdate($project),
            self::runnerGuideline($project),
            self::movedSuite($project),
            self::workflowsWithoutDatabase($project),
            self::frontEndWithoutTests($project),
            ...($ci ? [self::frontEndWithoutLockfile($project)] : []),
            ...($ci ? self::pathRepositories($project, $clonedPaths) : []),
        ]));
    }

    /**
     * One line per Composer path repository the CI workflow cannot resolve: a url that
     * leaves the checkout (see insideCheckout()). A url inside it is checked out with
     * the repository, so it gets no line (tests/Profile/PathRepositoryInsideCheckoutTest.php).
     * A url the workflow clones a sibling into (`laravel.ci_siblings`, compared without a
     * trailing slash) resolves, so it gets no line either (tests/Profile/CiSiblingsAdvisoryAndDocsTest.php).
     *
     * @param list<string> $clonedPaths The paths the CI workflow clones a sibling into.
     * @return list<string>
     * @author michtio
     */
    public static function pathRepositories(Project $project, array $clonedPaths = []): array
    {
        $cloned = array_map(static fn (string $path): string => rtrim($path, '/'), $clonedPaths);
        $repositories = $project->composerJson()['repositories'] ?? null;
        $lines = [];

        foreach (is_array($repositories) ? $repositories : [] as $repository) {
            if (($repository['type'] ?? null) !== 'path' || ! is_string($repository['url'] ?? null)) {
                continue;
            }

            if (self::insideCheckout($repository['url']) || in_array(rtrim($repository['url'], '/'), $cloned, true)) {
                continue;
            }

            $lines[] = sprintf(
                'composer.json installs from the path repository %s, which the CI workflow cannot resolve: it checks out only this repository, and laravel.ci_composer_auth does not reach a path repository. See docs/profile.md, Path repositories.',
                $repository['url'],
            );
        }

        return $lines;
    }

    /**
     * The line for a front end whose `npm run test` has nothing to run, or null: the
     * project has a front end (Vitest, or `resources/js`) and the gate gets no step, since
     * `package.json` is missing, unreadable (invalid JSON, or not an object), lists Vitest
     * with a `scripts` that is not an object (the setup cannot add the `test` script), or
     * lists no Vitest and has no `test` script. The workflow then gets no Node steps either.
     *
     * @author michtio
     */
    public static function frontEndWithoutTests(Project $project): ?string
    {
        if (! $project->hasFrontEnd() || $project->runsFrontEndTests()) {
            return null;
        }

        $step = 'the setup adds no `npm run test` step to the gate command';
        $both = $step.' and no Node steps to the workflow';
        $add = 'Add Vitest and a `test` script (`vitest run`) to package.json; see the front-end testing reference of laravel-gated-build.';

        return match (true) {
            $project->usesVitest() => 'package.json lists Vitest, but its `scripts` is not an object, so '.$both.' and does not add the `test` script. Make `scripts` an object with a `test` script (`vitest run`) and run the setup again.',
            ! is_file($project->root.'/package.json') => 'resources/js is a front end, but the project has no package.json, so '.$both.'. '.$add,
            $project->packageJsonUnreadable() => 'resources/js is a front end, but package.json is unreadable (invalid JSON, or not a JSON object), so '.$both.' and writes nothing to it. Fix package.json by hand and run the setup again.',
            default => 'resources/js is a front end, but package.json has no `test` script and lists no Vitest, so '.$step.'. '.$add,
        };
    }

    /**
     * The line for a front end the workflow cannot install with `npm ci`, or null: the
     * gate runs `npm run test` and the project has no package-lock.json. With a pnpm or
     * Yarn lockfile alone the workflow gets no Node steps (`npm ci` is the wrong tool for
     * that project); with no lockfile at all it keeps them, and `npm ci` fails until the
     * project has one.
     *
     * @author michtio
     */
    public static function frontEndWithoutLockfile(Project $project): ?string
    {
        if (! $project->runsFrontEndTests() || $project->hasNpmLockfile()) {
            return null;
        }

        $other = $project->otherLockfile();

        if ($other !== null) {
            return sprintf(
                'The project has %s and no package-lock.json, so the setup adds no Node steps to the workflow: `npm ci` needs package-lock.json, and the gate step\'s `npm run test` has no dependencies installed in CI until you add a step that installs them the way the project does.',
                $other,
            );
        }

        return 'The project has no package-lock.json, which the workflow\'s `npm ci` step needs: run `npm install` and commit package-lock.json, or the front-end step fails in CI.';
    }

    /**
     * The warning for Boost output inside the Testbench skeleton, or null.
     *
     * @author michtio
     */
    public static function skeleton(Project $project): ?string
    {
        if (! $project->isPackage()) {
            return null;
        }

        $found = array_values(array_filter(
            self::BOOST_OUTPUT,
            static fn (string $path): bool => file_exists($project->root.'/'.self::SKELETON.'/'.$path),
        ));

        if ($found === []) {
            return null;
        }

        return sprintf(
            'Boost wrote into the Testbench skeleton (%s: %s): boost:install ran before testbench.yaml pointed laravel at the package root, and nothing reads those files. Once this setup is applied, run `%s boost:install` again.',
            self::SKELETON,
            implode(', ', $found),
            $project->artisan(),
        );
    }

    /**
     * The boost:update hint after the DDEV PHP version changed, or null.
     *
     * @author michtio
     */
    public static function boostUpdate(Project $project): ?string
    {
        if (! $project->usesDdev()) {
            return null;
        }

        $claude = PlannedFile::read($project->root, 'CLAUDE.md');
        $ddev = $project->ddevConfig()['php_version'] ?? null;

        if ($claude === null || ! is_scalar($ddev) || preg_match('/running on PHP (\d+\.\d+)/', $claude, $match) !== 1) {
            return null;
        }

        $runs = (string) $ddev;

        if ($runs === '' || $runs === $match[1]) {
            return null;
        }

        return sprintf(
            "CLAUDE.md says PHP %s, but DDEV runs PHP %s: run `%s boost:update` so Boost's guidelines name the version the project runs.",
            $match[1],
            $runs,
            $project->artisan(),
        );
    }

    /**
     * The boost:update hint when Boost's composed CLAUDE.md or AGENTS.md (the
     * `<laravel-boost-guidelines>` block) lacks the pack's current runner guideline,
     * or null. Boost composes a Markdown guideline as written, trimmed
     * (Laravel\Boost\Install\GuidelineComposer::guideline), so the block holds it
     * verbatim once `boost:update` has run. An advisory, never a failure: only Boost
     * writes those files (R4). A file without Boost's block is not read. Proven by
     * tests/Profile/RunnerGuidelineAdvisoryTest.php.
     *
     * @author michtio
     */
    public static function runnerGuideline(Project $project): ?string
    {
        $guideline = (new RunnerGuidelinePlanner())->content($project);

        if ($guideline === null) {
            return null;
        }

        $stale = [];

        foreach (self::BOOST_GUIDELINE_FILES as $file) {
            $content = PlannedFile::read($project->root, $file);

            if ($content === null || preg_match('/<laravel-boost-guidelines>(.*?)<\/laravel-boost-guidelines>/s', str_replace("\r\n", "\n", $content), $block) !== 1) {
                continue;
            }

            if (! str_contains($block[1], trim($guideline))) {
                $stale[] = $file;
            }
        }

        if ($stale === []) {
            return null;
        }

        return sprintf(
            "%s lacks the current runner guideline (%s): once this setup is applied, run `%s boost:update` so Boost composes it in.",
            implode(' and ', $stale),
            RunnerGuidelinePlanner::PATH,
            $project->artisan(),
        );
    }

    /**
     * The warning for an existing package suite moving to the DDEV database, or null.
     *
     * @author michtio
     */
    public static function movedSuite(Project $project): ?string
    {
        if (! $project->ddevTestDatabase || ! self::hasTests($project->root.'/tests')) {
            return null;
        }

        $phpunit = PlannedFile::read($project->root, (new PhpunitPlanner())->path($project));

        if ($phpunit === null || preg_match('/<env\b(?=[^>]*\bname=["\']DB_DATABASE["\'])(?=[^>]*\bvalue=["\']:memory:["\'])[^>]*>/', $phpunit) !== 1) {
            return null;
        }

        return 'laravel.test_database is ddev: the existing tests move from in-memory sqlite to the DDEV database, which keeps the tables a test creates (DDL commits implicitly, so the next test fails with "already exists"), while the app Testbench builds per test leaves its connections open ("Too many connections"). See docs/profile.md, Test database, for the base TestCase that handles both.';
    }

    /**
     * The line naming workflows that run the tests without a database service, or null.
     *
     * @author michtio
     */
    public static function workflowsWithoutDatabase(Project $project): ?string
    {
        if ($project->usesMemoryDatabase()) {
            return null;
        }

        $files = array_merge(
            glob($project->root.'/.github/workflows/*.yml') ?: [],
            glob($project->root.'/.github/workflows/*.yaml') ?: [],
        );
        sort($files);
        $named = [];

        foreach ($files as $file) {
            $relative = substr($file, strlen($project->root) + 1);

            if ($relative === WorkflowPlanner::PATH || ! is_file($file) || is_link($file)) {
                continue;
            }

            if (self::testsWithoutDatabase((string) file_get_contents($file))) {
                $named[] = $relative;
            }
        }

        if ($named === []) {
            return null;
        }

        return 'The suite runs on a database server, but these workflows run the tests without a database service: '.implode(', ', $named).'. Add one to each before the next push; the setup does not change them.';
    }

    // Private Methods
    // =========================================================================

    /**
     * Whether a path repository url stays inside the checkout: relative, and its
     * segments never climb above the project root (`packages/*`, `./modules/x`; not
     * `../sibling`, `./../x` or `a/../../x`). Absolute paths (a leading slash or
     * backslash, a drive letter) and the prefixes Composer expands to another
     * directory (`~/`, `$VAR`, `%VAR%`, Platform::expandPath) are outside.
     *
     * @author michtio
     */
    private static function insideCheckout(string $url): bool
    {
        if (preg_match('#^(?:[/\\\\$%]|~[/\\\\]|[A-Za-z]:)#', $url) === 1) {
            return false;
        }

        $depth = 0;

        foreach (preg_split('#[/\\\\]+#', $url) ?: [] as $segment) {
            if ($segment === '..') {
                $depth--;
            } elseif ($segment !== '' && $segment !== '.') {
                $depth++;
            }

            if ($depth < 0) {
                return false;
            }
        }

        return true;
    }

    /**
     * Whether a workflow has a job that runs the tests without a database service:
     * a step whose `run` matches TEST_COMMAND, in a job with no service whose
     * `image` is mysql, mariadb or postgres (a redis-only job counts as missing
     * one). A file that does not parse falls back to a text check over the whole
     * file, comment lines left out.
     *
     * @author michtio
     */
    private static function testsWithoutDatabase(string $content): bool
    {
        try {
            $workflow = Yaml::parse($content);
        } catch (ParseException) {
            $text = (string) preg_replace('/^\s*#.*$/m', '', $content);

            return preg_match(self::TEST_COMMAND, $text) === 1 && preg_match('/^\s+services\s*:/m', $text) !== 1;
        }

        $jobs = is_array($workflow) && is_array($workflow['jobs'] ?? null) ? $workflow['jobs'] : [];

        foreach ($jobs as $job) {
            if (is_array($job) && self::runsTests($job) && ! self::hasDatabaseService($job)) {
                return true;
            }
        }

        return false;
    }

    /**
     * Whether one of the job's steps runs the test suite.
     *
     * @param array<mixed> $job
     * @author michtio
     */
    private static function runsTests(array $job): bool
    {
        foreach (is_array($job['steps'] ?? null) ? $job['steps'] : [] as $step) {
            if (is_array($step) && is_string($step['run'] ?? null) && preg_match(self::TEST_COMMAND, $step['run']) === 1) {
                return true;
            }
        }

        return false;
    }

    /**
     * Whether the job has a service whose image is a database server.
     *
     * @param array<mixed> $job
     * @author michtio
     */
    private static function hasDatabaseService(array $job): bool
    {
        foreach (is_array($job['services'] ?? null) ? $job['services'] : [] as $service) {
            $image = is_array($service) ? ($service['image'] ?? null) : $service;

            if (is_string($image) && (str_contains($image, '${{') || preg_match(self::DATABASE_IMAGE, $image) === 1)) {
                return true;
            }
        }

        return false;
    }

    /**
     * Whether the folder holds a test file (a `*Test.php`), symlinks not followed.
     *
     * @author michtio
     */
    private static function hasTests(string $directory): bool
    {
        if (! is_dir($directory) || is_link($directory)) {
            return false;
        }

        // An unreadable subfolder is skipped: an advisory never stops the setup.
        $files = new \RecursiveIteratorIterator(
            new \RecursiveDirectoryIterator($directory, \FilesystemIterator::SKIP_DOTS),
            \RecursiveIteratorIterator::LEAVES_ONLY,
            \RecursiveIteratorIterator::CATCH_GET_CHILD,
        );

        foreach ($files as $file) {
            if ($file instanceof \SplFileInfo && $file->isFile() && ! $file->isLink() && str_ends_with($file->getFilename(), 'Test.php')) {
                return true;
            }
        }

        return false;
    }
}
