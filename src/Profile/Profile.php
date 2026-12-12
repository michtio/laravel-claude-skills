<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Profile;

use JsonException;
use stdClass;

/**
 * The project profile, `.ai/skills-profile.json`: optional, committed, written by
 * people or by a team tool, and only read here (the setup writes one key of it,
 * `laravel.pack_learnings`, through PackLearnings when `--pack-learnings` is given).
 *
 * It uses the schema shared with the Craft pack (`schema/skills-profile.schema.json`).
 * The setup reads `setup.steps`, `verdicts` and the Laravel options under `laravel`;
 * `gate_tests` and `builders` are read by the agents and only validated here.
 * Unknown keys are kept and ignored. With no file, every option has its documented
 * default (ProfileValidator::LARAVEL_DEFAULTS); profile values win over defaults.
 *
 * @author michtio
 */
final class Profile
{
    // Constants
    // =========================================================================

    /**
     * Path of the profile, relative to the project root.
     */
    public const PATH = '.ai/skills-profile.json';

    // Public Methods
    // =========================================================================

    /**
     * Hold a validated profile.
     *
     * @param bool $exists Whether the file exists.
     * @param array<string, mixed> $laravel The five options, profile values over defaults, then the optional ones the profile sets.
     * @param list<array{name: string, command: string}> $steps The extra setup steps, in order.
     * @param array<string, array<string, mixed>> $verdicts The profile's own verdicts, as written.
     * @param list<string> $unknownLaravelKeys Keys under `laravel` that are not options.
     * @param list<string> $explicit The options the profile sets itself.
     * @param list<string>|null $defaultBranches The `branches` default for this project, when the setup computed one.
     * @param list<string> $ciExtensions The PHP extensions of `laravel.ci_extensions`, in profile order.
     * @param string|null $packLearnings The validated `laravel.pack_learnings` (`report` or `off`), null when the profile sets none.
     * @param list<array{repository: string, path: string, ref: string|null, token_secret: string|null}> $ciSiblings The sibling repositories of `laravel.ci_siblings`, in profile order.
     * @param array{tests: int, seconds: int} $suiteBudget The `laravel.suite_budget`, profile values over ProfileValidator::SUITE_BUDGET.
     * @param list<string> $setupSkip The paths of `laravel.setup_skip`, in profile order.
     * @author michtio
     */
    private function __construct(
        private readonly bool $exists,
        private readonly array $laravel,
        private readonly array $steps,
        private readonly array $verdicts,
        private readonly array $unknownLaravelKeys,
        private readonly array $explicit = [],
        private readonly ?array $defaultBranches = null,
        private readonly array $ciExtensions = [],
        private readonly ?string $packLearnings = null,
        private readonly array $ciSiblings = [],
        private readonly array $suiteBudget = ProfileValidator::SUITE_BUDGET,
        private readonly array $setupSkip = [],
    ) {
    }

    /**
     * Load and validate the profile of the project at the given root.
     *
     * @throws ProfileException When the file exists but is not a valid profile.
     * @author michtio
     */
    public static function load(string $root): self
    {
        $file = rtrim($root, '/\\').'/'.self::PATH;

        if (! file_exists($file) && ! is_link($file)) {
            return new self(false, ProfileValidator::LARAVEL_DEFAULTS, [], [], []);
        }

        $content = is_file($file) && is_readable($file) ? file_get_contents($file) : false;

        if ($content === false) {
            throw ProfileException::field(self::PATH, 'the file cannot be read');
        }

        if (trim($content) === '') {
            throw ProfileException::field(self::PATH, 'the file is empty; it must hold a JSON object');
        }

        try {
            $decoded = json_decode($content, false, 512, JSON_THROW_ON_ERROR);
        } catch (JsonException $exception) {
            throw ProfileException::field(self::PATH, 'not valid JSON ('.$exception->getMessage().')');
        }

        ProfileValidator::validate($decoded);
        /** @var stdClass $decoded */

        return new self(
            true,
            self::options($decoded),
            self::readSteps($decoded),
            self::readVerdicts($decoded),
            ProfileValidator::unknownLaravelKeys($decoded),
            self::explicitOptions($decoded),
            null,
            self::readCiExtensions($decoded),
            self::readPackLearnings($decoded),
            self::readCiSiblings($decoded),
            self::readSuiteBudget($decoded),
            self::readSetupSkip($decoded),
        );
    }

