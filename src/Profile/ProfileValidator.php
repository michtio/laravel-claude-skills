<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Profile;

use Michtio\LaravelClaudeSkills\Setup\SetupState;

use stdClass;

/**
 * Validates a decoded `.ai/skills-profile.json` (JSON objects as stdClass, so an
 * empty object and an empty list stay apart).
 *
 * Shared keys follow the rules of `schema/skills-profile.schema.json` (the file
 * the Craft pack ships, byte for byte): `version` is the integer 1; `managed_by`,
 * `setup`, `craft` and its `answers` and `choices` are objects; `gate_tests` is
 * `locked` or `builder-written`; `builders` and `setup.steps` are lists of objects
 * with string `name` and `command`, and a builder `name` matches BUILDER_NAME in full. The schema leaves `laravel` and `verdicts` as
 * open objects, so their entries are checked here: the Laravel options (the five
 * of LARAVEL_DEFAULTS, the six of OPTIONAL_DEFAULTS and the four of SEPARATE_OPTIONS)
 * and the fields of each verdict.
 *
 * Unknown keys are allowed at every level (the schema's "unknown keys are kept and
 * ignored"); unknownLaravelKeys() lists the ones under `laravel` so the setup can
 * say it ignores them. The first offending field, in document order of the checks,
 * is reported as a ProfileException with its dotted path.
 *
 * @author michtio
 */
final class ProfileValidator
{
    // Constants
    // =========================================================================

    /**
     * A builder name, matched in full (`\z`, so a trailing newline is refused): the
     * schema's `^[A-Za-z0-9._-]{1,64}$`. A gated build passes the name on a shell line,
     * so nothing else gets through (tests/Profile/BuilderNameValidationTest.php).
     */
    public const BUILDER_NAME = '/^[A-Za-z0-9._-]{1,64}\z/';

    /**
     * The Laravel options and their defaults, in the order they are stated.
     */
    public const LARAVEL_DEFAULTS = [
        'runner' => 'auto',
        'house_style' => true,
        'phpstan_level' => 8,
        'monitoring' => 'none',
        'ci' => false,
    ];

    /**
     * The Laravel options that are listed by Profile::laravel() only when the profile
     * sets them, with their defaults, in that order: `test_database` (auto or ddev),
     * `php_matrix` (auto or a list of X.Y versions), `test_pins` (name => value
     * or `env`; empty means no override), `ci_services` (extra service containers
     * for the CI workflow's gate job; empty means none), `branches` (the branches
     * a push runs the CI workflow on; BRANCHES by default, a package's release line
     * from ReleaseLine) and `ci_composer_auth`
     * (the CI workflow's `composer install` step reads the `COMPOSER_AUTH` secret;
     * false by default).
     */
    public const OPTIONAL_DEFAULTS = [
        'test_database' => 'auto',
        'php_matrix' => 'auto',
        'test_pins' => [],
        'ci_services' => [],
        'branches' => self::BRANCHES,
        'ci_composer_auth' => false,
    ];

    /**
     * The Laravel options that Profile reads beside effective(), whose key list is a
     * contract (tests/Profile/S9bRound3Test.php), with their defaults: `ci_extensions`
     * (PHP extensions for the CI workflow's `setup-php` step; empty means none),
     * `ci_siblings` (sibling repositories the CI workflow clones before `composer install`;
     * empty means none) and `suite_budget` (the size or time of the full suite past which
     * the gated-build docs call for a consolidation-and-speed slice) and `setup_skip`
     * (paths the setup never writes; empty means none), read by Profile::ciExtensions(),
     * Profile::ciSiblings(), Profile::suiteBudget() and Profile::setupSkip() and printed
     * after the effective options.
     */
    public const SEPARATE_OPTIONS = [
        'ci_extensions' => [],
        'ci_siblings' => [],
        'suite_budget' => self::SUITE_BUDGET,
        'setup_skip' => [],
    ];

    /**
     * The default `laravel.suite_budget`: the number of tests and the seconds of the one
     * gate command past which a consolidation-and-speed slice is due.
     */
    public const SUITE_BUDGET = ['tests' => 1000, 'seconds' => 300];

    /**
     * The fields a `laravel.ci_siblings` entry may hold; `repository` and `path` are required.
     */
    public const SIBLING_FIELDS = ['repository', 'path', 'ref', 'token_secret'];

