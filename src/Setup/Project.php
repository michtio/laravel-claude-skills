<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup;

use stdClass;
use Symfony\Component\Yaml\Yaml;

/**
 * The project the setup runs against: its root, its kind and its runner, and the
 * command forms that follow from them.
 *
 * Detection rules:
 * - Runner: DDEV when `<root>/.ddev` is a directory, otherwise host.
 * - Kind: package when composer.json lists orchestra/testbench (require or
 *   require-dev) and `<root>/workbench` is a directory, otherwise app.
 *
 * A package has no artisan file; Testbench boots the application, so its
 * artisan commands run as `env APP_DEBUG=true php vendor/bin/testbench <command>`.
 * The prefix is needed: testbench-core 11 caches the framework's default config
 * in a throwaway app before testbench.yaml's `env` is applied, so a package with
 * its own `config/` directory boots with `app.debug` false and Boost registers no
 * commands (tests/S11e/CONTRACT.md section 4); a process variable is set before
 * that cache. DDEV only offers
 * `ddev artisan` for projects of type laravel, so other DDEV project types get
 * `ddev exec php artisan`.
 *
 * A package normally tests on in-memory sqlite. With the profile's
 * `laravel.test_database: ddev` a package on DDEV tests on DDEV's db service
 * instead, as an app does: its connection follows the DDEV database type.
 *
 * @author michtio
 */
final class Project
{
    // Constants
    // =========================================================================

    /**
     * The process variable every package runner form sets before Testbench boots, so
     * Boost sees `app.debug` true (see the class docblock).
     */
    public const PACKAGE_ENV = 'APP_DEBUG=true';

    /**
     * The longest identifier PostgreSQL keeps (MySQL allows 64): the limit for the test database name.
     */
    public const MAX_IDENTIFIER = 63;

    /**
     * A database name that is safe unquoted in MySQL, PostgreSQL, the shell and YAML.
     */
    public const IDENTIFIER = '/^[a-z][a-z0-9_]{0,62}$/';

    /**
     * The PostgreSQL version for a DDEV block that names postgres without a version.
     */
    public const POSTGRES_VERSION = '17';

    /**
     * The suffix of the test database name.
     */
    public const TEST_SUFFIX = '_test';

    // Public Methods
    // =========================================================================

    /**
     * Create a project from already detected facts.
     *
     * @author michtio
     */
    public function __construct(
        public readonly string $root,
        public readonly Kind $kind,
        public readonly Runner $runner,
        public readonly bool $ddevLaravelType = false,
        public readonly bool $ddevTestDatabase = false,
        /** @var array{type: string, version: string}|null The resolved DDEV database of a package on the DDEV test database. */
        public readonly ?array $ddevDatabase = null,
    ) {
    }

    /**
     * The same project with the DDEV database resolved (type and version), for a
     * package on the DDEV test database or an app's CI database image.
     *
     * @param array{type: string, version: string} $database
     * @author michtio
     */
    public function withDdevDatabase(array $database): self
    {
        return new self($this->root, $this->kind, $this->runner, $this->ddevLaravelType, $this->ddevTestDatabase, $database);
    }

    /**
     * Resolve the database a package on the DDEV test database runs: the
     * `.ddev/config.yaml` block when it names type and version (postgres without a
     * version keeps 17); otherwise the installed DDEV, through the source, for a
     * missing block, or for the version of a block that names only the type (the
     * same type only).
     *
     * @return array{type: string, version: string}
     * @throws SetupException When the block names an unknown type, or the source
     *                        cannot give what the block leaves out.
     * @author michtio
     */
    public function resolveDdevDatabase(DdevDatabaseSource $source): array
    {
        $block = $this->ddevConfig()['database'] ?? null;
        $type = is_array($block) && is_string($block['type'] ?? null) && $block['type'] !== '' ? $block['type'] : null;
        $version = is_array($block) && (is_string($block['version'] ?? null) || is_int($block['version'] ?? null) || is_float($block['version'] ?? null))
            ? (string) $block['version']
            : null;

        if ($type === null) {
            $read = $source->read($this->root);

            if ($read === null) {
                throw new SetupException('laravel.test_database is ddev, but .ddev/config.yaml names no database and the installed DDEV could not be asked which one it runs. Add a database: block with type and version to .ddev/config.yaml (for example type: mariadb, version: "11.8"), then run the setup again. Nothing was written.');
            }

            return $read;
        }

        if (! in_array($type, DdevCliDatabaseSource::TYPES, true)) {
            throw new SetupException('laravel.test_database is ddev, but the database: type '.$type.' in .ddev/config.yaml is not one the setup supports (mariadb, mysql, postgres). Nothing was written.');
        }

        if ($version !== null && $version !== '') {
            return ['type' => $type, 'version' => $version];
        }

        if ($type === 'postgres') {
            return ['type' => 'postgres', 'version' => self::POSTGRES_VERSION];
        }

        $read = $source->read($this->root);

        if ($read === null || $read['type'] !== $type) {
            throw new SetupException('laravel.test_database is ddev, but the database: block in .ddev/config.yaml names '.$type.' without a version, and the installed DDEV does not report a '.$type.' version for this project. Add version: to that block (for example version: "8.0"), then run the setup again. Nothing was written.');
        }

        return $read;
    }