    /**
     * This profile with the project's own `branches` default (ReleaseLine::defaultBranches()),
     * which effective() and branches() use when the profile sets no `laravel.branches`.
     *
     * @param list<string> $branches
     * @author michtio
     */
    public function withDefaultBranches(array $branches): self
    {
        return new self($this->exists, $this->laravel, $this->steps, $this->verdicts, $this->unknownLaravelKeys, $this->explicit, $branches, $this->ciExtensions, $this->packLearnings, $this->ciSiblings, $this->suiteBudget, $this->setupSkip);
    }

    /**
     * Whether the project has a profile file.
     *
     * @author michtio
     */
    public function exists(): bool
    {
        return $this->exists;
    }

    /**
     * The Laravel options: runner, house_style, phpstan_level, monitoring, ci;
     * profile values merged over the defaults, in that order. The optional options
     * (test_database, php_matrix, test_pins, ci_services, branches, ci_composer_auth) follow, in that order, only when the
     * profile sets them. Contract API (tests/Profile/CONTRACT.md), proven by
     * tests/Profile/ProfileVerdictsTest.php and tests/Profile/ProfileLevelTest.php.
     *
     * @api
     * @return array<string, mixed>
     * @author michtio
     */
    public function laravel(): array
    {
        return $this->laravel;
    }

    /**
     * Every Laravel option with its effective value: laravel() plus the defaults of
     * the optional options the profile leaves out (the `branches` default the setup computed
     * for the project, when set), always in the canonical order
     * (the five of LARAVEL_DEFAULTS, then test_database, php_matrix, test_pins, ci_services, branches, ci_composer_auth).
     *
     * @return array<string, mixed>
     * @author michtio
     */
    public function effective(): array
    {
        $options = [];

        foreach ([...ProfileValidator::LARAVEL_DEFAULTS, ...ProfileValidator::OPTIONAL_DEFAULTS] as $key => $default) {
            if ($key === 'branches' && $this->defaultBranches !== null) {
                $default = $this->defaultBranches;
            }

            $options[$key] = array_key_exists($key, $this->laravel) ? $this->laravel[$key] : $default;
        }

        return $options;
    }

    /**
     * Whether the profile sets this Laravel option itself (rather than leaving the default).
     *
     * @author michtio
     */
    public function sets(string $option): bool
    {
        return in_array($option, $this->explicit, true);
    }

    /**
     * The extra setup steps, in profile order.
     *
     * @return list<array{name: string, command: string}>
     * @author michtio
     */
    public function steps(): array
    {
        return $this->steps;
    }

    /**
     * The profile's own verdicts, as written; empty when it has none.
     *
     * @return array<string, array<string, mixed>>
     * @author michtio
     */
    public function verdicts(): array
    {
        return $this->verdicts;
    }

    /**
     * The extra service containers of `laravel.ci_services` (effective(), empty by
     * default), in profile order. Proven by tests/Profile/CiServicesTest.php.
     *
     * @return list<string>
     * @author michtio
     */
    public function ciServices(): array
    {
        $services = $this->effective()['ci_services'];

        return is_array($services) ? array_values(array_map('strval', $services)) : [];
    }

    /**
     * The PHP extensions of `laravel.ci_extensions` (ProfileValidator::SEPARATE_OPTIONS,
     * empty by default), in profile order: the CI workflow's `setup-php` step installs
     * them. Read beside effective(), whose key list is a contract. Proven by
     * tests/Profile/CiExtensionsTest.php.
     *
     * @return list<string>
     * @author michtio
     */
    public function ciExtensions(): array
    {
        return $this->ciExtensions;
    }

