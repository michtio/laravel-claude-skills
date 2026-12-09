<?php

declare(strict_types=1);

/**
 * The sibling clone step's script, run the way GitHub Actions runs a step (`bash --noprofile --norc -eo pipefail`) in a
 * scratch workspace of its own: a failed clone names the repository and the token secret whether or not the token is
 * set, and the skip accepts only a git checkout at the path, echoing the ref it found. R127.
 */

use Illuminate\Support\Facades\Artisan;
use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;
use Michtio\LaravelClaudeSkills\Tests\Support\CiSiblingsWorkflow as Workflow;

/**
 * The clone step's `run` script for one sibling with the given fields.
 *
 * @param array<string, string> $fields
 */
function ciSiblingsCloneScript(ProfileTestCase $test, array $fields = []): string
{
    $dir = $test->project('app');
    $test->writeProfile($dir, ['version' => 1, 'laravel' => ['ci' => true, 'ci_siblings' => [
        $fields + ['repository' => 'example/sibling-package', 'path' => '../sibling-package'],
    ]]]);
    Artisan::call('claude-skills:setup', ['--path' => $dir, '--yes' => true]);
    $steps = Workflow::steps($dir);

    return Workflow::run($steps[Workflow::indexOfRun($steps, 'https://github.com/example/sibling-package')]);
}

/**
 * A scratch workspace (`<root>/app` as the checkout, its parent holding the sibling path), with a `bin` folder put
 * first on PATH.
 */
function ciSiblingsWorkspace(): string
{
    $root = sys_get_temp_dir().'/lcs-siblings-'.bin2hex(random_bytes(6));
    mkdir($root.'/app', 0777, true);
    mkdir($root.'/bin', 0777, true);

    return $root;
}

/**
 * Run a script in `<root>/app` as an Actions step does; returns the exit code and the combined output.
 *
 * @param array<string, string> $env
 * @return array{int, string}
 */
function ciSiblingsRunScript(string $root, string $script, array $env = []): array
{
    file_put_contents($root.'/step.sh', $script);
    $process = proc_open(
        ['bash', '--noprofile', '--norc', '-eo', 'pipefail', $root.'/step.sh'],
        [1 => ['pipe', 'w'], 2 => ['redirect', 1]],
        $pipes,
        $root.'/app',
        $env + ['PATH' => $root.'/bin:/usr/local/bin:/usr/bin:/bin', 'HOME' => $root],
    );
    $output = (string) stream_get_contents($pipes[1]);
    fclose($pipes[1]);

    return [proc_close($process), $output];
}

/**
 * Put a fake `git` first on PATH that fails every call, as a clone with a wrong or under-scoped token does, and
 * records its arguments in `<root>/git-argv.txt`.
 */
function ciSiblingsFailingGit(string $root): void
{
    file_put_contents($root.'/bin/git', "#!/bin/sh\nprintf '%s\\n' \"\$@\" >> \"\$HOME/git-argv.txt\"\necho 'fatal: repository not found' >&2\nexit 128\n");
    chmod($root.'/bin/git', 0755);
}

/**
 * Run git in a directory; the test fails when git fails.
 */
function ciSiblingsGit(string $dir, string $arguments): void
{
    exec('git -C '.escapeshellarg($dir).' -c user.name=t -c user.email=t@example.com '.$arguments.' 2>&1', $output, $code);

    expect($code)->toBe(0, implode("\n", $output));
}

afterEach(function () {
    foreach (glob(sys_get_temp_dir().'/lcs-siblings-*') ?: [] as $root) {
        exec('rm -rf '.escapeshellarg($root));
    }
});

it('names the repository and the token secret when a clone with a set token fails', function () {
    $root = ciSiblingsWorkspace();
    ciSiblingsFailingGit($root);

    [$code, $output] = ciSiblingsRunScript($root, ciSiblingsCloneScript($this, ['token_secret' => 'SIBLINGS_TOKEN']), ['SIBLING_TOKEN' => 'a-wrong-token']);

    expect($code)->not->toBe(0)
        ->and($output)->toContain('::error::clone of example/sibling-package failed (token_secret SIBLINGS_TOKEN: check its repository access)')
        ->and($output)->not->toContain('a-wrong-token')
        ->and((string) file_get_contents($root.'/git-argv.txt'))->toContain('https://github.com/example/sibling-package.git')
        ->and((string) file_get_contents($root.'/git-argv.txt'))->not->toContain('a-wrong-token');
})->group('R127');

