<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup\Planners;

use LogicException;
use Michtio\LaravelClaudeSkills\Profile\ProfileValidator;
use Michtio\LaravelClaudeSkills\Setup\DdevCliDatabaseSource;
use Michtio\LaravelClaudeSkills\Setup\GitFiles;
use Michtio\LaravelClaudeSkills\Setup\PlannedFile;
use Michtio\LaravelClaudeSkills\Setup\Project;
use Symfony\Component\Yaml\Exception\ParseException;
use Symfony\Component\Yaml\Yaml;

/**
 * Writes `.github/workflows/claude-skills-gate.yml` when the profile sets
 * `laravel.ci` to true: a GitHub Actions workflow that runs the project's one gate
 * command, `composer test`, exactly as it runs locally. With `ci` false (the
 * default) the file is not written, and a copy the setup wrote is deleted.
 *
 * The workflow does not depend on the runner (CI never runs DDEV), so changing the
 * runner never changes it. It follows the project:
 * - PHP: the profile's `laravel.php_matrix` list as a matrix job; on `auto`, a
 *   package tests every minor from the floor of `require.php` to the latest the
 *   setup knows (PHP_MINORS), and an app one version, first match wins: the X.Y
 *   of `php_version` in the DDEV config (`.ddev/config.yaml` and its
 *   `config.*.yaml` overrides), of composer.json `config.platform.php`, the lowest
 *   X.Y of `require.php`, else 8.4;
 * - push: only to the long-lived environment branches, the profile's
 *   `laravel.branches` in its order, else the project's default (ReleaseLine:
 *   `develop`, `uat`, `production` for an app, `develop` and `v<major>` for a
 *   package; never `main`, whatever git's default branch is),
 *   plus every pull request; a newer run cancels an older one only for pull requests;
 * - database: for a suite that runs on MySQL, MariaDB or PostgreSQL (an app, or a
 *   package on the DDEV test database), a
 *   service container with the test database the PHPUnit pins name (the image of
 *   the DDEV database when `.ddev/config.yaml` exists, else the connection's);
 * - extra services: each name in the profile's `laravel.ci_services` adds a
 *   service container beside the database one, with its host and port in the job's
 *   env (`redis`: the redis image, REDIS_HOST and REDIS_PORT), proven by
 *   tests/Profile/CiServicesTest.php;
 * - PHP extensions: the profile's `laravel.ci_extensions` names go into the
 *   `setup-php` step's `extensions` input, setup-php's comma-separated list
 *   (README, "PHP Extension Support", checked 2026-12-03); with none the step has no
 *   `extensions` line. Proven by tests/Profile/CiExtensionsTest.php;
 * - sibling repositories: each entry of the profile's `laravel.ci_siblings` gets a step
 *   before `composer install` that clones `https://github.com/<repository>` to its path
 *   (`../<dir>`, where a Composer path repository looks for it), at its `ref` when given,
 *   and skips the clone when the path exists. actions/checkout cannot do it: its `path`
 *   must stay inside the workspace. With a `token_secret` the secret reaches that step's
 *   env only and git only as an `http.<url>.extraheader` set through `GIT_CONFIG_*` env
 *   for that step (the header form actions/checkout uses), never in the clone url, on
 *   git's argv or in the clone's config. Proven
 *   by tests/Profile/CiSiblingsWorkflowTest.php;
 * - local runners (act, or a runner on a private network): each service's `ports`
 *   entry reads its own optional workflow variable for the host port
 *   (`CI_DB_HOST_PORT`, `CI_REDIS_HOST_PORT`), and the gate step's own env reads
 *   `CI_DB_HOST`, `CI_DB_PORT`, `CI_REDIS_HOST` and `CI_REDIS_PORT` over the job's
 *   literal values, so a runner can move a colliding host port without moving the
 *   port the step connects to; an unset variable is an empty string on GitHub, so
 *   the defaults apply there. Proven by tests/Profile/LocalCiWorkflowTest.php;
 * - private dependencies: with the profile's `laravel.ci_composer_auth`, the
 *   `composer install` step (that step only) reads `COMPOSER_AUTH` from the
 *   repository secret of that name (tests/Profile/CiComposerAuthTest.php). The
 *   step secret wins over the `github-oauth.github.com` token setup-php writes
 *   into the global auth.json: Composer loads `COMPOSER_AUTH` after every
 *   auth.json and merges per host, the later source on top (composer 2.11.3,
 *   Factory::createComposer, Config::merge; tests/Profile/ComposerAuthPrecedenceTest.php
 *   pins the shape, tests/S12b/CONTRACT.md section 5);
 * - front end: for a project whose gate runs `npm run test` (Vitest in package.json, or a
 *   `resources/js` directory; Project::runsFrontEndTests(), R92), `actions/setup-node`
 *   (the version of `.nvmrc`, else of `engines.node` in package.json, else `lts/*`) and
 *   `npm ci` run before the gate step, whose `composer test` holds `npm run test`
 *   (ComposerScriptPlanner); with no such step the workflow has neither
 *   (tests/Profile/FrontEndGateWiringTest.php, tests/Profile/FrontEndSetupTest.php);
 * - gitleaks: installed from its release, the x64 or arm64 archive by `uname -m`,
 *   checksum verified, because the secret scan step of `composer test` fails in CI
 *   without it; any other architecture fails the step before a download
 *   (tests/Profile/LocalCiWorkflowTest.php).
 *
 * Actions, each on its latest major and Node 24, pinned to the major tag (checked
 * 2026-11-27 against each repository's latest release and its action.yml):
 * actions/checkout v7 (v7.0.1), shivammathur/setup-php v2 (2.40.0),
 * actions/cache v6 (v6.1.0); for a project with a front end, checked 2026-12-01,
 * actions/setup-node v7 (v7.1.0, `using: 'node24'`). gitleaks 8.30.1 is its latest release on the same date.
 *
 * @author michtio
 */