    /**
     * The database DDEV runs for an app whose `.ddev/config.yaml` does not name it in
     * full (no block, or a type without a version), read from the installed DDEV;
     * null when the block is complete, when the reader cannot tell, or when it reports
     * another type than the block names. The CI workflow then uses it instead of an
     * assumed default; proven by tests/Profile/AppDdevDatabaseImageTest.php.
     *
     * @return array{type: string, version: string}|null
     * @author michtio
     */
    public function readAppDdevDatabase(DdevDatabaseSource $source): ?array
    {
        $block = $this->ddevConfig()['database'] ?? null;
        $type = is_array($block) && is_string($block['type'] ?? null) && $block['type'] !== '' ? $block['type'] : null;
        $version = is_array($block) ? ($block['version'] ?? null) : null;

        if ($type !== null && (is_string($version) || is_int($version) || is_float($version)) && (string) $version !== '') {
            return null;
        }

        $read = $source->read($this->root);

        return $read !== null && ($type === null || $read['type'] === $type) ? $read : null;
    }

    /**
     * Detect kind and runner for the project at the given root. A runner passed in
     * (the profile's `laravel.runner`, when not `auto`) wins over detection.
     * `$ddevTestDatabase` (the profile's `laravel.test_database: ddev`) moves a
     * package on DDEV to the DDEV test database; it changes nothing for an app.
     *
     * @author michtio
     */
    public static function detect(string $root, ?Runner $runner = null, bool $ddevTestDatabase = false): self
    {
        $root = rtrim($root, '/\\');
        $ddev = $runner === null ? is_dir($root.'/.ddev') : $runner === Runner::Ddev;
        $kind = self::hasTestbench($root) && is_dir($root.'/workbench') ? Kind::Package : Kind::App;

        return new self(
            $root,
            $kind,
            $ddev ? Runner::Ddev : Runner::Host,
            $ddev && self::ddevType($root) === 'laravel',
            $ddevTestDatabase && $ddev && $kind === Kind::Package,
        );
    }

    /**
     * Whether the runner is DDEV.
     *
     * @author michtio
     */
    public function usesDdev(): bool
    {
        return $this->runner === Runner::Ddev;
    }

    /**
     * Whether the project is a Testbench package.
     *
     * @author michtio
     */
    public function isPackage(): bool
    {
        return $this->kind === Kind::Package;
    }

    /**
     * The command that runs an artisan command in this project, without the command itself.
     *
     * @author michtio
     */
    public function artisan(): string
    {
        $php = $this->isPackage() ? 'env '.self::PACKAGE_ENV.' php vendor/bin/testbench' : 'php artisan';

        if (! $this->usesDdev()) {
            return $php;
        }

        return $this->ddevLaravelType && ! $this->isPackage() ? 'ddev artisan' : 'ddev exec '.$php;
    }

    /**
     * The artisan command for code passed on the command line (`tinker --execute
     * '...'`): `ddev exec` joins its arguments into one double-quoted `bash -c`
     * string, so the container shell expands a `$` in the code; `ddev exec --raw --`
     * passes the arguments as they are. `ddev artisan` is a DDEV custom command with
     * `ExecRaw: true` and the host forms need nothing, so those stay as artisan() gives them.
     * Proven by tests/Profile/S9d1RunnerTest.php ("gives a tinker form in the DDEV
     * runner guideline that survives ddev exec", "carries no plain ddev exec tinker").
     *
     * @author michtio
     */
    public function rawArtisan(): string
    {
        $artisan = $this->artisan();

        return str_starts_with($artisan, 'ddev exec ') ? 'ddev exec --raw -- '.substr($artisan, strlen('ddev exec ')) : $artisan;
    }