    /**
     * A sibling's `repository`, matched in full: `<owner>/<name>` as GitHub names them
     * (an owner of letters, digits and `-`; a name of letters, digits, `.`, `_` and `-`
     * that is not `.` or `..`). Written into the workflow's clone url, so no space,
     * quote or shell character gets through (tests/Profile/CiSiblingsValidationTest.php).
     */
    public const SIBLING_REPOSITORY = '#^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/(?!\.\.?\z)[A-Za-z0-9._-]{1,100}\z#';

    /**
     * A sibling's `path`, matched in full: `../<dir>`, one `../` and one directory of
     * letters, digits, `.`, `_` and `-` that does not start with `.` (so no `..` climbs
     * back in, no hidden directory is named and no path nests inside another). Written
     * into the clone step's script.
     */
    public const SIBLING_PATH = '#^\.\./[A-Za-z0-9_][A-Za-z0-9._-]{0,99}\z#';

    /**
     * A sibling's `token_secret`, matched in full: a GitHub Actions secret name (letters,
     * digits and `_`, not starting with a digit). GitHub refuses names that start with
     * `GITHUB_` in any case, so those are refused too.
     */
    public const SECRET_NAME = '/^[A-Za-z_][A-Za-z0-9_]{0,99}\z/';

    /**
     * A PHP extension name `laravel.ci_extensions` may hold, matched in full (`\z`, so
     * a trailing newline is refused): a name as setup-php's `extensions` input takes it,
     * optionally with a version or stability suffix (`swoole-1.9.3`, `xdebug-beta`).
     * The names are joined by commas into the workflow's YAML, so no comma, space,
     * quote or `:` (setup-php's disable prefix) gets through
     * (tests/Profile/CiExtensionsValidationTest.php).
     */
    public const EXTENSION_NAME = '/^[A-Za-z][A-Za-z0-9_]{0,63}(?:-[A-Za-z0-9.]{1,32})?\z/';

    /**
     * Names EXTENSION_NAME lets through that YAML 1.1 or 1.2 reads as a null or a
     * boolean when one stands alone as the plain `extensions:` value, compared
     * case-insensitively; no PHP extension has one, so `laravel.ci_extensions` refuses them.
     */
    public const YAML_KEYWORDS = ['null', 'true', 'false', 'yes', 'no', 'on', 'off', 'y', 'n'];

    /**
     * The long-lived environment branches the CI workflow pushes on when the profile
     * names none (gitflow, no `main`): `laravel.branches` replaces the list, so a
     * client with a staging environment adds `staging`. Proven by
     * tests/Profile/WorkflowBranchesTest.php.
     */
    public const BRANCHES = ['develop', 'uat', 'production'];

    /**
     * A branch name `laravel.branches` may hold, matched in full (`\z`, so a trailing
     * newline is refused): letters, digits, `.`, `_`, `/` and `-`, starting with a
     * letter or digit. Git's own refusals within those characters (`git check-ref-format`):
     * `..`, `//`, a part starting with `.` or ending in `.lock`, a trailing `/` or `.`.
     * The pack's own: a part starting with `-` (git accepts it after a `/`), so no part
     * reads as an option. The name is written into the workflow's YAML, so no space or
     * quote gets through.
     */
    public const BRANCH_NAME = '#^(?!.*\.\.)(?!.*//)(?!.*\.lock(?:/|\z))(?!.*[/.]\z)(?!.*/[.-])[A-Za-z0-9][A-Za-z0-9._/-]{0,99}\z#';

    /**
     * Branch names `laravel.branches` refuses even when listed, compared case-insensitively
     * (`Main`, `MASTER`): the team works in gitflow with environment branches and never
     * a `main` or `master`.
     */
    public const FORBIDDEN_BRANCHES = ['main', 'master'];

    /**
     * The services `laravel.ci_services` may name: the ones the CI workflow has an
     * image for. Refusing any other
     * name is proven by tests/Profile/CiServicesValidationTest.php.
     */
    public const CI_SERVICES = ['redis'];

    /**
     * Allowed values of `laravel.test_database`.
     */
    public const TEST_DATABASES = ['auto', 'ddev'];

