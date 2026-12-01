<?php

declare(strict_types=1);

namespace Michtio\LaravelClaudeSkills\Tests\Support;

use InvalidArgumentException;
use Symfony\Component\Yaml\Yaml;

/**
 * The files of an application with and without a front end, and readers for what the setup writes about it.
 *
 * Shared by the gate tests of the front-end wiring: a helper class, never a function in one test file, so a
 * single-file run loads it. Every method only builds text, writes it into a temporary copy of the `app` fixture,
 * or reads what the setup wrote; nothing here calls the setup.
 */
final class FrontEndProject
{
    /**
     * The step the setup adds to the one gate command for a project with a front end, in the same form on every
     * runner: the gate command runs inside the runner (`ddev composer test` runs in the web container, where
     * `ddev` does not exist), so the step carries no runner prefix.
     */
    public const STEP = 'npm run test';

    /**
     * The workflow action that sets Node up: its latest major and the tag the workflow pins. Latest release v7.1.0
     * (2026-10-08, `gh api repos/actions/setup-node/releases/latest`); the `v7` tag points at the same commit and its
     * action.yml says `using: 'node24'` (checked 2026-12-01).
     */
    public const SETUP_NODE = 'actions/setup-node@v7';

    /**
     * The steps the setup writes into `scripts.test` for the project built by composerJson(): pint and pest are
     * required, the project is an application, and the front end adds nothing to these.
     */
    public const SETUP_STEPS = ['@php artisan config:clear --ansi', 'pint --test', 'pest', 'bash .githooks/gitleaks-check'];

    /**
     * The profile that turns the setup-owned workflow on.
     *
     * @var array<string, mixed>
     */
    public const CI_PROFILE = ['version' => 1, 'laravel' => ['ci' => true]];

    /**
     * The project's `composer.json`: an application that requires Boost, Pint and Pest, with no `scripts.test` of
     * its own unless steps are given.
     *
     * @param list<string>|null $steps The project's own `scripts.test`, or null for none.
     */
    public static function composerJson(?array $steps = null): string
    {
        $composer = [
            'name' => 'example/storefront',
            'type' => 'project',
            'require' => ['php' => '^8.3', 'laravel/framework' => '^13.0', 'laravel/boost' => '^2.5'],
            'require-dev' => ['laravel/pint' => '^1.0', 'pestphp/pest' => '^4.0'],
        ];

        if ($steps !== null) {
            $composer['scripts'] = ['test' => $steps];
        }

        return json_encode($composer, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n";
    }

    /**
     * A `package.json` with Vitest in the given dependency block, and a `test` script that runs it.
     *
     * @param string $block `devDependencies` or `dependencies`.
     */
    public static function packageJsonWithVitest(string $block = 'devDependencies'): string
    {
        return json_encode([
            'name' => 'storefront',
            'private' => true,
            'scripts' => ['test' => 'vitest run'],
            $block => ['vitest' => '^4.0.0', '@vue/test-utils' => '^2.4.0'],
        ], JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n";
    }

    /**
     * A `package.json` with a bundler and no Vitest.
     */
    public static function packageJsonWithoutVitest(): string
    {
        return json_encode([
            'name' => 'storefront',
            'private' => true,
            'scripts' => ['build' => 'vite build'],
            'devDependencies' => ['vite' => '^7.0.0'],
        ], JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)."\n";
    }

    /**
     * Write the application's own files into the project: its `composer.json` (with the given `scripts.test`, or
     * none), and the front end the kind names.
     *
     * Kinds: `vitest-dev` and `vitest-prod` (a `package.json` with Vitest in `devDependencies` or `dependencies`),
     * `resources-js` (a `resources/js` directory and no `package.json`), `bundler-only` (a `package.json` without
     * Vitest and no `resources/js`), `none` (neither).
     *
     * @param list<string>|null $steps
     */
    public static function install(string $dir, string $kind, ?array $steps = null): void
    {
        file_put_contents($dir.'/composer.json', self::composerJson($steps));

        match ($kind) {
            'vitest-dev' => file_put_contents($dir.'/package.json', self::packageJsonWithVitest('devDependencies')),
            'vitest-prod' => file_put_contents($dir.'/package.json', self::packageJsonWithVitest('dependencies')),
            'resources-js' => self::resourcesJs($dir),
            'bundler-only' => file_put_contents($dir.'/package.json', self::packageJsonWithoutVitest()),
            'none' => null,
            default => throw new InvalidArgumentException('Unknown front-end kind: '.$kind),
        };
    }

    /**
     * The `scripts.test` list the project's `composer.json` holds now.
     *
     * @return list<string>
     */
    public static function steps(string $dir): array
    {
        $composer = json_decode((string) file_get_contents($dir.'/composer.json'), true);
        $steps = $composer['scripts']['test'] ?? [];

        return is_array($steps) ? array_values($steps) : [(string) $steps];
    }

    /**
     * Every step of every job of the workflow the setup wrote, in order.
     *
     * @return list<array<string, mixed>>
     */
    public static function workflowSteps(string $dir, string $path): array
    {
        $workflow = Yaml::parse((string) file_get_contents($dir.'/'.$path));
        $steps = [];

        foreach ($workflow['jobs'] as $job) {
            foreach ($job['steps'] as $step) {
                $steps[] = $step;
            }
        }

        return $steps;
    }

    /**
     * The index of the first workflow step that sets Node up with the pinned action, or null.
     *
     * @param list<array<string, mixed>> $steps
     */
    public static function nodeStep(array $steps): ?int
    {
        foreach ($steps as $index => $step) {
            if (($step['uses'] ?? null) === self::SETUP_NODE) {
                return $index;
            }
        }

        return null;
    }

    /**
     * The index of the first workflow step that runs the front-end tests: a step whose `run` is `npm run test`, or
     * the step that runs `composer test`, which carries the same step once `scripts.test` holds it.
     *
     * @param list<array<string, mixed>> $steps
     */
    public static function testStep(array $steps): ?int
    {
        foreach ($steps as $index => $step) {
            $run = trim((string) ($step['run'] ?? ''));

            if ($run === self::STEP || $run === 'composer test') {
                return $index;
            }
        }

        return null;
    }

    /**
     * Write an empty `resources/js` directory with one script in it.
     */
    private static function resourcesJs(string $dir): void
    {
        mkdir($dir.'/resources/js', 0777, true);
        file_put_contents($dir.'/resources/js/app.js', "import './bootstrap';\n");
    }
}