final class WorkflowPlanner implements Planner
{
    // Constants
    // =========================================================================

    /**
     * Path of the workflow.
     */
    public const PATH = '.github/workflows/claude-skills-gate.yml';

    /**
     * The gitleaks release the workflow installs, and the sha256 of its linux_x64 archive.
     */
    public const GITLEAKS_VERSION = '8.30.1';

    public const GITLEAKS_SHA256 = '551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb';

    /**
     * The `run` line of the step that installs the dependencies, the one step that
     * reads `COMPOSER_AUTH` when the profile sets `laravel.ci_composer_auth`.
     */
    private const INSTALL_RUN = '        run: composer install --no-interaction --no-progress --prefer-dist';

    /**
     * The action that sets Node up for a project with a front end, pinned to the major tag.
     */
    private const SETUP_NODE = 'actions/setup-node@v7';

    /**
     * The PHP version when composer.json names none.
     */
    public const DEFAULT_PHP = '8.4';

    /**
     * Every PHP minor the setup knows, oldest first; the last is the latest a package
     * matrix reaches on `auto`.
     */
    public const PHP_MINORS = ['7.4', '8.0', '8.1', '8.2', '8.3', '8.4', '8.5'];

    /**
     * Database images: DDEV database type => [image, default version, port, user, password].
     */
    private const DATABASES = [
        'mysql' => ['mysql', '8.4', 3306, 'root', 'root'],
        'mariadb' => ['mariadb', '11.4', 3306, 'root', 'root'],
        'postgres' => ['postgres', '17', 5432, 'postgres', 'postgres'],
    ];

    /**
     * Extra service containers: name => [image, port, health command, host env key, port env key].
     * The redis tag is its latest major on Docker Hub, checked 2026-11-28.
     */
    private const SERVICES = [
        'redis' => ['redis:8-alpine', 6379, 'redis-cli ping', 'REDIS_HOST', 'REDIS_PORT'],
    ];