    /**
     * The PHPUnit pins `laravel.test_pins` may name. The database, `APP_ENV` and
     * live-flag pins decide what the suite reaches, so they cannot be named.
     */
    public const PIN_NAMES = ['SESSION_DRIVER', 'CACHE_STORE', 'QUEUE_CONNECTION', 'MAIL_MAILER'];

    /**
     * The value of a `laravel.test_pins` entry that leaves the pin unforced, so the
     * shell's value wins and the standard value is only the default.
     */
    public const PIN_FROM_ENV = 'env';

    /**
     * Allowed values of `laravel.runner`.
     */
    public const RUNNERS = ['auto', 'ddev', 'host'];

    /**
     * Allowed values of `laravel.monitoring`.
     */
    public const MONITORING = ['none', 'sentry', 'nightwatch'];

    /**
     * Allowed values of `laravel.pack_learnings`: whether hand-back learnings are queued
     * and offered for reporting to the pack (`report`) or not (`off`). It has no default
     * here: the setup reads it from the file only and writes it only through
     * `--pack-learnings` (tests/Profile/PackLearningsSetupTest.php), so it is no option of
     * Profile::laravel() or effective().
     */
    public const PACK_LEARNINGS = ['report', 'off'];

    /**
     * Allowed values of `gate_tests`.
     */
    public const GATE_TESTS = ['locked', 'builder-written'];

    /**
     * Allowed values of a verdict's `use`.
     */
    public const USES = ['use', 'avoid', 'depends'];

    // Public Methods
    // =========================================================================

    /**
     * Check the whole profile.
     *
     * @throws ProfileException On the first invalid field.
     * @author michtio
     */
    public static function validate(mixed $profile): void
    {
        if (! $profile instanceof stdClass) {
            throw ProfileException::field(Profile::PATH, 'the file must hold a JSON object');
        }

        if (! property_exists($profile, 'version')) {
            throw ProfileException::field('version', 'is required and must be the integer 1');
        }

        if (self::integer($profile->version) !== 1) {
            throw ProfileException::field('version', 'must be the integer 1');
        }

        if (property_exists($profile, 'managed_by')) {
            self::object($profile->managed_by, 'managed_by');

            foreach (['tool', 'version'] as $key) {
                if (property_exists($profile->managed_by, $key) && ! is_string($profile->managed_by->{$key})) {
                    throw ProfileException::field('managed_by.'.$key, 'must be a string');
                }
            }
        }

        if (property_exists($profile, 'gate_tests') && ! in_array($profile->gate_tests, self::GATE_TESTS, true)) {
            throw ProfileException::field('gate_tests', 'must be one of '.implode(', ', self::GATE_TESTS));
        }

        if (property_exists($profile, 'builders')) {
            self::namedCommands($profile->builders, 'builders', true);
        }

        if (property_exists($profile, 'setup')) {
            self::object($profile->setup, 'setup');

            if (property_exists($profile->setup, 'steps')) {
                self::namedCommands($profile->setup->steps, 'setup.steps', false);
            }
        }

        if (property_exists($profile, 'verdicts')) {
            self::verdicts($profile->verdicts);
        }

        if (property_exists($profile, 'craft')) {
            self::craft($profile->craft);
        }

        if (property_exists($profile, 'laravel')) {
            self::laravel($profile->laravel);
        }
    }

    /**
     * The keys under `laravel` that are not one of the fifteen options (LARAVEL_DEFAULTS, OPTIONAL_DEFAULTS and SEPARATE_OPTIONS)
     * nor `pack_learnings` (PACK_LEARNINGS) nor `auto_update_asked` (the record that
     * laravel-project-setup asked about auto-update, written by
     * scripts/marketplace_autoupdate.py --record-asked), in file order.
     *
     * @return list<string>
     * @author michtio
     */
    public static function unknownLaravelKeys(stdClass $profile): array
    {
        if (! property_exists($profile, 'laravel') || ! $profile->laravel instanceof stdClass) {
            return [];
        }

        return array_values(array_filter(
            array_map('strval', array_keys(get_object_vars($profile->laravel))),
            static fn (string $key): bool => ! array_key_exists($key, self::LARAVEL_DEFAULTS)
                && ! array_key_exists($key, self::OPTIONAL_DEFAULTS)
                && ! array_key_exists($key, self::SEPARATE_OPTIONS)
                && $key !== 'pack_learnings'
                && $key !== 'auto_update_asked',
        ));
    }