    /**
     * The sibling repositories of `laravel.ci_siblings` (ProfileValidator::SEPARATE_OPTIONS,
     * empty by default), in profile order: the CI workflow clones each to its path before
     * `composer install`. A field the entry leaves out is null. Proven by
     * tests/Profile/CiSiblingsWorkflowTest.php.
     *
     * @return list<array{repository: string, path: string, ref: string|null, token_secret: string|null}>
     * @author michtio
     */
    public function ciSiblings(): array
    {
        return $this->ciSiblings;
    }

    /**
     * The `laravel.suite_budget` (ProfileValidator::SEPARATE_OPTIONS): the tests and seconds
     * of the full suite past which the gated-build docs call for a consolidation-and-speed
     * slice, each the profile's value or its default. Read by the agents; the setup prints it.
     * Proven by tests/Profile/SuiteBudgetTest.php.
     *
     * @return array{tests: int, seconds: int}
     * @author michtio
     */
    public function suiteBudget(): array
    {
        return $this->suiteBudget;
    }

    /**
     * The paths of `laravel.setup_skip` (ProfileValidator::SEPARATE_OPTIONS, empty by
     * default): files the setup never writes, plans or records, so the project owns them
     * from the start. Read beside effective(), whose key list is a contract. Proven by
     * tests/Profile/SetupSkipPathsTest.php.
     *
     * @return list<string>
     * @author michtio
     */
    public function setupSkip(): array
    {
        return $this->setupSkip;
    }

    /**
     * The branches the CI workflow runs on when pushed: `laravel.branches` in profile
     * order, else the project's default (withDefaultBranches()), else ProfileValidator::BRANCHES
     * (effective()). Proven by tests/Profile/WorkflowBranchesTest.php and tests/Profile/PackageReleaseLinesTest.php.
     *
     * @return list<string>
     * @author michtio
     */
    public function branches(): array
    {
        $branches = $this->effective()['branches'];

        return is_array($branches) && $branches !== [] ? array_values(array_map('strval', $branches)) : ProfileValidator::BRANCHES;
    }

    /**
     * The profile's `laravel.pack_learnings`, `report` or `off`, or null when it sets none.
     * Read from the file only: it has no default and is no option of laravel() or effective().
     * Proven by tests/Profile/PackLearningsSetupTest.php.
     *
     * @author michtio
     */
    public function packLearnings(): ?string
    {
        return $this->packLearnings;
    }

    /**
     * Keys under `laravel` that are not options (kept and ignored).
     *
     * @return list<string>
     * @author michtio
     */
    public function unknownLaravelKeys(): array
    {
        return $this->unknownLaravelKeys;
    }

    // Private Methods
    // =========================================================================

    /**
     * The options: defaults, with each option the profile sets in its place.
     *
     * @return array<string, mixed>
     * @author michtio
     */
    private static function options(stdClass $profile): array
    {
        $options = ProfileValidator::LARAVEL_DEFAULTS;

        if (! property_exists($profile, 'laravel') || ! $profile->laravel instanceof stdClass) {
            return $options;
        }

        foreach (array_keys($options) as $key) {
            if (property_exists($profile->laravel, $key)) {
                $value = $profile->laravel->{$key};
                $options[$key] = $key === 'phpstan_level' ? ProfileValidator::integer($value) : $value;
            }
        }

        foreach (array_keys(ProfileValidator::OPTIONAL_DEFAULTS) as $key) {
            if (property_exists($profile->laravel, $key)) {
                $value = $profile->laravel->{$key};
                $options[$key] = $value instanceof stdClass ? array_map('strval', get_object_vars($value)) : $value;
            }
        }

        return $options;
    }

    /**
     * The Laravel options the profile sets itself.
     *
     * @return list<string>
     * @author michtio
     */
    private static function explicitOptions(stdClass $profile): array
    {
        if (! property_exists($profile, 'laravel') || ! $profile->laravel instanceof stdClass) {
            return [];
        }

        return array_values(array_filter(
            [...array_keys(ProfileValidator::LARAVEL_DEFAULTS), ...array_keys(ProfileValidator::OPTIONAL_DEFAULTS), ...array_keys(ProfileValidator::SEPARATE_OPTIONS)],
            static fn (string $key): bool => property_exists($profile->laravel, $key),
        ));
    }