    /**
     * The prefix of the workflow variables a local runner sets: `CI_` plus the env key,
     * `CI_DB_PORT` for the port the gate step connects to; a service's host port reads
     * `CI_` plus the port env key with `_HOST_PORT` for `_PORT`, `CI_DB_HOST_PORT`.
     */
    private const VARIABLE_PREFIX = 'CI_';

    // Public Methods
    // =========================================================================

    /**
     * Take the profile's `laravel.ci`, `laravel.php_matrix`, `laravel.ci_services`,
     * `laravel.branches`, `laravel.ci_composer_auth` and `laravel.ci_extensions` options.
     *
     * @param string|list<string> $phpMatrix `auto`, or the PHP versions to test on.
     * @param list<string> $services The extra service containers, names from SERVICES.
     * @param list<string> $branches The branches a push runs the workflow on, validated by ProfileValidator::BRANCH_NAME.
     * @param bool $composerAuth Whether the `composer install` step reads the `COMPOSER_AUTH` secret (`laravel.ci_composer_auth`).
     * @param list<string> $extensions The PHP extensions the `setup-php` step installs, validated by ProfileValidator::EXTENSION_NAME.
     * @param list<array{repository: string, path: string, ref: string|null, token_secret: string|null}> $siblings The sibling repositories to clone before `composer install` (`laravel.ci_siblings`), validated by ProfileValidator.
     * @author michtio
     */
    public function __construct(
        private readonly bool $ci,
        private readonly string|array $phpMatrix = 'auto',
        private readonly array $services = [],
        private readonly array $branches = ProfileValidator::BRANCHES,
        private readonly bool $composerAuth = false,
        private readonly array $extensions = [],
        private readonly array $siblings = [],
    ) {
    }

    /**
     * Plan the workflow, or its absence. When the current workflow holds a service
     * the profile could produce but does not list, the note shown beside a hand edit
     * names the `laravel.ci_services` value that keeps it.
     *
     * @author michtio
     */
    public function plan(Project $project): PlannedFile
    {
        return PlannedFile::whole(
            $project->root,
            self::PATH,
            $this->ci ? $this->content($project) : null,
            replaceNote: $this->ci ? $this->servicesNote(PlannedFile::read($project->root, self::PATH)) : null,
        );
    }

    /**
     * The hint for services a hand edit added that `laravel.ci_services` produces
     * (ProfileValidator::CI_SERVICES) but the profile does not list, or null. A service
     * counts by its key or its image's name; one with no image in the setup
     * (memcached) gets no hint. Proven by tests/Profile/WorkflowServiceHintTest.php.
     *
     * @author michtio
     */
    public function servicesNote(?string $current): ?string
    {
        if ($current === null) {
            return null;
        }

        try {
            $workflow = Yaml::parse($current);
        } catch (ParseException) {
            return null;
        }

        $jobs = is_array($workflow) && is_array($workflow['jobs'] ?? null) ? $workflow['jobs'] : [];
        $found = [];

        foreach ($jobs as $job) {
            $services = is_array($job) && is_array($job['services'] ?? null) ? $job['services'] : [];

            foreach ($services as $key => $service) {
                $image = is_array($service) && is_string($service['image'] ?? null) ? $service['image'] : '';
                $name = preg_replace('/[:@].*$/', '', basename($image));

                foreach (ProfileValidator::CI_SERVICES as $known) {
                    if (($key === $known || $name === $known) && ! in_array($known, $this->services, true)) {
                        $found[$known] = true;
                    }
                }
            }
        }

        if ($found === []) {
            return null;
        }

        $keep = array_values(array_unique([...$this->services, ...array_keys($found)]));

        return 'set laravel.ci_services: ["'.implode('", "', $keep).'"] in .ai/skills-profile.json to keep it';
    }