    /**
     * A JSON integer as PHP int (a number with no fractional part counts, as in the
     * schema's dialect), or null for anything else, booleans included.
     *
     * @author michtio
     */
    public static function integer(mixed $value): ?int
    {
        if (is_int($value)) {
            return $value;
        }

        if (is_float($value) && is_finite($value) && floor($value) === $value && abs($value) < PHP_INT_MAX) {
            return (int) $value;
        }

        return null;
    }

    /**
     * Why a step name or command is refused for the hidden characters it holds, or
     * null when it holds none. Refused: every Unicode control, format, surrogate,
     * private-use or unassigned character (category C*: C0 and C1 controls, ESC,
     * a right-to-left override, a zero-width space) and every line or paragraph
     * separator (Zl, Zp), as scripts/builders_check.py refuses for builder
     * commands, since they could rewrite or reorder the plan on a terminal (a
     * carriage return or a cursor escape can hide a command behind a harmless
     * line). A command may hold tabs and newlines (a multi-line command is shown
     * as one block); a name may not. The reason never repeats the characters it
     * refuses. Proved by tests/Profile/StepHiddenCharactersTest.php.
     *
     * @author michtio
     */
    public static function controlCharacters(string $value, bool $command): ?string
    {
        $pattern = $command ? '/(?![\t\n])[\p{C}\p{Zl}\p{Zp}]/u' : '/[\p{C}\p{Zl}\p{Zp}]/u';
        $found = preg_match($pattern, $value);

        if ($found === 0) {
            return null;
        }

        if ($found === false) {
            return 'must be valid UTF-8 text';
        }

        return $command
            ? 'must not hold control, format or separator characters (a carriage return, an escape sequence, a right-to-left override, a zero-width space and the like); only tabs and newlines are allowed'
            : 'must not hold control, format or separator characters (a newline, a tab, an escape sequence, a right-to-left override, a zero-width space and the like)';
    }

    // Private Methods
    // =========================================================================

    /**
     * Require a JSON object.
     *
     * @phpstan-assert stdClass $value
     * @throws ProfileException When it is not one.
     * @author michtio
     */
    private static function object(mixed $value, string $field): void
    {
        if (! $value instanceof stdClass) {
            throw ProfileException::field($field, 'must be a JSON object');
        }
    }

    /**
     * Check a list of {name, command} objects (`builders`, `setup.steps`).
     *
     * @throws ProfileException On the first invalid item.
     * @author michtio
     */
    private static function namedCommands(mixed $value, string $field, bool $timeout): void
    {
        if (! is_array($value) || ! array_is_list($value)) {
            throw ProfileException::field($field, 'must be a list');
        }

        foreach ($value as $index => $item) {
            $path = $field.'.'.$index;
            self::object($item, $path);

            foreach (['name', 'command'] as $key) {
                if (! property_exists($item, $key)) {
                    throw ProfileException::field($path.'.'.$key, 'is required and must be a string');
                }

                if (! is_string($item->{$key})) {
                    throw ProfileException::field($path.'.'.$key, 'must be a string');
                }

                // Steps are printed in the plan and run by the setup; builders are read by agents.
                $reason = $timeout ? null : self::controlCharacters($item->{$key}, $key === 'command');

                if ($reason !== null) {
                    throw ProfileException::field($path.'.'.$key, $reason);
                }
            }

            // Builders only (the flag that allows a timeout): their name reaches a shell line.
            if ($timeout && preg_match(self::BUILDER_NAME, $item->name) !== 1) {
                throw ProfileException::field($path.'.name', 'must be 1 to 64 letters, digits, dots, underscores or hyphens');
            }

            if ($timeout && property_exists($item, 'timeout_minutes')) {
                $minutes = $item->timeout_minutes;

                if ((! is_int($minutes) && ! is_float($minutes)) || $minutes <= 0) {
                    throw ProfileException::field($path.'.timeout_minutes', 'must be a number above 0');
                }
            }
        }
    }

