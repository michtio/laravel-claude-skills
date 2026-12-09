<?php

declare(strict_types=1);

/**
 * Sibling repositories for CI from the profile: a Composer path repository (`../sibling-package`) installs from a
 * checkout next to this one, which the setup-owned workflow's checkout does not hold, so `laravel.ci_siblings` makes
 * the workflow clone each sibling before `composer install`. R127, AC232 and AC233 (Pest groups). Gaps row 589.
 * Contract: tests/S12z/CONTRACT.md.
 *
 * API sketch (the names this file locks):
 *   - the profile key `laravel.ci_siblings`, a list of objects with `repository` (`<owner>/<name>` on GitHub), `path`
 *     (`../<dir>`), an optional `ref` and an optional `token_secret` (the name of a repository secret);
 *   - with `ci` true the workflow gets, between the checkout step and the `composer install` step, a step per
 *     sibling (or one for all) whose `run` script holds `https://github.com/<repository>` and the path, tests that
 *     the path exists before cloning (`[ -d <path> ] ||`, `if [ ! -e <path> ]`, `test -d <path>`), and names the ref
 *     when the sibling has one;
 *   - the token: the step's `env` carries `${{ secrets.<token_secret> }}`; no other step, not the job `env` and not
 *     the clone url names the secret;
 *   - no key: the workflow has no clone step.
 *
 * Not pinned: the git command (`git clone`, `gh repo clone`), the env key that carries the token, the step name, the
 * number of steps for several siblings, and how the token reaches git (a header, a credential helper).
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;
use Michtio\LaravelClaudeSkills\Tests\Support\CiSiblingsWorkflow as Workflow;

const CI_SIBLINGS_URL = 'https://github.com/example/sibling-package';

/**
 * The profile of a project with CI on and the given siblings.
 *
 * @param list<array<string, mixed>> $siblings
 * @param array<string, mixed> $more
 * @return array<string, mixed>
 */
function ciSiblingsProfile(array $siblings, array $more = []): array
{
    return ['version' => 1, 'laravel' => ['ci' => true, 'ci_siblings' => $siblings] + $more];
}

it('clones the sibling into its path before composer install and skips the clone when the path exists', function (string $fixture) {
    $dir = $this->project($fixture);
    $this->writeProfile($dir, ciSiblingsProfile([['repository' => 'example/sibling-package', 'path' => '../sibling-package']]));

    [$code] = $this->setupRun($dir, ['--yes' => true]);
    $steps = Workflow::steps($dir);
    $clone = Workflow::indexOfRun($steps, CI_SIBLINGS_URL);
    $text = Workflow::text($steps[$clone]);

    expect($text)->toContain('../sibling-package')
        ->and(Workflow::testsExistence(Workflow::run($steps[$clone])))->toBeTrue('the clone step does not test that the path exists before cloning')
        ->and(Workflow::installIndex($steps))->toBeGreaterThan($clone)
        ->and(Workflow::checkoutIndex($steps))->toBeLessThan($clone)
        ->and($code)->toBe(0);
})->with([
    'an app' => ['app'],
    'a package' => ['package'],
])->group('R127', 'AC232');

it('writes a clone step only when the profile lists a sibling', function () {
    $with = $this->project('app');
    $this->writeProfile($with, ciSiblingsProfile([['repository' => 'example/sibling-package', 'path' => '../sibling-package']]));
    $without = $this->project('app');
    $this->writeProfile($without, ['version' => 1, 'laravel' => ['ci' => true]]);

    $this->setupRun($with, ['--yes' => true]);
    $this->setupRun($without, ['--yes' => true]);

    expect(Workflow::hasRun(Workflow::steps($with), CI_SIBLINGS_URL))->toBeTrue('no step of the workflow clones '.CI_SIBLINGS_URL)
        ->and(Workflow::raw($without))->not->toContain('sibling')
        ->and(Workflow::raw($without))->not->toContain('git clone');
})->group('R127', 'AC232');

it('clones every listed sibling into its own path before composer install', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ciSiblingsProfile([
        ['repository' => 'example/sibling-package', 'path' => '../sibling-package'],
        ['repository' => 'example/other-sibling', 'path' => '../other-sibling'],
    ]));

    $this->setupRun($dir, ['--yes' => true]);
    $steps = Workflow::steps($dir);
    $first = Workflow::indexOfRun($steps, CI_SIBLINGS_URL);
    $second = Workflow::indexOfRun($steps, 'https://github.com/example/other-sibling');

    expect(Workflow::text($steps[$first]))->toContain('../sibling-package')
        ->and(Workflow::text($steps[$second]))->toContain('../other-sibling')
        ->and(Workflow::installIndex($steps))->toBeGreaterThan(max($first, $second));
})->group('R127', 'AC232');

