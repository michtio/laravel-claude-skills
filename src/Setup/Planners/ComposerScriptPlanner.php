<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Setup\Planners;

use Michtio\LaravelClaudeSkills\Setup\JsonFile;
use Michtio\LaravelClaudeSkills\Setup\PlannedFile;
use Michtio\LaravelClaudeSkills\Setup\Project;
use Michtio\LaravelClaudeSkills\Setup\SetupException;
use stdClass;

/**
 * Sets composer.json `scripts.test` to the one gate command: `composer test` runs
 * the same steps locally and in CI.
 *
 * Steps: for an app first `@php artisan config:clear --ansi` (a cached config
 * would override the forced test pins); then, each only when its package is
 * required, `pint --test` (laravel/pint),
 * `phpstan analyse --no-progress` (phpstan/phpstan or larastan/larastan), `pest`
 * (pestphp/pest; otherwise `@php artisan test` for an app or
 * `@php vendor/bin/testbench package:test` for a package), `npm run test` for a project
 * with a front end that has tests to run (Project::runsFrontEndTests(), R92; plain on
 * every runner, since the gate command already runs inside it), and always last
 * `bash .githooks/gitleaks-check`.
 *
 * Merged, never replaced (R9, R86): an existing `scripts.test` (a list, or one
 * command) keeps every step in its order, and each missing setup step is added after
 * the setup steps already there (merge()); a script that already holds every setup
 * step, in any order and with steps of its own anywhere, is left as it is. Every other
 * key, and the order of keys, is kept. Adding replaces nothing, so the file is never
 * edited by hand and `--yes` applies the merge. A `scripts.test` that is neither a
 * command nor a list of commands is refused.
 *
 * @author michtio
 */
final class ComposerScriptPlanner implements Planner
{
    // Constants
    // =========================================================================

    /**
     * Path of the Composer manifest.
     */
    public const PATH = 'composer.json';

    /**
     * The front-end gate step, plain `npm run test` on every runner.
     */
    public const NPM_TEST = 'npm run test';

    // Public Methods
    // =========================================================================

    /**
     * Plan composer.json with the gate script.
     *
     * @throws SetupException When composer.json is not a JSON object, or its scripts.test is neither a command nor a list of commands.
     * @author michtio
     */
    public function plan(Project $project): PlannedFile
    {
        $current = PlannedFile::read($project->root, self::PATH);

        if ($current === null) {
            return new PlannedFile(self::PATH, null, null, null, null);
        }

        $composer = JsonFile::decode(self::PATH, $current);
        $steps = $this->steps($project);
        $scripts = $composer->scripts ?? null;
        $existing = $scripts instanceof stdClass && property_exists($scripts, 'test') ? self::ownSteps($scripts->test) : null;
        $merged = self::merge($existing ?? [], $steps);

        if ($existing === $merged) {
            $desired = $current;
        } else {
            if (! $scripts instanceof stdClass) {
                $scripts = new stdClass();
            }

            $scripts->test = $merged;
            $composer->scripts = $scripts;
            $desired = JsonFile::encode($composer, $current);
        }

        return new PlannedFile(
            self::PATH,
            $current,
            $desired,
            $existing === null ? null : JsonFile::fingerprint($existing),
            JsonFile::fingerprint($merged),
            merged: true,
        );
    }

    /**
     * The project's steps merged with the setup's: every project step in its order,
     * and each missing setup step inserted right after the last setup step found
     * before it (first when none is), so `config:clear` stays first and the secret
     * scan follows the test runner. A step counts as present by its tool (tool()):
     * `vendor/bin/pest --parallel` is the `pest` step; an npm step counts by its
     * script, so `npm test -- --coverage` is the `npm run test` step and `npm run lint`
     * is not (identity()).
     *
     * @param list<string> $own
     * @param list<string> $steps
     * @return list<string>
     * @author michtio
     */
    public static function merge(array $own, array $steps): array
    {
        $merged = $own;
        $after = -1;

        foreach ($steps as $step) {
            $at = array_search(self::identity($step), array_map(self::identity(...), $merged), true);

            if ($at === false) {
                array_splice($merged, $after + 1, 0, [$step]);
                $at = $after + 1;
            }

            $after = max($after, (int) $at);
        }

        return $merged;
    }

