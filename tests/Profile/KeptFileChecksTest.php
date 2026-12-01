<?php

declare(strict_types=1);

/**
 * The reports on the project files the setup keeps and never rewrites: a `.gitleaks.toml` that does not extend
 * gitleaks' default rules, and a commit hook the setup cannot run on a test message.
 *
 * Requirement R86 (amended 2026-12-01): an existing `.gitleaks.toml` is never rewritten; the setup reports when it
 * does not extend gitleaks' defaults (`[extend] useDefault = true`), and `--check` fails on it. A hook that cannot be
 * judged is reported without failing `--check`. Only a hook byte-equal to a version of the setup's own is exempt from
 * the judgement; the hook runs with a scrubbed environment and its process group is killed on a timeout; a kept hook
 * that accepts a conventional message with an AI-attribution trailer is a warning that does not fail `--check`.
 */

use Michtio\LaravelClaudeSkills\Setup\GitFiles;
use Michtio\LaravelClaudeSkills\Setup\KeptFileChecks;
use Michtio\LaravelClaudeSkills\Tests\Support\OwnProjectFiles;

const KEPT_CHECKS_NO_DEFAULTS = <<<'TOML'
title = "own rules only"

[[rules]]
id = "own-token"
regex = '''own_[a-z0-9]{32}'''

TOML;

it('keeps a .gitleaks.toml that does not extend the default rules and reports it', function () {
    $dir = $this->project('app');
    OwnProjectFiles::put($dir, '.gitleaks.toml', KEPT_CHECKS_NO_DEFAULTS);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect(file_get_contents($dir.'/.gitleaks.toml'))->toBe(KEPT_CHECKS_NO_DEFAULTS)
        ->and($code)->toBe(0)
        ->and($output)->toContain('.gitleaks.toml does not extend gitleaks\' default rules')
        ->and($output)->not->toContain('Updated .gitleaks.toml');
})->group('R86');

it('fails --check on a kept .gitleaks.toml that does not extend the default rules', function () {
    $dir = $this->project('app');
    OwnProjectFiles::put($dir, '.gitleaks.toml', KEPT_CHECKS_NO_DEFAULTS);
    $this->setupRun($dir, ['--yes' => true]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('No changes')
        ->and($output)->toContain('.gitleaks.toml does not extend gitleaks\' default rules');
})->group('R86');

it('reads the default rules in each TOML form gitleaks accepts', function (string $config, bool $extends) {
    expect(KeptFileChecks::extendsDefaults($config))->toBe($extends);
})->with([
    'the [extend] table' => ["[extend]\nuseDefault = true\n", true],
    'the table with a comment after the value' => ["[extend]\nuseDefault = true # gitleaks' rules\n", true],
    'a dotted key' => ["extend.useDefault = true\n", true],
    'an inline table' => ["extend = { useDefault = true }\n", true],
    'false' => ["[extend]\nuseDefault = false\n", false],
    'commented out' => ["[extend]\n# useDefault = true\n", false],
    'under another table' => ["[allowlist]\nuseDefault = true\n", false],
    'an extend path only' => ["[extend]\npath = \"base.toml\"\n", false],
    'nothing' => ["title = \"x\"\n", false],
])->group('R86');

it('reports a commit hook it cannot run without failing --check', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    OwnProjectFiles::put($dir, '.githooks/commit-msg', "#!/nonexistent/interpreter\nexit 0\n", executable: true);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain('.githooks/commit-msg could not be run on a test message')
        ->and($output)->toContain('No changes')
        ->and($code)->toBe(0);
})->group('R86');

it('judges a hook that only starts with the setup\'s header, as the project\'s own', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    $header = implode("\n", array_slice(explode("\n", (string) file_get_contents($dir.'/.githooks/commit-msg')), 0, 2));
    OwnProjectFiles::put($dir, '.githooks/commit-msg', $header."\n# Local edit.\nexit 0\n", executable: true);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain('.githooks/commit-msg accepts a commit message that is not a Conventional Commit')
        ->and($code)->toBe(1);
})->group('R86');

it('does not judge a copy of the setup\'s own hook, line endings aside', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    $own = (string) file_get_contents($dir.'/.githooks/commit-msg');
    OwnProjectFiles::put($dir, '.githooks/commit-msg', str_replace("\n", "\r\n", $own), executable: true);

    $reports = KeptFileChecks::reports($dir);

    expect(array_filter($reports, static fn (array $report): bool => str_contains($report['line'], 'commit-msg')))->toBe([]);
})->group('R86');