    /**
     * The Composer command for this runner.
     *
     * @author michtio
     */
    public function composer(): string
    {
        return $this->usesDdev() ? 'ddev composer' : 'composer';
    }

    /**
     * The npm command for this runner.
     *
     * @author michtio
     */
    public function npm(): string
    {
        return $this->usesDdev() ? 'ddev npm' : 'npm';
    }

    /**
     * The prefix for a Composer vendor binary (vendor/bin/<tool>) for this runner.
     *
     * @author michtio
     */
    public function vendorBin(): string
    {
        return $this->usesDdev() ? 'ddev exec vendor/bin/' : 'vendor/bin/';
    }

    /**
     * The .mcp.json entry that starts Boost's MCP server through this project's runner.
     * A package sets APP_DEBUG=true (PACKAGE_ENV) so Boost registers its commands: on DDEV
     * through `env` inside the container, on the host through the entry's `env` map, so
     * the entry also starts on Windows (tests/Profile/BoostCommandsInTestbenchTest.php).
     *
     * @return array{command: string, args: list<string>, env?: array<string, string>}
     * @author michtio
     */
    public function boostMcpServer(): array
    {
        if ($this->isPackage()) {
            [$name, $value] = explode('=', self::PACKAGE_ENV, 2);

            return $this->usesDdev()
                ? ['command' => 'ddev', 'args' => ['exec', 'env', self::PACKAGE_ENV, 'php', 'vendor/bin/testbench', 'boost:mcp']]
                : ['command' => 'php', 'args' => ['vendor/bin/testbench', 'boost:mcp'], 'env' => [$name => $value]];
        }

        return $this->usesDdev()
            ? ['command' => 'ddev', 'args' => ['exec', 'php', 'artisan', 'boost:mcp']]
            : ['command' => 'php', 'args' => ['artisan', 'boost:mcp']];
    }

    /**
     * The database connection the suite should use. A package on the DDEV test
     * database: the resolved DDEV database type (mysql, mariadb, or pgsql for
     * postgres; see resolveDdevDatabase()). Otherwise DB_CONNECTION from .env,
     * else .env.example, else mysql for a DDEV app and sqlite otherwise.
     *
     * @author michtio
     */
    public function dbConnection(): string
    {
        if ($this->ddevTestDatabase) {
            $database = $this->ddevDatabase ?? ($this->ddevConfig()['database'] ?? null);
            $type = is_array($database) && is_string($database['type'] ?? null) ? $database['type'] : 'mariadb';

            return match ($type) {
                'mysql' => 'mysql',
                'postgres' => 'pgsql',
                default => 'mariadb',
            };
        }

        $env = $this->envValues();

        if (isset($env['DB_CONNECTION']) && $env['DB_CONNECTION'] !== '') {
            return $env['DB_CONNECTION'];
        }

        return $this->usesDdev() && ! $this->isPackage() ? 'mysql' : 'sqlite';
    }

    /**
     * Whether the suite runs on in-memory sqlite (a package not on the DDEV test
     * database, or an sqlite connection).
     *
     * @author michtio
     */
    public function usesMemoryDatabase(): bool
    {
        return ($this->isPackage() && ! $this->ddevTestDatabase) || $this->dbConnection() === 'sqlite';
    }

    /**
     * The DDEV project config: `.ddev/config.yaml` with the `.ddev/config.*.yaml`
     * overrides merged over it in name order, as DDEV merges them. Empty without a
     * DDEV config; a file that does not parse is skipped.
     *
     * @return array<mixed>
     * @author michtio
     */
    public function ddevConfig(): array
    {
        $main = $this->root.'/.ddev/config.yaml';

        if (! is_file($main)) {
            return [];
        }

        $files = glob($this->root.'/.ddev/config.*.yaml') ?: [];
        sort($files);
        $config = [];

        foreach ([$main, ...$files] as $file) {
            try {
                $parsed = Yaml::parse((string) file_get_contents($file));
            } catch (\Throwable) {
                continue;
            }

            if (is_array($parsed)) {
                $config = array_replace_recursive($config, $parsed);
            }
        }

        return $config;
    }

