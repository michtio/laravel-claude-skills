<?php

declare(strict_types=1);

/**
 * The `COMPOSER_AUTH` secret on the composer install step wins over the GitHub token shivammathur/setup-php writes,
 * and the workflow keeps it that way. Requirements R8, R11. Gaps row 309 follow-up (S12b brief item 2).
 * Contract: tests/S12b/CONTRACT.md, section 5, with the evidence and URLs.
 *
 * Why the step env wins: setup-php 2.40.0 always writes `{"github-oauth": {"github.com": <token>}}` into
 * `$HOME/.composer/auth.json`, the token being its `github-token` input, which defaults to `${{ github.token }}`
 * (action.yml:30-32, src/install.ts:58, src/scripts/tools/add_tools.sh:91-122). Composer 2.11.3 merges the global
 * auth.json, then `COMPOSER_AUTH`, then the project's auth.json, then `COMPOSER_AUTH` again, last
 * (src/Composer/Factory.php:210-221, :341-351, :690-710), and `Config::merge()` merges `github-oauth` and
 * `http-basic` per host, the later source on top (src/Composer/Config.php:205-207). So the secret's `github.com`
 * entry replaces setup-php's whatever token setup-php was given.
 *
 * What could still beat the secret: a credential of another method for the same host, because `BaseIO::
 * loadConfiguration()` applies `github-oauth` first and `http-basic` and `bearer` after it
 * (src/Composer/IO/BaseIO.php:116-180). setup-php writes such entries from `COMPOSER_AUTH_JSON` (whole, over
 * auth.json; add_tools.sh:93-99), and a step could write them with `composer config --global` or into an
 * auth.json. Pinned: none of those in the workflow, and the install step's env exactly the secret.
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;
use Symfony\Component\Yaml\Yaml;

/**
 * Every job of the written workflow.
 *
 * @return array<string, array<string, mixed>>
 */
function composerAuthPrecedenceJobs(string $dir): array
{
    $workflow = Yaml::parse((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW));

    return is_array($workflow['jobs'] ?? null) ? $workflow['jobs'] : [];
}

it('hands Composer no credential beside the install step secret, so the secret wins over setup-php\'s token', function (string $fixture) {
    $dir = $this->project($fixture);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_composer_auth' => true]]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);
    $jobs = composerAuthPrecedenceJobs($dir);
    $steps = array_merge(...array_map(static fn (array $job): array => $job['steps'] ?? [], array_values($jobs)));
    $install = array_values(array_filter($steps, static fn (array $step): bool => str_starts_with((string) ($step['run'] ?? ''), 'composer install')));
    $competing = [];

    foreach ($jobs as $name => $job) {
        if (array_key_exists('COMPOSER_AUTH_JSON', $job['env'] ?? [])) {
            $competing[] = "job {$name} env COMPOSER_AUTH_JSON";
        }
    }

    foreach ($steps as $index => $step) {
        if (array_key_exists('COMPOSER_AUTH_JSON', $step['env'] ?? [])) {
            $competing[] = "step {$index} env COMPOSER_AUTH_JSON";
        }

        if (preg_match('/auth\.json|github-oauth|http-basic|bearer|composer config\b[^\n]*(--global|\s-g\b)/', (string) ($step['run'] ?? '')) === 1) {
            $competing[] = "step {$index} run writes a Composer credential";
        }
    }

    expect($competing)->toBe([])
        ->and($install)->toHaveCount(1)
        ->and($install[0]['env'] ?? null)->toBe(['COMPOSER_AUTH' => '${{ secrets.COMPOSER_AUTH }}'])
        ->and($code)->toBe(0);
})->with(['an app' => ['app'], 'a package' => ['package']])->group('R8', 'R11');
