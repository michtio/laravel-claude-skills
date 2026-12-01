<?php

declare(strict_types=1);

/**
 * The reports on the project files the setup keeps and never rewrites: a `.gitleaks.toml` that does not extend
 * gitleaks' default rules, and a commit hook the setup cannot run on a test message.
 *
 * Requirement R86 (amended 2026-12-01): an existing `.gitleaks.toml` is never rewritten; the setup reports when it
 * does not extend gitleaks' defaults (`[extend] useDefault = true`), and `--check` fails on it. A hook that cannot be
 * judged is reported without failing `--check`.
 */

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

it('does not judge a commit hook an earlier version of the setup wrote, although it accepts fixed stuff', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true]);
    $earlier = str_replace('Human Co-authored-by trailers pass.', 'Human co-author trailers pass.', (string) file_get_contents($dir.'/.githooks/commit-msg'));
    expect($earlier)->not->toBe(file_get_contents($dir.'/.githooks/commit-msg'));
    OwnProjectFiles::put($dir, '.githooks/commit-msg', $earlier, executable: true);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect(OwnProjectFiles::hookAccepts($dir, '.githooks/commit-msg', 'fixed stuff'))->toBeTrue()
        ->and($output)->not->toContain('.githooks/commit-msg accepts')
        ->and($output)->toContain('No changes')
        ->and($code)->toBe(0);
})->group('R86');