    /**
     * The test database the suite uses: the one the project's PHPUnit file pins itself
     * when the setup keeps it (ownTestDatabase()), else the setup's own
     * (setupTestDatabase()). The PHPUnit pins, the DDEV post-start hook, the CI
     * database service and the host notice all name this one.
     *
     * @author michtio
     */
    public function testDatabase(): string
    {
        return $this->ownTestDatabase() ?? $this->setupTestDatabase();
    }

    /**
     * The setup's own test database name: <slug>_test, always a valid unquoted
     * identifier for MySQL and PostgreSQL (/^[a-z][a-z0-9_]*_test$/, at most 63 characters).
     *
     * A slug that starts with a digit, or is empty, gets the prefix "t_". A slug
     * too long for the limit is cut so the whole name, "_test" included, is 63
     * characters, with no trailing underscore left before "_test".
     *
     * @author michtio
     */
    public function setupTestDatabase(): string
    {
        $base = $this->slug();

        if ($base === '' || ctype_digit($base[0])) {
            $base = 't_'.$base;
        }

        $base = rtrim(substr($base, 0, self::MAX_IDENTIFIER - strlen(self::TEST_SUFFIX)), '_');

        return $base.self::TEST_SUFFIX;
    }

    /**
     * The test database the project's PHPUnit file pins itself, which the setup keeps
     * (R86), or null when there is none to keep.
     *
     * Kept: the value of the first `<env name="DB_DATABASE">`, forced or not, when the
     * suite runs on a server database of the project's choosing (not in-memory sqlite,
     * and not a package the profile moves to the DDEV test database), the value is
     * neither empty nor `:memory:` (Laravel's stock sqlite pair) nor the development
     * database (developmentDatabase(): tests must never run on it), and the file pins
     * no DB_CONNECTION other than the project's. A pin the setup wrote itself counts as
     * the project's: a later change of the composer name does not move it.
     *
     * @author michtio
     */
    public function ownTestDatabase(): ?string
    {
        if ($this->usesMemoryDatabase() || $this->ddevTestDatabase) {
            return null;
        }

        $elements = PhpunitFile::read($this);
        $database = $elements['env:DB_DATABASE'][0] ?? null;
        $connection = $elements['env:DB_CONNECTION'][0] ?? null;

        if ($database === null || $database === '' || $database === ':memory:' || $database === $this->developmentDatabase()) {
            return null;
        }

        return $connection === null || $connection === $this->dbConnection() ? $database : null;
    }

    /**
     * Whether the test database is a plain identifier (/^[a-z][a-z0-9_]{0,62}$/): the
     * one check every file that writes the name into a shell, SQL or YAML makes. A kept
     * pin that is not plain stays in the PHPUnit file, but the DDEV hook and the CI
     * database service never carry it (DdevDatabasePlanner::notice() says so).
     *
     * @author michtio
     */
    public function testDatabaseIsPlain(): bool
    {
        return preg_match(self::IDENTIFIER, $this->testDatabase()) === 1;
    }

    /**
     * The development database: DB_DATABASE as `.env` (over `.env.example`) names it,
     * or null when neither names one.
     *
     * @author michtio
     */
    public function developmentDatabase(): ?string
    {
        $name = $this->envValues()['DB_DATABASE'] ?? null;

        return $name === null || $name === '' ? null : $name;
    }

    /**
     * The project slug: composer.json name after the slash (or the whole name), else
     * the directory name; lowercased, runs outside [a-z0-9] become one underscore,
     * underscores trimmed at both ends. Empty when nothing is left.
     *
     * @author michtio
     */
    public function slug(): string
    {
        $composer = $this->composerJson();
        $name = is_string($composer['name'] ?? null) && $composer['name'] !== '' ? $composer['name'] : basename($this->root);

        if (str_contains($name, '/')) {
            $name = substr($name, strrpos($name, '/') + 1);
        }

        return trim((string) preg_replace('/[^a-z0-9]+/', '_', strtolower($name)), '_');
    }

    /**
     * Live-provider flags: keys in .env.example or .env matching /^[A-Z][A-Z0-9_]*_LIVE(_MODE)?$/, sorted.
     *
     * @return list<string>
     * @author michtio
     */
    public function liveFlags(): array
    {
        $flags = [];

        foreach (['.env.example', '.env'] as $file) {
            foreach (array_keys($this->parseEnv($file)) as $key) {
                if (preg_match('/^[A-Z][A-Z0-9_]*_LIVE(_MODE)?$/', $key) === 1) {
                    $flags[$key] = true;
                }
            }
        }

        $flags = array_keys($flags);
        sort($flags);

        return $flags;
    }

