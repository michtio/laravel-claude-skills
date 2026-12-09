<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Tests\Support;

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;
use PHPUnit\Framework\Assert;
use Symfony\Component\Yaml\Yaml;

/**
 * Reads the setup-owned CI workflow for the `laravel.ci_siblings` gate files: its steps, the clone step of a
 * sibling and the text a step carries. Shared by tests/Profile/CiSiblings*Test.php.
 *
 * A step's "text" is its `run` script followed by its `env` values, so a rule reads the same whether the
 * builder keeps the ref and the path in the script or hands them to it through the step's env.
 */
final class CiSiblingsWorkflow
{
    /**
     * The steps of the workflow's first job, as parsed YAML maps.
     *
     * @return list<array<string, mixed>>
     */
    public static function steps(string $dir): array
    {
        $workflow = Yaml::parse((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW));
        $steps = array_values($workflow['jobs'])[0]['steps'];

        return array_values(array_filter($steps, 'is_array'));
    }

    /**
     * The whole workflow file as text.
     */
    public static function raw(string $dir): string
    {
        return (string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW);
    }

    /**
     * The job-level `env` values of the workflow's first job, as one text.
     */
    public static function jobEnvText(string $dir): string
    {
        $workflow = Yaml::parse((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW));
        $env = array_values($workflow['jobs'])[0]['env'] ?? [];

        return is_array($env) ? implode("\n", array_map(static fn (mixed $value): string => (string) $value, $env)) : '';
    }

    /**
     * The `run` script of a step ('' when it has none).
     *
     * @param array<string, mixed> $step
     */
    public static function run(array $step): string
    {
        return is_string($step['run'] ?? null) ? $step['run'] : '';
    }

    /**
     * The `env` values of a step, one per line ('' when it has none).
     *
     * @param array<string, mixed> $step
     */
    public static function envText(array $step): string
    {
        $env = $step['env'] ?? [];

        return is_array($env) ? implode("\n", array_map(static fn (mixed $value): string => (string) $value, $env)) : '';
    }

    /**
     * The run script and the env values of a step.
     *
     * @param array<string, mixed> $step
     */
    public static function text(array $step): string
    {
        return self::run($step)."\n".self::envText($step);
    }

    /**
     * The index of the first step whose `run` script holds $needle; the test fails with a message naming the
     * needle when no step does.
     *
     * @param list<array<string, mixed>> $steps
     */
    public static function indexOfRun(array $steps, string $needle): int
    {
        foreach ($steps as $index => $step) {
            if (str_contains(self::run($step), $needle)) {
                return $index;
            }
        }

        Assert::fail('no step of the workflow runs a script that holds '.$needle);
    }

    /**
     * Whether some step's `run` script holds $needle.
     *
     * @param list<array<string, mixed>> $steps
     */
    public static function hasRun(array $steps, string $needle): bool
    {
        foreach ($steps as $step) {
            if (str_contains(self::run($step), $needle)) {
                return true;
            }
        }

        return false;
    }

    /**
     * The index of the step that installs Composer dependencies; the test fails when the workflow has none.
     *
     * @param list<array<string, mixed>> $steps
     */
    public static function installIndex(array $steps): int
    {
        foreach ($steps as $index => $step) {
            if (preg_match('/\bcomposer install\b/', self::run($step)) === 1) {
                return $index;
            }
        }

        Assert::fail('the workflow has no composer install step');
    }

    /**
     * The index of the checkout step; the test fails when the workflow has none.
     *
     * @param list<array<string, mixed>> $steps
     */
    public static function checkoutIndex(array $steps): int
    {
        foreach ($steps as $index => $step) {
            if (str_starts_with((string) ($step['uses'] ?? ''), 'actions/checkout@')) {
                return $index;
            }
        }

        Assert::fail('the workflow has no checkout step');
    }

    /**
     * Whether a script tests that a path exists before it clones (`[ -d ... ] ||`, `if [ ! -e ... ]`,
     * `test -d ...`): the clone is skipped when the path is already there.
     */
    public static function testsExistence(string $text): bool
    {
        return preg_match('/\[\[?\s+!?\s*-[de]\s|\btest\s+!?\s*-[de]\s/', $text) === 1;
    }
}