    /**
     * Check the verdict entries: package name => {use, reason, conditions?, checked?}.
     *
     * @throws ProfileException On the first invalid field.
     * @author michtio
     */
    private static function verdicts(mixed $verdicts): void
    {
        self::object($verdicts, 'verdicts');

        foreach (get_object_vars($verdicts) as $package => $verdict) {
            $path = 'verdicts.'.$package;
            self::object($verdict, $path);

            if (! property_exists($verdict, 'use') || ! in_array($verdict->use, self::USES, true)) {
                throw ProfileException::field($path.'.use', 'must be one of '.implode(', ', self::USES));
            }

            if (! property_exists($verdict, 'reason') || ! is_string($verdict->reason) || trim($verdict->reason) === '') {
                throw ProfileException::field($path.'.reason', 'is required and must be a non-empty string');
            }

            if (property_exists($verdict, 'conditions') && ! is_string($verdict->conditions)) {
                throw ProfileException::field($path.'.conditions', 'must be a string');
            }

            if (property_exists($verdict, 'checked') && ! self::isDate($verdict->checked)) {
                throw ProfileException::field($path.'.checked', 'must be a date written as YYYY-MM-DD');
            }
        }
    }

    /**
     * Check the `craft` section by the schema's rules.
     *
     * @throws ProfileException On the first invalid field.
     * @author michtio
     */
    private static function craft(mixed $craft): void
    {
        self::object($craft, 'craft');

        $sections = [
            'answers' => ['hosting' => 'string', 'passwordless' => 'boolean', 'dev_root' => 'string'],
            'choices' => ['chrome_devtools_mcp' => 'boolean', 'craft_mcp' => 'boolean'],
        ];

        foreach ($sections as $section => $keys) {
            if (! property_exists($craft, $section)) {
                continue;
            }

            self::object($craft->{$section}, 'craft.'.$section);

            foreach ($keys as $key => $type) {
                if (! property_exists($craft->{$section}, $key)) {
                    continue;
                }

                $value = $craft->{$section}->{$key};
                $valid = $type === 'string' ? is_string($value) : is_bool($value);

                if (! $valid) {
                    throw ProfileException::field('craft.'.$section.'.'.$key, $type === 'string' ? 'must be a string' : 'must be true or false');
                }
            }
        }
    }

    /**
     * Check the Laravel options; other keys are left alone.
     *
     * @throws ProfileException On the first invalid option.
     * @author michtio
     */
    private static function laravel(mixed $laravel): void
    {
        // PHP's json_encode writes an empty map as [], so a tool that writes the profile
        // with no Laravel options produces "laravel": []: read as no options set.
        if ($laravel === []) {
            return;
        }

        self::object($laravel, 'laravel');

        if (property_exists($laravel, 'runner') && ! in_array($laravel->runner, self::RUNNERS, true)) {
            throw ProfileException::field('laravel.runner', 'must be one of '.implode(', ', self::RUNNERS));
        }

        if (property_exists($laravel, 'house_style') && ! is_bool($laravel->house_style)) {
            throw ProfileException::field('laravel.house_style', 'must be true or false');
        }

        if (property_exists($laravel, 'phpstan_level')) {
            $level = self::integer($laravel->phpstan_level);

            if ($level === null || $level < 0 || $level > 10) {
                throw ProfileException::field('laravel.phpstan_level', 'must be an integer from 0 to 10');
            }
        }

        if (property_exists($laravel, 'monitoring') && ! in_array($laravel->monitoring, self::MONITORING, true)) {
            throw ProfileException::field('laravel.monitoring', 'must be one of '.implode(', ', self::MONITORING));
        }

        if (property_exists($laravel, 'ci') && ! is_bool($laravel->ci)) {
            throw ProfileException::field('laravel.ci', 'must be true or false');
        }

        if (property_exists($laravel, 'test_database') && ! in_array($laravel->test_database, self::TEST_DATABASES, true)) {
            throw ProfileException::field('laravel.test_database', 'must be one of '.implode(', ', self::TEST_DATABASES));
        }

        if (property_exists($laravel, 'php_matrix')) {
            self::phpMatrix($laravel->php_matrix);
        }

        if (property_exists($laravel, 'test_pins')) {
            self::testPins($laravel->test_pins);
        }

        if (property_exists($laravel, 'ci_services')) {
            self::ciServices($laravel->ci_services);
        }

        if (property_exists($laravel, 'branches')) {
            self::branches($laravel->branches);
        }

        if (property_exists($laravel, 'ci_extensions')) {
            self::ciExtensions($laravel->ci_extensions);
        }

        if (property_exists($laravel, 'ci_siblings')) {
            self::ciSiblings($laravel->ci_siblings);
        }

        if (property_exists($laravel, 'suite_budget')) {
            self::suiteBudget($laravel->suite_budget);
        }

        if (property_exists($laravel, 'setup_skip')) {
            self::setupSkip($laravel->setup_skip);
        }

        if (property_exists($laravel, 'ci_composer_auth') && ! is_bool($laravel->ci_composer_auth)) {
            throw ProfileException::field('laravel.ci_composer_auth', 'must be true or false');
        }

        if (property_exists($laravel, 'pack_learnings') && ! in_array($laravel->pack_learnings, self::PACK_LEARNINGS, true)) {
            throw ProfileException::field('laravel.pack_learnings', 'must be one of '.implode(', ', self::PACK_LEARNINGS));
        }

        if (property_exists($laravel, 'auto_update_asked') && ! is_bool($laravel->auto_update_asked)) {
            throw ProfileException::field('laravel.auto_update_asked', 'must be true or false');
        }
    }