    /**
     * composer.json decoded to arrays, or an empty array when absent or invalid.
     *
     * @return array<mixed>
     * @author michtio
     */
    public function composerJson(): array
    {
        $file = $this->root.'/composer.json';
        $data = is_file($file) ? json_decode((string) file_get_contents($file), true) : null;

        return is_array($data) ? $data : [];
    }

    /**
     * package.json decoded to arrays, or an empty array when absent or unreadable (a
     * UTF-8 byte order mark in front is ignored).
     *
     * @return array<mixed>
     * @author michtio
     */
    public function packageJson(): array
    {
        $content = $this->packageJsonContent();
        $data = $content === null ? null : json_decode($content, true);

        return is_array($data) && ! array_is_list($data) ? $data : [];
    }

    /**
     * Whether package.json exists but cannot be read as a JSON object: invalid JSON, or
     * a list or a scalar. The setup then reads nothing from it and writes nothing to it.
     *
     * @author michtio
     */
    public function packageJsonUnreadable(): bool
    {
        $content = $this->packageJsonContent();

        return $content !== null && ! json_decode($content) instanceof stdClass;
    }

    /**
     * Whether package.json lists Vitest in dependencies or devDependencies.
     *
     * @author michtio
     */
    public function usesVitest(): bool
    {
        return $this->listsPackage('vitest');
    }

    /**
     * Whether package.json lists Playwright, or a package that drives it, in dependencies
     * or devDependencies: `playwright`, `@playwright/test` or `@vitest/browser-playwright`
     * (Vitest browser mode). CI needs Playwright's browser then.
     *
     * @author michtio
     */
    public function usesPlaywright(): bool
    {
        return $this->listsPackage('playwright', '@playwright/test', '@vitest/browser-playwright');
    }

    /**
     * Whether the project has a front end: Vitest in package.json, or a `resources/js` directory (R92).
     *
     * @author michtio
     */
    public function hasFrontEnd(): bool
    {
        return $this->usesVitest() || is_dir($this->root.'/resources/js');
    }

    /**
     * Whether the gate command runs `npm run test`: the project has a front end and the
     * step has something to run. It has when package.json has a `test` script of its own,
     * or lists Vitest and its `scripts` can take the `test` script the setup adds (absent,
     * empty or an object). With no package.json, an unreadable one, `scripts` that is not
     * an object, or no Vitest and no `test` script (a stock Laravel skeleton), it has not,
     * since the step would fail every run: the gate command and the workflow get no step
     * and no Node steps, and the setup reports it (R92).
     *
     * @author michtio
     */
    public function runsFrontEndTests(): bool
    {
        return $this->hasFrontEnd() && ($this->hasNpmTestScript() || ($this->usesVitest() && $this->scriptsCanTakeTest()));
    }

    /**
     * Whether package.json has a `test` script, which `npm run test` needs.
     *
     * @author michtio
     */
    public function hasNpmTestScript(): bool
    {
        $scripts = $this->packageJson()['scripts'] ?? null;

        return is_array($scripts) && array_key_exists('test', $scripts);
    }

    /**
     * Whether the setup can add a `test` script to package.json: `scripts` is absent or
     * null, an empty object, or an object; not a string, a number or a list.
     *
     * @author michtio
     */
    public function scriptsCanTakeTest(): bool
    {
        $scripts = $this->packageJson()['scripts'] ?? null;

        return $scripts === null || $scripts === [] || (is_array($scripts) && ! array_is_list($scripts));
    }

    /**
     * Whether the project has the lockfile `npm ci` needs: package-lock.json, or npm-shrinkwrap.json.
     *
     * @author michtio
     */
    public function hasNpmLockfile(): bool
    {
        return is_file($this->root.'/package-lock.json') || is_file($this->root.'/npm-shrinkwrap.json');
    }

    /**
     * The lockfile of another package manager (`pnpm-lock.yaml`, `yarn.lock`), or null.
     *
     * @author michtio
     */
    public function otherLockfile(): ?string
    {
        foreach (['pnpm-lock.yaml', 'yarn.lock'] as $file) {
            if (is_file($this->root.'/'.$file)) {
                return $file;
            }
        }

        return null;
    }