    /**
     * The workflow for the project.
     *
     * @author michtio
     */
    public function content(Project $project): string
    {
        $database = $this->database($project);
        $lines = [
            '# Written by claude-skills:setup because .ai/skills-profile.json sets laravel.ci to true.',
            '# Runs the one gate command, composer test, as it runs locally. The setup refreshes',
            '# this file and deletes it when ci goes back to false: edit it by hand only if you accept that.',
            'name: claude-skills gate',
            '',
            'on:',
            '  push:',
            '    branches:',
            ...array_map(static fn (string $branch): string => "      - '".$branch."'", $this->branches),
            '  pull_request:',
            '',
            'permissions:',
            '  contents: read',
            '',
            'concurrency:',
            '  group: claude-skills-gate-${{ github.ref }}',
            "  cancel-in-progress: \${{ github.event_name == 'pull_request' }}",
            '',
            'jobs:',
            '  gate:',
            '    runs-on: ubuntu-latest',
        ];
        $matrix = $this->matrix($project);

        if ($matrix !== null) {
            $lines[] = '    strategy:';
            $lines[] = '      fail-fast: false';
            $lines[] = '      matrix:';
            $lines[] = '        php:';

            foreach ($matrix as $version) {
                $lines[] = "          - '".$version."'";
            }
        }

        $services = $this->services;
        $env = [];
        $gateEnv = [];

        if ($database !== null || $services !== []) {
            $lines[] = '    services:';
        }

        if ($database !== null) {
            [$image, $port, $user, $password, $name] = $database;
            $kind = explode(':', $image)[0];
            $lines[] = '      database:';
            $lines[] = '        image: '.$image;
            $lines[] = '        env:';

            if ($kind === 'postgres') {
                $lines[] = '          POSTGRES_USER: '.$user;
                $lines[] = '          POSTGRES_PASSWORD: '.$password;
                $nameKey = 'POSTGRES_DB';
                $health = 'pg_isready -U '.$user;
            } elseif ($kind === 'mariadb') {
                $lines[] = '          MARIADB_ROOT_PASSWORD: '.$password;
                $nameKey = 'MARIADB_DATABASE';
                $health = 'healthcheck.sh --connect --innodb_initialized';
            } else {
                $lines[] = '          MYSQL_ROOT_PASSWORD: '.$password;
                $nameKey = 'MYSQL_DATABASE';
                $health = 'mysqladmin ping -h 127.0.0.1 -p'.$password;
            }

            if ($name !== null) {
                $lines[] = '          '.$nameKey.": '".$name."'";
            }

            $lines[] = '        ports:';
            $lines[] = '          - '.$this->hostPort('DB_PORT', $port);
            $lines[] = '        options: >-';
            $lines[] = '          --health-cmd="'.$health.'"';
            $lines[] = '          --health-interval=5s';
            $lines[] = '          --health-timeout=5s';
            $lines[] = '          --health-retries=20';
            $env = ['DB_HOST' => '127.0.0.1', 'DB_PORT' => (string) $port, 'DB_USERNAME' => $user, 'DB_PASSWORD' => $password];
            $gateEnv['DB_HOST'] = $this->variable('DB_HOST', "'127.0.0.1'");
            $gateEnv['DB_PORT'] = $this->variable('DB_PORT', (string) $port);
        }

        foreach ($services as $service) {
            [$image, $port, $health, $hostKey, $portKey] = self::SERVICES[$service];
            array_push(
                $lines,
                '      '.$service.':',
                '        image: '.$image,
                '        ports:',
                '          - '.$this->hostPort($portKey, $port),
                '        options: >-',
                '          --health-cmd="'.$health.'"',
                '          --health-interval=5s',
                '          --health-timeout=5s',
                '          --health-retries=20',
            );
            $env[$hostKey] = '127.0.0.1';
            $env[$portKey] = (string) $port;
            $gateEnv[$hostKey] = $this->variable($hostKey, "'127.0.0.1'");
            $gateEnv[$portKey] = $this->variable($portKey, (string) $port);
        }

        if ($env !== []) {
            $lines[] = '    env:';

            foreach ($env as $key => $value) {
                $lines[] = '      '.$key.': '.$value;
            }
        }

        array_push(
            $lines,
            '    steps:',
            '      - uses: actions/checkout@v7',
            '',
            '      - uses: shivammathur/setup-php@v2',
            '        with:',
            $matrix === null ? "          php-version: '".$this->phpVersion($project)."'" : '          php-version: ${{ matrix.php }}',
        );

        if ($this->extensions !== []) {
            // setup-php's `extensions` input is one comma-separated string.
            $lines[] = '          extensions: '.implode(', ', $this->extensions);
        }

        array_push(
            $lines,
            '          coverage: none',
            '',
            '      - name: Find the Composer cache directory',
            '        id: composer-cache',
            '        run: echo "dir=$(composer config cache-files-dir)" >> "$GITHUB_OUTPUT"',
            '',
            '      - uses: actions/cache@v6',
            '        with:',
            '          path: ${{ steps.composer-cache.outputs.dir }}',
            "          key: composer-\${{ runner.os }}-\${{ hashFiles('composer.json', 'composer.lock') }}",
            '          restore-keys: composer-${{ runner.os }}-',
            '',
        );
        array_push($lines, ...$this->siblingSteps());
        array_push(
            $lines,
            '      - name: Install dependencies',
            self::INSTALL_RUN,
            '',
        );
        array_push($lines, ...$this->frontEndSteps($project));
        array_push(
            $lines,
            '      - name: Install gitleaks (the secret scan of composer test)',
            '        env:',
            '          GITLEAKS_VERSION: '.self::GITLEAKS_VERSION,
            '          GITLEAKS_SHA256_X64: '.self::GITLEAKS_SHA256,
            '          GITLEAKS_SHA256_ARM64: '.GitFiles::GITLEAKS_SHA256_ARM64,
            '        run: |',
            '          machine="$(uname -m)"',
            '          case "$machine" in',
            '            x86_64) arch=x64; sum="$GITLEAKS_SHA256_X64" ;;',
            '            aarch64|arm64) arch=arm64; sum="$GITLEAKS_SHA256_ARM64" ;;',
            '            *) echo "gitleaks: no pinned archive for $machine" >&2; exit 1 ;;',
            '          esac',
            '          archive="$RUNNER_TEMP/gitleaks.tar.gz"',
            '          curl -sSfL -o "$archive" "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/gitleaks_${GITLEAKS_VERSION}_linux_${arch}.tar.gz"',
            '          echo "${sum}  $archive" | sha256sum -c -',
            '          mkdir -p "$HOME/.local/bin"',
            '          tar -xzf "$archive" -C "$HOME/.local/bin" gitleaks',
            '          echo "$HOME/.local/bin" >> "$GITHUB_PATH"',
            '',
            '      - name: Set a throwaway application key',
            '        run: echo "APP_KEY=base64:$(openssl rand -base64 32)" >> "$GITHUB_ENV"',
            '',
            '      - name: Gate',
        );

        if ($gateEnv !== []) {
            // A step's env wins over the job's: the job keeps its literal values, a local runner overrides here.
            $lines[] = '        env:';

            foreach ($gateEnv as $key => $value) {
                $lines[] = '          '.$key.': '.$value;
            }
        }

        $lines[] = '        run: composer test';

        if ($this->composerAuth) {
            // The secret reaches only the step that resolves dependencies, never the job's env.
            $install = array_search(self::INSTALL_RUN, $lines, true);

            if ($install === false) {
                throw new LogicException('The workflow has no composer install step to give COMPOSER_AUTH to.');
            }

            array_splice($lines, $install, 0, ['        env:', '          COMPOSER_AUTH: ${{ secrets.COMPOSER_AUTH }}']);
        }

        return implode("\n", $lines)."\n";
    }