    /**
     * Check `laravel.branches`: a non-empty list of unique branch names (BRANCH_NAME).
     * Proven by tests/Profile/WorkflowBranchesTest.php.
     *
     * @throws ProfileException On the first invalid value.
     * @author michtio
     */
    private static function branches(mixed $branches): void
    {
        if (! is_array($branches) || ! array_is_list($branches) || $branches === []) {
            throw ProfileException::field('laravel.branches', 'must be a non-empty list of branch names');
        }

        $seen = [];

        foreach ($branches as $index => $branch) {
            if (! is_string($branch) || preg_match(self::BRANCH_NAME, $branch) !== 1) {
                throw ProfileException::field('laravel.branches.'.$index, 'must be a branch name (letters, digits, ".", "_", "/" and "-"; no "..", "//", part starting with "." or "-" or ending in ".lock", trailing "/" or ".")');
            }

            if (in_array(strtolower($branch), self::FORBIDDEN_BRANCHES, true)) {
                throw ProfileException::field('laravel.branches.'.$index, 'must not be '.$branch.': list the long-lived environment branches (develop, staging, uat, production)');
            }

            if (in_array($branch, $seen, true)) {
                throw ProfileException::field('laravel.branches.'.$index, 'lists '.$branch.' twice');
            }

            $seen[] = $branch;
        }
    }

    /**
     * Check `laravel.ci_services`: a list of unique names from CI_SERVICES (an empty
     * list means none). Proven by tests/Profile/CiServicesValidationTest.php.
     *
     * @throws ProfileException On the first invalid value.
     * @author michtio
     */
    private static function ciServices(mixed $services): void
    {
        if (! is_array($services) || ! array_is_list($services)) {
            throw ProfileException::field('laravel.ci_services', 'must be a list of service names: '.implode(', ', self::CI_SERVICES));
        }

        $seen = [];

        foreach ($services as $index => $service) {
            if (! is_string($service) || ! in_array($service, self::CI_SERVICES, true)) {
                throw ProfileException::field('laravel.ci_services.'.$index, 'must be one of '.implode(', ', self::CI_SERVICES));
            }

            if (in_array($service, $seen, true)) {
                throw ProfileException::field('laravel.ci_services.'.$index, 'lists '.$service.' twice');
            }

            $seen[] = $service;
        }
    }

    /**
     * Check `laravel.ci_extensions`: a list of PHP extension names, unique ignoring case
     * (EXTENSION_NAME; an empty list means none, and the name `none` is refused because
     * setup-php reads `extensions: none` as disable-all-shared-extensions). Proven by tests/Profile/CiExtensionsValidationTest.php.
     *
     * @throws ProfileException On the first invalid value.
     * @author michtio
     */
    private static function ciExtensions(mixed $extensions): void
    {
        if (! is_array($extensions) || ! array_is_list($extensions)) {
            throw ProfileException::field('laravel.ci_extensions', 'must be a list of PHP extension names, such as ["redis", "gd"]');
        }

        $seen = [];

        foreach ($extensions as $index => $extension) {
            if (! is_string($extension) || preg_match(self::EXTENSION_NAME, $extension) !== 1 || strtolower($extension) === 'none' || in_array(strtolower($extension), self::YAML_KEYWORDS, true)) {
                throw ProfileException::field('laravel.ci_extensions.'.$index, 'must be a PHP extension name as setup-php takes it (letters, digits and _, optionally a suffix such as -1.9.3)');
            }

            if (in_array(strtolower($extension), $seen, true)) {
                throw ProfileException::field('laravel.ci_extensions.'.$index, 'lists '.$extension.' twice');
            }

            $seen[] = strtolower($extension);
        }
    }