    /**
     * The tool a step runs, its flags ignored: the command after `@php`, `php` and
     * `composer`, with a `vendor/bin/` prefix dropped, plus the subcommand of a tool
     * that has one (`artisan test`, `testbench package:test`, `phpstan analyse`, and the
     * script `bash` or `sh` runs). `pest --parallel`, `vendor/bin/pest` and `@php vendor/bin/pest`
     * all read `pest`.
     *
     * @author michtio
     */
    public static function tool(string $step): string
    {
        $words = preg_split('/\s+/', trim($step), -1, PREG_SPLIT_NO_EMPTY) ?: [];

        while ($words !== [] && in_array($words[0], ['@php', 'php', '@composer', 'composer'], true)) {
            array_shift($words);
        }

        if ($words === []) {
            return trim($step);
        }

        $command = (string) preg_replace('#^(?:\./)?(?:vendor/bin/|bin/)#', '', array_shift($words));
        $arguments = array_values(array_filter($words, static fn (string $word): bool => ! str_starts_with($word, '-')));

        return in_array($command, ['artisan', 'testbench', 'phpstan', 'bash', 'sh'], true) && $arguments !== []
            ? $command.' '.$arguments[0]
            : $command;
    }

    /**
     * What makes two steps the same step: the tool (tool()), except for npm, where
     * every script is its own step. Flags before the script name are skipped, and the
     * aliases count: `npm run test`, `npm test`, `npm t`, `npm tst`, `npm run-script test`,
     * `npm run --silent test` and `npm run test --silent` all read `npm run test`, and
     * `npm run lint` and `npm run test:unit` read their own.
     *
     * @author michtio
     */
    public static function identity(string $step): string
    {
        $words = preg_split('/\s+/', trim($step), -1, PREG_SPLIT_NO_EMPTY) ?: [];

        if (($words[0] ?? null) === 'npm') {
            $words = array_slice($words, 1);
            $dashes = array_search('--', $words, true);
            $words = array_values(array_filter(
                $dashes === false ? $words : array_slice($words, 0, $dashes),
                static fn (string $word): bool => ! str_starts_with($word, '-'),
            ));

            if (in_array($words[0] ?? null, ['test', 't', 'tst'], true)) {
                return 'npm run test';
            }

            if (in_array($words[0] ?? null, ['run', 'run-script'], true) && isset($words[1])) {
                return 'npm run '.$words[1];
            }
        }

        return self::tool($step);
    }

    /**
     * The gate steps for the project, in order.
     *
     * @return list<string>
     * @author michtio
     */
    public function steps(Project $project): array
    {
        // A cached config would make PHPUnit's forced pins useless, so an app clears it first.
        $steps = $project->isPackage() ? [] : ['@php artisan config:clear --ansi'];

        if ($project->requires('laravel/pint')) {
            $steps[] = 'pint --test';
        }

        if ($project->requires('phpstan/phpstan') || $project->requires('larastan/larastan')) {
            $steps[] = 'phpstan analyse --no-progress';
        }

        if ($project->requires('pestphp/pest')) {
            $steps[] = 'pest';
        } else {
            $steps[] = $project->isPackage() ? '@php vendor/bin/testbench package:test' : '@php artisan test';
        }

        // The gate command already runs inside the runner, so the step carries no `ddev` prefix on any runner.
        if ($project->runsFrontEndTests()) {
            $steps[] = self::NPM_TEST;
        }

        $steps[] = 'bash .githooks/gitleaks-check';

        return $steps;
    }

    // Private Methods
    // =========================================================================

    /**
     * The project's `scripts.test` as a list of steps: one command becomes a list of one.
     *
     * @return list<string>
     * @throws SetupException When the value is neither a command nor a list of commands.
     * @author michtio
     */
    private static function ownSteps(mixed $value): array
    {
        if (is_string($value)) {
            return [$value];
        }

        $steps = JsonFile::toArray($value);

        if (! is_array($steps) || ! array_is_list($steps) || array_filter($steps, 'is_string') !== $steps) {
            throw new SetupException(self::PATH.' scripts.test is neither a command nor a list of commands. Fix it by hand and run the setup again; nothing was written.');
        }

        return $steps;
    }
}