    /**
     * The validated `laravel.ci_extensions` list, or none when the profile does not set it.
     *
     * @return list<string>
     * @author michtio
     */
    private static function readCiExtensions(stdClass $profile): array
    {
        if (! property_exists($profile, 'laravel') || ! $profile->laravel instanceof stdClass || ! is_array($profile->laravel->ci_extensions ?? null)) {
            return [];
        }

        return array_values(array_map('strval', $profile->laravel->ci_extensions));
    }

    /**
     * The validated `laravel.ci_siblings` list, or none when the profile does not set it.
     *
     * @return list<array{repository: string, path: string, ref: string|null, token_secret: string|null}>
     * @author michtio
     */
    private static function readCiSiblings(stdClass $profile): array
    {
        if (! property_exists($profile, 'laravel') || ! $profile->laravel instanceof stdClass || ! is_array($profile->laravel->ci_siblings ?? null)) {
            return [];
        }

        $siblings = [];

        foreach ($profile->laravel->ci_siblings as $sibling) {
            if (! $sibling instanceof stdClass) {
                continue;
            }

            $siblings[] = [
                'repository' => (string) $sibling->repository,
                'path' => (string) $sibling->path,
                'ref' => isset($sibling->ref) ? (string) $sibling->ref : null,
                'token_secret' => isset($sibling->token_secret) ? (string) $sibling->token_secret : null,
            ];
        }

        return $siblings;
    }

    /**
     * The validated `laravel.setup_skip` list, or none when the profile does not set it.
     *
     * @return list<string>
     * @author michtio
     */
    private static function readSetupSkip(stdClass $profile): array
    {
        if (! property_exists($profile, 'laravel') || ! $profile->laravel instanceof stdClass || ! is_array($profile->laravel->setup_skip ?? null)) {
            return [];
        }

        return array_values(array_map('strval', $profile->laravel->setup_skip));
    }

    /**
     * The validated `laravel.suite_budget`, each field the profile leaves out at its default.
     *
     * @return array{tests: int, seconds: int}
     * @author michtio
     */
    private static function readSuiteBudget(stdClass $profile): array
    {
        $budget = ProfileValidator::SUITE_BUDGET;

        if (! property_exists($profile, 'laravel') || ! $profile->laravel instanceof stdClass || ! ($profile->laravel->suite_budget ?? null) instanceof stdClass) {
            return $budget;
        }

        foreach (array_keys($budget) as $field) {
            $count = ProfileValidator::integer($profile->laravel->suite_budget->{$field} ?? null);

            if ($count !== null) {
                $budget[$field] = $count;
            }
        }

        return $budget;
    }

    /**
     * The validated `laravel.pack_learnings`, or null when the profile does not set it.
     *
     * @author michtio
     */
    private static function readPackLearnings(stdClass $profile): ?string
    {
        if (! property_exists($profile, 'laravel') || ! $profile->laravel instanceof stdClass || ! is_string($profile->laravel->pack_learnings ?? null)) {
            return null;
        }

        return $profile->laravel->pack_learnings;
    }

    /**
     * The extra steps as name/command pairs.
     *
     * @return list<array{name: string, command: string}>
     * @author michtio
     */
    private static function readSteps(stdClass $profile): array
    {
        $steps = [];

        if (property_exists($profile, 'setup') && $profile->setup instanceof stdClass && is_array($profile->setup->steps ?? null)) {
            foreach ($profile->setup->steps as $step) {
                $steps[] = ['name' => (string) $step->name, 'command' => (string) $step->command];
            }
        }

        return $steps;
    }

    /**
     * The verdicts as arrays.
     *
     * @return array<string, array<string, mixed>>
     * @author michtio
     */
    private static function readVerdicts(stdClass $profile): array
    {
        if (! property_exists($profile, 'verdicts') || ! $profile->verdicts instanceof stdClass) {
            return [];
        }

        $verdicts = [];

        foreach (get_object_vars($profile->verdicts) as $package => $verdict) {
            $verdicts[(string) $package] = (array) json_decode((string) json_encode($verdict), true);
        }

        return $verdicts;
    }
}