    /**
     * Check `laravel.ci_siblings`: a list of objects, each with `repository`
     * (SIBLING_REPOSITORY) and `path` (SIBLING_PATH), an optional `ref` (BRANCH_NAME, a
     * branch or tag) and an optional `token_secret` (SECRET_NAME, not `GITHUB_`), no other
     * field, and no path twice (compared ignoring case). Proven by
     * tests/Profile/CiSiblingsValidationTest.php.
     *
     * @throws ProfileException On the first invalid value.
     * @author michtio
     */
    private static function ciSiblings(mixed $siblings): void
    {
        if (! is_array($siblings) || ! array_is_list($siblings)) {
            throw ProfileException::field('laravel.ci_siblings', 'must be a list of sibling repositories, such as [{"repository": "owner/name", "path": "../name"}]');
        }

        $seen = [];

        foreach ($siblings as $index => $sibling) {
            $at = 'laravel.ci_siblings.'.$index;

            if (! $sibling instanceof stdClass) {
                throw ProfileException::field($at, 'must be an object with repository and path, and optionally ref and token_secret');
            }

            foreach (array_keys(get_object_vars($sibling)) as $field) {
                if (! in_array((string) $field, self::SIBLING_FIELDS, true)) {
                    throw ProfileException::field($at, 'has the unknown field '.$field.'; the fields are '.implode(', ', self::SIBLING_FIELDS));
                }
            }

            foreach (['repository', 'path'] as $field) {
                if (! property_exists($sibling, $field)) {
                    throw ProfileException::field($at, 'lacks the field '.$field);
                }
            }

            if (! is_string($sibling->repository) || preg_match(self::SIBLING_REPOSITORY, $sibling->repository) !== 1) {
                throw ProfileException::field($at.'.repository', 'must be a GitHub repository written as owner/name');
            }

            if (! is_string($sibling->path) || preg_match(self::SIBLING_PATH, $sibling->path) !== 1) {
                throw ProfileException::field($at.'.path', 'must be ../<dir>, one directory next to the checkout (letters, digits, ".", "_" and "-")');
            }

            if (property_exists($sibling, 'ref') && (! is_string($sibling->ref) || preg_match(self::BRANCH_NAME, $sibling->ref) !== 1)) {
                throw ProfileException::field($at.'.ref', 'must be a branch or tag name (letters, digits, ".", "_", "/" and "-"; no "..", part starting with "." or "-", trailing "/" or ".")');
            }

            if (property_exists($sibling, 'token_secret') && (! is_string($sibling->token_secret) || preg_match(self::SECRET_NAME, $sibling->token_secret) !== 1 || stripos($sibling->token_secret, 'GITHUB_') === 0)) {
                throw ProfileException::field($at.'.token_secret', 'must be the name of a repository secret (letters, digits and _, not starting with a digit or GITHUB_)');
            }

            $path = strtolower($sibling->path);

            if (in_array($path, $seen, true)) {
                throw ProfileException::field($at, 'lists the path '.$sibling->path.' twice');
            }

            $seen[] = $path;
        }
    }

    /**
     * Check `laravel.suite_budget`: an object with `tests` and `seconds`, each a positive
     * integer (integer()); a field left out keeps its default (SUITE_BUDGET). Proven by
     * tests/Profile/SuiteBudgetTest.php.
     *
     * @throws ProfileException On the first invalid value.
     * @author michtio
     */
    private static function suiteBudget(mixed $budget): void
    {
        if (! $budget instanceof stdClass) {
            throw ProfileException::field('laravel.suite_budget', 'must be an object such as {"tests": 1000, "seconds": 300}');
        }

        foreach (get_object_vars($budget) as $field => $value) {
            if (! array_key_exists((string) $field, self::SUITE_BUDGET)) {
                throw ProfileException::field('laravel.suite_budget', 'has the unknown field '.$field.'; the fields are tests and seconds');
            }

            $count = self::integer($value);

            if ($count === null || $count < 1) {
                throw ProfileException::field('laravel.suite_budget.'.$field, 'must be a positive integer');
            }
        }
    }