it('lists the current setup hook among the known versions', function () {
    // Append the hash of the old text to KeptFileChecks::KNOWN_SETUP_HOOKS whenever GitFiles::commitMsg() changes.
    expect(KeptFileChecks::KNOWN_SETUP_HOOKS)->toContain(hash('sha256', str_replace("\r\n", "\n", GitFiles::commitMsg())));
})->group('R86');

it('runs the kept hook with PATH, HOME and LANG only', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    OwnProjectFiles::put($dir, '.githooks/commit-msg', "#!/bin/sh\nenv > \"\$(dirname \"\$0\")/../hook-env.txt\"\nexit 1\n", executable: true);
    putenv('LCS_PROBE_SECRET=shh');
    $_ENV['LCS_PROBE_SECRET'] = 'shh';

    try {
        KeptFileChecks::reports($dir);
    } finally {
        putenv('LCS_PROBE_SECRET');
        unset($_ENV['LCS_PROBE_SECRET']);
    }

    $names = array_map(static fn (string $line): string => explode('=', $line, 2)[0], array_filter(explode("\n", (string) file_get_contents($dir.'/hook-env.txt'))));
    $names = array_values(array_diff($names, ['PWD', 'SHLVL', '_', 'OLDPWD']));
    sort($names);

    expect(file_get_contents($dir.'/hook-env.txt'))->not->toContain('LCS_PROBE_SECRET')
        ->and($names)->toBe(['HOME', 'LANG', 'PATH']);
})->group('R86');

/**
 * Whether a process is running (a zombie awaiting its reaper is not).
 */
function keptChecksAlive(int $pid): bool
{
    exec('ps -o stat= -p '.$pid.' 2>/dev/null', $output);

    return $output !== [] && ! str_starts_with(trim($output[0]), 'Z');
}

it('kills the whole process group of a hook that runs past the time limit', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    OwnProjectFiles::put($dir, '.githooks/commit-msg', "#!/bin/sh\nsleep 60 &\necho \$! > \"\$(dirname \"\$0\")/../child.pid\"\nwait\n", executable: true);
    $pid = 0;

    try {
        $reports = KeptFileChecks::reports($dir, 1);
        $pid = (int) trim((string) @file_get_contents($dir.'/child.pid'));
        $alive = $pid > 0 && keptChecksAlive($pid);
    } finally {
        if ($pid > 0) {
            @posix_kill($pid, 9);
        }
    }

    expect($pid)->toBeGreaterThan(0)
        ->and($alive)->toBeFalse()
        ->and($reports[0]['line'])->toContain('could not be run on a test message')
        ->and($reports[0]['fails'])->toBeFalse();
})->group('R86');

it('warns, without failing --check, about a kept hook that accepts an AI-attribution trailer', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    OwnProjectFiles::put($dir, '.githooks/commit-msg', OwnProjectFiles::strictHook(), executable: true);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->toContain('.githooks/commit-msg accepts a commit message that carries an AI-attribution trailer')
        ->and($output)->not->toContain('is not a Conventional Commit')
        ->and($output)->toContain('No changes')
        ->and($code)->toBe(0);
})->group('R86');

it('does not warn about a kept hook that rejects an AI-attribution trailer, nor about the setup\'s own hook', function (?string $hook) {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);

    if ($hook !== null) {
        OwnProjectFiles::put($dir, '.githooks/commit-msg', $hook, executable: true);
    }

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->not->toContain('AI-attribution trailer')
        ->and($code)->toBe(0);
})->with([
    'the setup\'s own hook' => [null],
    'a strict hook that rejects the trailer' => [str_replace("exit 0\nfi", "grep -qi '^co-authored-by:' \"\$1\" && { echo 'no trailer' >&2; exit 1; }\n    exit 0\nfi", OwnProjectFiles::strictHook())],
])->group('R86');

it('says that --replace for the commit hook or the gitleaks config changes nothing and how to get the setup\'s version', function (string $path) {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    OwnProjectFiles::put($dir, $path, "# the project's own\n", executable: true);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true, '--replace' => [$path]]);

    expect($code)->toBe(0)
        ->and(file_get_contents($dir.'/'.$path))->toBe("# the project's own\n")
        ->and($output)->toContain('--replace='.$path.': the setup never rewrites that file')
        ->and($output)->toContain('Delete the file and run the setup again');
})->with(['.githooks/commit-msg', '.gitleaks.toml'])->group('R86', 'R87');