    // Private Methods
    // =========================================================================

    /**
     * One step per sibling repository (`laravel.ci_siblings`), each followed by a blank
     * line. Every value is validated (ProfileValidator::SIBLING_REPOSITORY, SIBLING_PATH,
     * BRANCH_NAME, SECRET_NAME), so none holds a quote or a shell character; they are
     * single-quoted all the same. The token, when the sibling names a secret, is masked
     * in its encoded form and reaches git as a header through `GIT_CONFIG_*` env for the
     * rest of that step only (never on git's argv or in the clone's config); an empty
     * secret (a pull request from a fork) clones without it. A failed clone names the
     * repository and the secret, and says when the secret is empty. A path that already
     * exists is skipped only when it is a git checkout, echoing the ref it holds (with a
     * warning when that is not the sibling's `ref`, or its origin is another repository);
     * anything else there fails the step.
     *
     * @return list<string>
     * @author michtio
     */
    private function siblingSteps(): array
    {
        $steps = [];

        foreach ($this->siblings as $sibling) {
            $path = "'".$sibling['path']."'";
            $url = "'https://github.com/".$sibling['repository'].".git'";
            $options = '--depth 1'.($sibling['ref'] !== null ? " --branch '".$sibling['ref']."'" : '');
            $failed = '::error::clone of '.$sibling['repository'].' failed'
                .($sibling['token_secret'] !== null ? ' (token_secret '.$sibling['token_secret'].': check its repository access)' : '');
            array_push($steps, '      - name: Clone '.$sibling['repository'].' into '.$sibling['path']);

            if ($sibling['token_secret'] !== null) {
                array_push($steps, '        env:', '          SIBLING_TOKEN: ${{ secrets.'.$sibling['token_secret'].' }}');
            }

            array_push(
                $steps,
                '        run: |',
                '          if [ -e '.$path.' ]; then',
                '            if [ ! -d '.$path.' ] || [ "$(git -C '.$path.' rev-parse --show-toplevel 2>/dev/null)" != "$(cd '.$path.' && pwd -P)" ]; then',
                "              echo '::error::".$sibling['path']." exists but is not a git checkout: remove it so the workflow clones it'",
                '              exit 1',
                '            fi',
                '            found="$(git -C '.$path.' symbolic-ref -q --short HEAD || git -C '.$path.' describe --tags --exact-match 2>/dev/null || git -C '.$path.' rev-parse --short HEAD)"',
            );

            $steps[] = '            if [ "$(git -C '.$path.' remote get-url origin 2>/dev/null || true)" != '.$url." ]; then echo '::warning::".$sibling['path'].' is not a clone of https://github.com/'.$sibling['repository'].".git'; fi";

            if ($sibling['ref'] !== null) {
                $steps[] = "            if [ \"\$found\" != '".$sibling['ref']."' ]; then echo '::warning::".$sibling['path'].' is not at '.$sibling['ref']."'; fi";
            }

            array_push(
                $steps,
                '            echo '.$path.' is already there at "$found", not cloned',
                '            exit 0',
                '          fi',
            );

            if ($sibling['token_secret'] === null) {
                $steps[] = '          git clone '.$options.' '.$url.' '.$path." || { echo '".$failed."'; exit 1; }";
                $steps[] = '';

                continue;
            }

            array_push(
                $steps,
                '          if [ -n "$SIBLING_TOKEN" ]; then',
                '            auth="$(printf \'x-access-token:%s\' "$SIBLING_TOKEN" | base64 | tr -d \'\n\')"',
                '            echo "::add-mask::$auth"',
                '            export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com/.extraheader',
                '            export GIT_CONFIG_VALUE_0="AUTHORIZATION: basic $auth"',
                '          fi',
                '          git clone '.$options.' '.$url.' '.$path.' || {',
                '            if [ -z "$SIBLING_TOKEN" ]; then echo "::error::the secret '.$sibling['token_secret'].' is empty or not set: check token_secret in .ai/skills-profile.json"; fi',
                "            echo '".$failed."'",
                '            exit 1',
                '          }',
            );

            $steps[] = '';
        }

        return $steps;
    }