    /**
     * Check `laravel.setup_skip`: a list of paths relative to the project root, with
     * forward slashes, each one file (no leading `/` or `./`, no `.` or `..` part, no
     * empty part, no backslash, no control or format character), none twice and never
     * the setup's own record (SetupState::PATH). Proven by tests/Profile/SetupSkipValidationTest.php.
     *
     * @throws ProfileException On the first invalid value.
     * @author michtio
     */
    private static function setupSkip(mixed $paths): void
    {
        if (! is_array($paths) || ! array_is_list($paths)) {
            throw ProfileException::field('laravel.setup_skip', 'must be a list of paths relative to the project root, such as [".ddev/config.claude-skills.yaml"]');
        }

        $seen = [];

        foreach ($paths as $index => $path) {
            $at = 'laravel.setup_skip.'.$index;

            if (! is_string($path) || $path === '' || str_contains($path, '\\') || self::controlCharacters($path, false) !== null) {
                throw ProfileException::field($at, 'must be a path relative to the project root, with forward slashes');
            }

            $parts = explode('/', $path);

            if (in_array('', $parts, true) || in_array('.', $parts, true) || in_array('..', $parts, true)) {
                throw ProfileException::field($at, 'must be a path relative to the project root, with no leading or doubled "/" and no "." or ".." part');
            }

            if ($path === SetupState::PATH) {
                throw ProfileException::field($at, 'names '.SetupState::PATH.', the record of what the setup wrote, which the setup always keeps');
            }

            if (in_array($path, $seen, true)) {
                throw ProfileException::field($at, 'lists '.$path.' twice');
            }

            $seen[] = $path;
        }
    }

    /**
     * Check `laravel.php_matrix`: `auto`, or a non-empty list of unique X.Y strings.
     *
     * @throws ProfileException On the first invalid value.
     * @author michtio
     */
    private static function phpMatrix(mixed $matrix): void
    {
        if ($matrix === 'auto') {
            return;
        }

        if (! is_array($matrix) || ! array_is_list($matrix) || $matrix === []) {
            throw ProfileException::field('laravel.php_matrix', 'must be auto or a non-empty list of PHP versions written as "X.Y" strings');
        }

        $seen = [];

        foreach ($matrix as $index => $version) {
            if (! is_string($version) || preg_match('/^\d+\.\d+$/D', $version) !== 1) {
                throw ProfileException::field('laravel.php_matrix.'.$index, 'must be a PHP version written as an "X.Y" string, such as "8.4"');
            }

            if (in_array($version, $seen, true)) {
                throw ProfileException::field('laravel.php_matrix.'.$index, 'lists '.$version.' twice');
            }

            $seen[] = $version;
        }
    }

    /**
     * Check `laravel.test_pins`: an object of allowed pin names, each a plain value
     * (letters, digits, `_`, `.`, `-`) or `env`.
     *
     * @throws ProfileException On the first invalid entry.
     * @author michtio
     */
    private static function testPins(mixed $pins): void
    {
        self::object($pins, 'laravel.test_pins');

        foreach (get_object_vars($pins) as $name => $value) {
            $path = 'laravel.test_pins.'.$name;

            if (! in_array((string) $name, self::PIN_NAMES, true)) {
                throw ProfileException::field($path, 'cannot be named; only '.implode(', ', self::PIN_NAMES).' can (the database, APP_ENV and live-flag pins stay forced)');
            }

            if (! is_string($value) || preg_match('/^[A-Za-z0-9_.-]+$/D', $value) !== 1) {
                throw ProfileException::field($path, 'must be `env` or a value of letters, digits, _, . and -');
            }
        }
    }

    /**
     * Whether a value is a real calendar date written as YYYY-MM-DD.
     *
     * @author michtio
     */
    private static function isDate(mixed $value): bool
    {
        if (! is_string($value) || preg_match('/^(\d{4})-(\d{2})-(\d{2})$/D', $value, $m) !== 1) {
            return false;
        }

        return checkdate((int) $m[2], (int) $m[3], (int) $m[1]);
    }
}