    /**
     * Whether the workflow runs `npm ci` for the gate's front-end step: the step runs
     * (runsFrontEndTests()) and the project is not locked by another package manager
     * alone, since `npm ci` would fail on a pnpm or Yarn project and installing with
     * it would not match what the project runs. With no lockfile at all the step stays
     * (the setup warns that `npm ci` needs one).
     *
     * @author michtio
     */
    public function installsWithNpmCi(): bool
    {
        return $this->runsFrontEndTests() && ($this->hasNpmLockfile() || $this->otherLockfile() === null);
    }

    /**
     * Whether composer.json lists a package in require or require-dev.
     *
     * @author michtio
     */
    public function requires(string $package): bool
    {
        $composer = $this->composerJson();

        foreach (['require', 'require-dev'] as $section) {
            if (is_array($composer[$section] ?? null) && array_key_exists($package, $composer[$section])) {
                return true;
            }
        }

        return false;
    }

    /**
     * Values from .env.example overlaid with .env (.env wins).
     *
     * @return array<string, string>
     * @author michtio
     */
    public function envValues(): array
    {
        return array_merge($this->parseEnv('.env.example'), $this->parseEnv('.env'));
    }

    // Private Methods
    // =========================================================================

    /**
     * package.json's content without a UTF-8 byte order mark, or null when the file does not exist.
     *
     * @author michtio
     */
    private function packageJsonContent(): ?string
    {
        $file = $this->root.'/package.json';

        return is_file($file) ? JsonFile::withoutBom((string) file_get_contents($file)) : null;
    }

    /**
     * Whether package.json lists any of the packages in dependencies or devDependencies.
     *
     * @author michtio
     */
    private function listsPackage(string ...$names): bool
    {
        $package = $this->packageJson();

        foreach (['dependencies', 'devDependencies'] as $section) {
            foreach ($names as $name) {
                if (is_array($package[$section] ?? null) && array_key_exists($name, $package[$section])) {
                    return true;
                }
            }
        }

        return false;
    }

    /**
     * Whether composer.json requires orchestra/testbench in require or require-dev.
     *
     * @author michtio
     */
    private static function hasTestbench(string $root): bool
    {
        $file = $root.'/composer.json';

        if (! is_file($file)) {
            return false;
        }

        $composer = json_decode((string) file_get_contents($file), true);

        if (! is_array($composer)) {
            return false;
        }

        foreach (['require', 'require-dev'] as $section) {
            if (is_array($composer[$section] ?? null) && array_key_exists('orchestra/testbench', $composer[$section])) {
                return true;
            }
        }

        return false;
    }

    /**
     * The DDEV project type, read from .ddev/config.yaml and any config.*.yaml
     * override (later files win, as DDEV merges them), or null when unset.
     *
     * @author michtio
     */
    private static function ddevType(string $root): ?string
    {
        $files = glob($root.'/.ddev/config.*.yaml') ?: [];
        sort($files);
        array_unshift($files, $root.'/.ddev/config.yaml');

        $type = null;

        foreach ($files as $file) {
            if (is_file($file) && preg_match('/^type:\s*["\']?([A-Za-z0-9_-]+)/m', (string) file_get_contents($file), $match) === 1) {
                $type = $match[1];
            }
        }

        return $type;
    }

    /**
     * Parse one dotenv file into key => value (comments and blank lines skipped, quotes removed).
     *
     * @return array<string, string>
     * @author michtio
     */
    private function parseEnv(string $file): array
    {
        $path = $this->root.'/'.$file;

        if (! is_file($path)) {
            return [];
        }

        $values = [];

        foreach (preg_split('/\r\n|\n/', (string) file_get_contents($path)) ?: [] as $line) {
            $line = trim($line);

            if ($line === '' || str_starts_with($line, '#')) {
                continue;
            }

            if (preg_match('/^(?:export\s+)?([A-Za-z_][A-Za-z0-9_.]*)\s*=\s*(.*)$/', $line, $match) !== 1) {
                continue;
            }

            $value = $match[2];

            if (strlen($value) >= 2 && ($value[0] === '"' || $value[0] === "'") && str_ends_with($value, $value[0])) {
                $value = substr($value, 1, -1);
            } else {
                $value = trim((string) preg_replace('/\s+#.*$/', '', $value));
            }

            $values[$match[1]] = $value;
        }

        return $values;
    }
}