it('names the repository and the token secret when a clone with an empty token fails', function () {
    $root = ciSiblingsWorkspace();
    ciSiblingsFailingGit($root);

    [$code, $output] = ciSiblingsRunScript($root, ciSiblingsCloneScript($this, ['token_secret' => 'SIBLINGS_TOKEN']), ['SIBLING_TOKEN' => '']);

    expect($code)->not->toBe(0)
        ->and($output)->toContain('::error::clone of example/sibling-package failed (token_secret SIBLINGS_TOKEN: check its repository access)')
        ->and($output)->toContain('SIBLINGS_TOKEN is empty or not set');
})->group('R127');

it('names the repository when a clone without a token secret fails', function () {
    $root = ciSiblingsWorkspace();
    ciSiblingsFailingGit($root);

    [$code, $output] = ciSiblingsRunScript($root, ciSiblingsCloneScript($this));

    expect($code)->not->toBe(0)
        ->and($output)->toContain('::error::clone of example/sibling-package failed');
})->group('R127');

it('skips the clone when the path is a git checkout and echoes the ref it holds', function () {
    $root = ciSiblingsWorkspace();
    ciSiblingsFailingGit($root);
    $sibling = $root.'/sibling-package';
    mkdir($sibling);
    ciSiblingsGit($sibling, 'init -q -b develop');
    ciSiblingsGit($sibling, 'commit -q --allow-empty -m init');
    unlink($root.'/bin/git');

    [$code, $output] = ciSiblingsRunScript($root, ciSiblingsCloneScript($this, ['ref' => 'develop']));

    expect($code)->toBe(0, $output)
        ->and($output)->toContain('already there at develop')
        ->and($output)->toContain('not cloned');
})->group('R127');

it('fails when the path exists but is not a git checkout', function () {
    $root = ciSiblingsWorkspace();
    mkdir($root.'/sibling-package');
    file_put_contents($root.'/sibling-package/partial.txt', 'left over');

    [$code, $output] = ciSiblingsRunScript($root, ciSiblingsCloneScript($this));

    expect($code)->not->toBe(0)
        ->and($output)->toContain('::error::../sibling-package exists but is not a git checkout');
})->group('R127');

it('warns when the git checkout at the path is not at the sibling ref', function () {
    $root = ciSiblingsWorkspace();
    $sibling = $root.'/sibling-package';
    mkdir($sibling);
    ciSiblingsGit($sibling, 'init -q -b main');
    ciSiblingsGit($sibling, 'commit -q --allow-empty -m init');

    [$code, $output] = ciSiblingsRunScript($root, ciSiblingsCloneScript($this, ['ref' => 'develop']));

    expect($code)->toBe(0, $output)
        ->and($output)->toContain('::warning::../sibling-package is not at develop')
        ->and($output)->toContain('already there at main');
})->group('R127');

it('echoes the tag a checkout is detached at, with no warning when it is the sibling ref', function () {
    $root = ciSiblingsWorkspace();
    $sibling = $root.'/sibling-package';
    mkdir($sibling);
    ciSiblingsGit($sibling, 'init -q -b main');
    ciSiblingsGit($sibling, 'remote add origin https://github.com/example/sibling-package.git');
    ciSiblingsGit($sibling, 'commit -q --allow-empty -m init');
    ciSiblingsGit($sibling, 'tag v1.2.3');
    ciSiblingsGit($sibling, 'checkout -q --detach v1.2.3');

    [$code, $output] = ciSiblingsRunScript($root, ciSiblingsCloneScript($this, ['ref' => 'v1.2.3']));

    expect($code)->toBe(0, $output)
        ->and($output)->toContain('already there at v1.2.3')
        ->and($output)->not->toContain('::warning::');
})->group('R127');

it('warns when the git checkout at the path is a clone of another repository', function () {
    $root = ciSiblingsWorkspace();
    $sibling = $root.'/sibling-package';
    mkdir($sibling);
    ciSiblingsGit($sibling, 'init -q -b main');
    ciSiblingsGit($sibling, 'remote add origin https://github.com/example/another-package.git');
    ciSiblingsGit($sibling, 'commit -q --allow-empty -m init');

    [$code, $output] = ciSiblingsRunScript($root, ciSiblingsCloneScript($this));

    expect($code)->toBe(0, $output)
        ->and($output)->toContain('::warning::../sibling-package is not a clone of https://github.com/example/sibling-package.git');
})->group('R127');
