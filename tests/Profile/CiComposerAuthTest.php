<?php

declare(strict_types=1);

/**
 * A Composer credential for the setup-owned CI workflow: with `laravel.ci_composer_auth` true the composer install
 * step gets `COMPOSER_AUTH` from the repository secret of that name, so a project with a private dependency can
 * keep `--check` clean and CI green. Requirements R8, R11. Gaps row 309 (a package's first install; orchestrator
 * ruling on S12a, pending the owner). Contract: tests/S12a/CONTRACT.md, section 10.
 *
 * Pinned: the key name, a boolean defaulting to false, the exact env value `${{ secrets.COMPOSER_AUTH }}` on the
 * step that runs `composer install` and nowhere else in the workflow, the workflow unchanged (no COMPOSER_AUTH at
 * all) when the key is false or absent, a known key (no unknown-key notice), `--check` clean with the key on, and
 * the key last in Profile::effective().
 */

use Michtio\LaravelClaudeSkills\Profile\Profile;
use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;
use Symfony\Component\Yaml\Yaml;

const CI_COMPOSER_AUTH_VALUE = '${{ secrets.COMPOSER_AUTH }}';

/**
 * The gate job of the written workflow.
 *
 * @return array<string, mixed>
 */
function ciComposerAuthJob(string $dir): array
{
    $workflow = Yaml::parse((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW));

    return is_array($workflow['jobs']['gate'] ?? null) ? $workflow['jobs']['gate'] : [];
}

it('passes COMPOSER_AUTH from the secret to the composer install step, and only to it, when ci_composer_auth is true', function (string $fixture) {
    $dir = $this->project($fixture);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_composer_auth' => true]]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);
    $job = ciComposerAuthJob($dir);
    $install = array_values(array_filter($job['steps'] ?? [], static fn (array $step): bool => str_starts_with((string) ($step['run'] ?? ''), 'composer install')));
    $others = array_values(array_filter($job['steps'] ?? [], static fn (array $step): bool => ! str_starts_with((string) ($step['run'] ?? ''), 'composer install')));

    expect($install[0]['env']['COMPOSER_AUTH'] ?? null)->toBe(CI_COMPOSER_AUTH_VALUE)
        ->and($install)->toHaveCount(1)
        ->and(array_key_exists('COMPOSER_AUTH', $job['env'] ?? []))->toBeFalse()
        ->and(array_filter($others, static fn (array $step): bool => array_key_exists('COMPOSER_AUTH', $step['env'] ?? [])))->toBe([])
        ->and($code)->toBe(0);
})->with(['an app' => ['app'], 'a package' => ['package']])->group('R8', 'R11');

it('writes no COMPOSER_AUTH when ci_composer_auth is false or absent', function (array $laravel) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true] + $laravel]);

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW))->not->toContain('COMPOSER_AUTH')
        ->and($code)->toBe(0);
})->with([
    'false' => [['ci_composer_auth' => false]],
    'absent' => [[]],
])->group('R8', 'R11');

it('keeps --check clean with ci_composer_auth on', function () {
    $dir = $this->applied('app', ['version' => 1, 'laravel' => ['ci' => true, 'ci_composer_auth' => true]]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect((string) file_get_contents($dir.'/'.ProfileTestCase::WORKFLOW))->toContain(CI_COMPOSER_AUTH_VALUE)
        ->and($output)->toContain('No changes.')
        ->and($code)->toBe(0);
})->group('R8', 'R11');

it('plans the workflow again, not as a hand edit, when the profile turns ci_composer_auth on', function () {
    $dir = $this->applied('app', ['version' => 1, 'laravel' => ['ci' => true]]);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_composer_auth' => true]]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain('COMPOSER_AUTH')
        ->and($this->diffPaths($output))->toContain(ProfileTestCase::WORKFLOW)
        ->and($output)->not->toContain('edited by hand')
        ->and($code)->toBe(1);
})->group('R8', 'R11');

it('treats ci_composer_auth as a known option and prints it with its source', function (array $laravel, string $printed) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true] + $laravel]);

    [, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain($printed)
        ->and($output)->not->toContain('Ignoring unknown profile key: laravel.ci_composer_auth');
})->with([
    'set true' => [['ci_composer_auth' => true], 'ci_composer_auth: true (profile)'],
    'left out' => [[], 'ci_composer_auth: false (default)'],
])->group('R8', 'R11');

it('refuses a ci_composer_auth that is not a boolean, and writes nothing', function (mixed $value) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_composer_auth' => $value]]);
    $before = $this->snapshot($dir);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($output)->toContain('Invalid profile .ai/skills-profile.json: laravel.ci_composer_auth')
        ->and($this->snapshot($dir))->toBe($before)
        ->and($code)->toBe(1);
})->with([
    'a secret name' => ['COMPOSER_AUTH'],
    'the string true' => ['true'],
    'one' => [1],
    'null' => [null],
    'a list' => [[]],
])->group('R8', 'R11');

it('gives ci_composer_auth last in Profile::effective, false by default', function (array $laravel, bool $expected) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => $laravel]);

    $effective = Profile::load($dir)->effective();

    expect(array_key_last($effective))->toBe('ci_composer_auth')
        ->and($effective['ci_composer_auth'])->toBe($expected);
})->with([
    'left out' => [['ci' => true], false],
    'set true' => [['ci' => true, 'ci_composer_auth' => true], true],
])->group('R8', 'R11');