    /**
     * The steps that set Node up and install its dependencies, for a project whose gate
     * runs `npm run test` and that installs with npm (Project::installsWithNpmCi()), each
     * followed by a blank line; none otherwise (a pnpm or Yarn lockfile alone is
     * reported by Advisories, not installed with `npm ci`). The tests run in the gate step,
     * `composer test`, which holds `npm run test` (R92). The Node version is the project's:
     * `.nvmrc`, else `engines.node` of package.json, else the latest LTS. `npm ci` needs
     * the project's package-lock.json. A project that lists Playwright, or a package that
     * drives it (Project::usesPlaywright()), also gets its Chromium and system libraries
     * installed before the gate step, which Vitest browser mode needs.
     *
     * @return list<string>
     * @author michtio
     */
    private function frontEndSteps(Project $project): array
    {
        if (! $project->installsWithNpmCi()) {
            return [];
        }

        $engines = $project->packageJson()['engines'] ?? null;

        $version = match (true) {
            is_file($project->root.'/.nvmrc') => '          node-version-file: .nvmrc',
            is_array($engines) && is_string($engines['node'] ?? null) && $engines['node'] !== '' => '          node-version-file: package.json',
            default => "          node-version: 'lts/*'",
        };

        $steps = [
            '      - uses: '.self::SETUP_NODE,
            '        with:',
            $version,
            '',
            '      - name: Install front-end dependencies',
            '        run: npm ci',
            '',
        ];

        if ($project->usesPlaywright()) {
            array_push($steps, '      - name: Install Playwright Chromium', '        run: npx playwright install --with-deps chromium', '');
        }

        return $steps;
    }