it('plans no change on a rerun and no hand edit when the profile adds the sibling', function () {
    $profile = ciSiblingsProfile([['repository' => 'example/sibling-package', 'path' => '../sibling-package']]);
    $dir = $this->applied('app', $profile);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(Workflow::hasRun(Workflow::steps($dir), CI_SIBLINGS_URL))->toBeTrue('no step of the workflow clones '.CI_SIBLINGS_URL)
        ->and($output)->toContain('No changes.')
        ->and($code)->toBe(0);

    $added = $this->applied('app', ['version' => 1, 'laravel' => ['ci' => true]]);
    $this->writeProfile($added, $profile);

    [$addedCode, $addedOutput] = $this->setupRun($added, ['--check' => true]);

    expect($addedOutput)->toContain(CI_SIBLINGS_URL)
        ->and($this->diffPaths($addedOutput))->toContain(ProfileTestCase::WORKFLOW)
        ->and($addedOutput)->not->toContain('edited by hand')
        ->and($addedCode)->toBe(1);
})->group('R127', 'AC232');

it('checks out the ref and reads the token from the named secret in the clone step only', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ciSiblingsProfile([
        ['repository' => 'example/sibling-package', 'path' => '../sibling-package', 'ref' => 'develop', 'token_secret' => 'SIBLINGS_TOKEN'],
    ]));

    [$code] = $this->setupRun($dir, ['--yes' => true]);
    $steps = Workflow::steps($dir);
    $clone = Workflow::indexOfRun($steps, CI_SIBLINGS_URL);

    $secret = 'secrets.SIBLINGS_TOKEN';
    $raw = Workflow::raw($dir);

    expect(Workflow::text($steps[$clone]))->toContain('develop')
        ->and(Workflow::envText($steps[$clone]))->toMatch('/\$\{\{\s*secrets\.SIBLINGS_TOKEN\s*\}\}/')
        ->and(substr_count($raw, $secret))->toBe(substr_count(Workflow::envText($steps[$clone]), $secret))
        ->and(Workflow::run($steps[$clone]))->not->toContain('secrets.')
        ->and(Workflow::jobEnvText($dir))->not->toContain('SIBLINGS_TOKEN')
        ->and(Workflow::installIndex($steps))->toBeGreaterThan($clone)
        ->and($code)->toBe(0);
})->group('R127', 'AC233');

it('puts no token in the clone url', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ciSiblingsProfile([
        ['repository' => 'example/sibling-package', 'path' => '../sibling-package', 'ref' => 'develop', 'token_secret' => 'SIBLINGS_TOKEN'],
    ]));

    $this->setupRun($dir, ['--yes' => true]);
    $steps = Workflow::steps($dir);
    $clone = Workflow::indexOfRun($steps, CI_SIBLINGS_URL);

    $run = Workflow::run($steps[$clone]);

    expect($run)->toContain(CI_SIBLINGS_URL)
        ->and($run)->not->toMatch('#https?://[^\s/\'"]*@#')
        ->and($run)->not->toMatch('#https?://[^\s\'"]*(TOKEN|secrets)#i');
})->group('R127', 'AC233');

it('reads no secret and names no ref when the sibling has neither a token_secret nor a ref', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ciSiblingsProfile([['repository' => 'example/sibling-package', 'path' => '../sibling-package']]));

    $this->setupRun($dir, ['--yes' => true]);
    $steps = Workflow::steps($dir);
    $clone = Workflow::indexOfRun($steps, CI_SIBLINGS_URL);

    expect(Workflow::raw($dir))->not->toContain('secrets.')
        ->and(Workflow::text($steps[$clone]))->not->toMatch('/(--branch|-b)\s/');
})->group('R127', 'AC233');

it('keeps COMPOSER_AUTH in the install step and the sibling token in the clone step', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ciSiblingsProfile(
        [['repository' => 'example/sibling-package', 'path' => '../sibling-package', 'token_secret' => 'SIBLINGS_TOKEN']],
        ['ci_composer_auth' => true],
    ));

    $this->setupRun($dir, ['--yes' => true]);
    $steps = Workflow::steps($dir);
    $clone = Workflow::indexOfRun($steps, CI_SIBLINGS_URL);
    $install = Workflow::installIndex($steps);

    expect(Workflow::envText($steps[$clone]))->toContain('secrets.SIBLINGS_TOKEN')
        ->and(Workflow::envText($steps[$clone]))->not->toContain('COMPOSER_AUTH')
        ->and(Workflow::envText($steps[$install]))->toContain('secrets.COMPOSER_AUTH')
        ->and(Workflow::envText($steps[$install]))->not->toContain('SIBLINGS_TOKEN');
})->group('R127', 'AC233');