    /**
     * The expression that reads the optional workflow variable for an env key
     * (`CI_` plus the key), with the GitHub-hosted default, double-quoted for YAML.
     *
     * @author michtio
     */
    private function variable(string $key, string $default): string
    {
        return '"${{ vars.'.self::VARIABLE_PREFIX.$key.' || '.$default.' }}"';
    }

    /**
     * A service's `ports` entry: the host port from its own optional workflow variable
     * (`DB_PORT` reads `CI_DB_HOST_PORT`, `REDIS_PORT` reads `CI_REDIS_HOST_PORT`), the
     * container port by default, mapped to the container port. It never reads the
     * step's `CI_*_PORT`, so moving the host port leaves the step's port alone.
     *
     * @author michtio
     */
    private function hostPort(string $portKey, int $port): string
    {
        $variable = self::VARIABLE_PREFIX.substr($portKey, 0, -strlen('_PORT')).'_HOST_PORT';

        return '"${{ vars.'.$variable.' || '.$port.' }}:'.$port.'"';
    }

    /**
     * The PHP versions of the job's matrix, or null for a single version: the
     * profile's list when it sets one; on `auto`, for a package, every minor from
     * the floor of require.php (its lowest X.Y, else the default version) to the
     * latest the setup knows; on `auto`, for an app, none.
     *
     * @return list<string>|null
     * @author michtio
     */
    private function matrix(Project $project): ?array
    {
        if (is_array($this->phpMatrix)) {
            return $this->phpMatrix;
        }

        if (! $project->isPackage()) {
            return null;
        }

        $floor = $this->requiredPhp($project) ?? self::DEFAULT_PHP;
        $versions = array_values(array_filter(
            self::PHP_MINORS,
            static fn (string $version): bool => version_compare($version, $floor, '>='),
        ));

        return $versions === [] ? [$floor] : $versions;
    }

    /**
     * The lowest X.Y of composer.json require.php, or null when it names none.
     *
     * @author michtio
     */
    private function requiredPhp(Project $project): ?string
    {
        $composer = $project->composerJson();
        $constraint = is_array($composer['require'] ?? null) ? ($composer['require']['php'] ?? null) : null;

        if (! is_string($constraint) || preg_match_all('/(\d+)\.(\d+)/', $constraint, $matches, PREG_SET_ORDER) === 0) {
            return null;
        }

        $versions = array_map(static fn (array $m): string => $m[1].'.'.$m[2], $matches);
        usort($versions, static fn (string $a, string $b): int => version_compare($a, $b));

        return $versions[0];
    }

    /**
     * The PHP version for CI, first match wins: the DDEV php_version, config.platform.php,
     * the lowest X.Y of require.php, the default.
     *
     * @author michtio
     */
    private function phpVersion(Project $project): string
    {
        $ddev = $project->ddevConfig()['php_version'] ?? null;

        if ((is_string($ddev) || is_int($ddev) || is_float($ddev)) && preg_match('/^(\d+)\.(\d+)/', (string) $ddev, $m) === 1) {
            return $m[1].'.'.$m[2];
        }

        $composer = $project->composerJson();
        $platform = is_array($composer['config'] ?? null) && is_array($composer['config']['platform'] ?? null)
            ? ($composer['config']['platform']['php'] ?? null)
            : null;

        if (is_string($platform) && preg_match('/^(\d+)\.(\d+)/', $platform, $m) === 1) {
            return $m[1].'.'.$m[2];
        }

        return $this->requiredPhp($project) ?? self::DEFAULT_PHP;
    }

    /**
     * The database service for an app on a server database: [image, port, user,
     * password, test database name], or null when the suite needs none. The name is
     * null for a kept test database that is not a plain identifier (nothing the
     * project wrote is put into the workflow; the notice tells the person to create it).
     *
     * @return array{0: string, 1: int, 2: string, 3: string, 4: string|null}|null
     * @author michtio
     */
    private function database(Project $project): ?array
    {
        if ($project->usesMemoryDatabase()) {
            return null;
        }

        $type = match ($project->dbConnection()) {
            'mysql' => 'mysql',
            'mariadb' => 'mariadb',
            'pgsql' => 'postgres',
            default => null,
        };

        if ($type === null) {
            return null;
        }

        $version = null;
        $ddev = $this->ddevDatabase($project);

        if ($ddev !== null) {
            [$type, $version] = $ddev;
        }

        [$image, $defaultVersion, $port, $user, $password] = self::DATABASES[$type];

        return [$image.':'.($version ?? $defaultVersion), $port, $user, $password, $project->testDatabaseIsPlain() ? $project->testDatabase() : null];
    }

    /**
     * The database type and version of `.ddev/config.yaml`; when the file does not
     * name them in full, the ones the installed DDEV reports (resolved on the project
     * for a package on the DDEV test database and for an app, so CI tests the engine
     * and version the project runs locally; with no type and no answer from DDEV,
     * DDEV's documented default, DdevCliDatabaseSource::DDEV_DEFAULT_DATABASE; with a
     * type and no version, DDEV's documented version for mariadb, else the image's
     * default version), or null without a DDEV config or for a type the
     * workflow has no image for. Proven by tests/Profile/AppDdevDatabaseImageTest.php.
     *
     * @return array{0: string, 1: string}|null
     * @author michtio
     */
    private function ddevDatabase(Project $project): ?array
    {
        if (! is_file($project->root.'/.ddev/config.yaml')) {
            return null;
        }

        if ($project->ddevDatabase !== null && isset(self::DATABASES[$project->ddevDatabase['type']])) {
            return [$project->ddevDatabase['type'], $project->ddevDatabase['version']];
        }

        $config = $project->ddevConfig();
        $database = is_array($config['database'] ?? null) ? $config['database'] : [];

        // No type: the project runs DDEV's default, and DDEV could not be asked (else ddevDatabase is set).
        if (! is_string($database['type'] ?? null)) {
            return DdevCliDatabaseSource::DDEV_DEFAULT_DATABASE;
        }

        $type = $database['type'];
        $version = $database['version'] ?? null;
        $version = is_string($version) || is_int($version) || is_float($version) ? (string) $version : null;

        if (! isset(self::DATABASES[$type])) {
            return null;
        }

        if ($version === null || preg_match('/^[0-9][0-9.]*$/', $version) !== 1) {
            // DDEV documents a default version for MariaDB only; mysql and postgres keep the image's default.
            $version = $type === DdevCliDatabaseSource::DDEV_DEFAULT_DATABASE[0]
                ? DdevCliDatabaseSource::DDEV_DEFAULT_DATABASE[1]
                : self::DATABASES[$type][1];
        }

        return [$type, $version];
    }
}
