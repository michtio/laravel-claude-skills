<?php

declare(strict_types=1);

/**
 * Gate tests for the run rule and the agent docs (R14, R15, R17; AC16, AC18): the run rule is
 * stated once, in the laravel-gated-build skill, and the README only points to it; the inline
 * `mcpServers` pattern and the plugin-agent limit are stated once, in docs/agents.md.
 *
 * A rule counts only when one line of the file (a paragraph or a bullet) carries all of its
 * operative words, as in the pack's other text gates. "Stated once" means exactly one carrying
 * line in the named file and none in the others. Patterns are case-insensitive; the exact
 * patterns are below and in tests/ctx-S5/CONTRACT.md.
 */

/**
 * The repository root.
 */
function run_rule_root(): string
{
    return dirname(__DIR__, 2);
}

/**
 * Reads a repo file as lines, failing the test with the path when it is missing.
 *
 * @return list<string>
 */
function run_rule_lines(string $relative): array
{
    $path = run_rule_root().'/'.$relative;
    expect(is_file($path))->toBeTrue($relative.' must exist');

    return explode("\n", (string) file_get_contents($path));
}

/**
 * The 1-based numbers of the lines of a file that match every pattern.
 *
 * @param list<string> $patterns
 *
 * @return list<int>
 */
function run_rule_hits(string $relative, array $patterns): array
{
    $hits = [];
    foreach (run_rule_lines($relative) as $i => $line) {
        $all = true;
        foreach ($patterns as $pattern) {
            if (preg_match($pattern, $line) !== 1) {
                $all = false;
                break;
            }
        }
        if ($all) {
            $hits[] = $i + 1;
        }
    }

    return $hits;
}

/**
 * Asserts the rule sits on exactly one line of `$home` and on no line of the other files.
 *
 * @param list<string> $patterns
 * @param list<string> $others
 */
function run_rule_once(string $home, array $others, array $patterns): void
{
    $in = run_rule_hits($home, $patterns);
    expect(count($in))->toBe(1, $home.' must carry the rule on exactly one line; found '.count($in).' matching all of: '.implode('  ', $patterns));
    foreach ($others as $other) {
        $out = run_rule_hits($other, $patterns);
        expect($out)->toBe([], $other.' must not carry the rule (it is stated once, in '.$home.')');
    }
}

/**
 * The three files the slice adds or changes.
 *
 * @return list<string>
 */
function run_rule_changed_files(): array
{
    return ['resources/boost/skills/laravel-gated-build/SKILL.md', 'docs/agents.md', 'README.md'];
}

/**
 * The names of the pack's agents, from the `name:` line of each file in agents/.
 *
 * @return list<string>
 */
function run_rule_agent_names(): array
{
    $names = [];
    foreach (glob(run_rule_root().'/agents/*.md') ?: [] as $file) {
        if (preg_match('/^name:\s*(\S+)\s*$/m', (string) file_get_contents($file), $m) === 1) {
            $names[] = $m[1];
        }
    }
    sort($names);

    return $names;
}

const RUN_RULE_SKILL = 'resources/boost/skills/laravel-gated-build/SKILL.md';

it('states the run rule once, in the laravel-gated-build skill', function () {
    run_rule_once(RUN_RULE_SKILL, ['README.md', 'docs/agents.md'], [
        '/pack\'s agents/i', '/explicit `tools` list/i', '/\bnever\b/i', '/unscoped/i', '/general-purpose/i',
    ]);
})->group('SkillContent', 'R14', 'AC16');

it('says in the skill that the Agent tool takes no tools list and a scoped project or user agent is the way', function () {
    run_rule_once(RUN_RULE_SKILL, ['README.md', 'docs/agents.md'], [
        '/\bAgent tool\b/', '/takes no `?tools`? list/i', '/scoped project or user agent/i',
    ]);
})->group('SkillContent', 'R14', 'AC16');

it('points to the run rule from the README without restating it', function () {
    $pointer = run_rule_hits('README.md', ['/run rule/i', '/laravel-gated-build/']);

    expect($pointer)->not->toBe([], 'the README must have a line naming the run rule and laravel-gated-build');
    expect(run_rule_hits('README.md', ['/unscoped/i', '/general-purpose/i']))->toBe([], 'the README must only point to the rule');
})->group('SkillContent', 'R14', 'AC16');

it('describes the inline mcpServers pattern once, in docs/agents.md', function () {
    run_rule_once('docs/agents.md', ['README.md', RUN_RULE_SKILL], [
        '/`mcpServers`/', '/inline/i', '/project or user agent/i', '/main session/i', '/never load/i',
    ]);
})->group('SkillContent', 'R15', 'AC16');

it('states the plugin-agent limit once, in docs/agents.md: mcpServers, hooks and permissionMode are ignored', function () {
    run_rule_once('docs/agents.md', ['README.md', RUN_RULE_SKILL], [
        '/plugin agents/i', '/\bignore/i', '/`mcpServers`/', '/`hooks`/', '/`permissionMode`/', '/\bpack/i',
    ]);
})->group('SkillContent', 'R15', 'AC16');

it('carries the agent table in docs/agents.md, one row per agent in agents/', function () {
    $rows = array_filter(run_rule_lines('docs/agents.md'), static fn (string $l): bool => str_starts_with($l, '|'));
    $names = run_rule_agent_names();

    expect($names)->not->toBe([]);
    foreach ($names as $name) {
        $own = array_filter($rows, static fn (string $l): bool => str_contains($l, '`'.$name.'`'));
        expect(count($own))->toBe(1, 'docs/agents.md must have exactly one table row for `'.$name.'`');
    }
})->group('SkillContent', 'R14', 'AC16');

it('moves the agent table out of the README and points to docs/agents.md', function () {
    $rows = array_filter(run_rule_lines('README.md'), static fn (string $l): bool => preg_match('/^\|\s*`laravel-[a-z-]+`\s*\|/', $l) === 1);

    expect($rows)->toBe([], 'the README must no longer carry the agent table rows');
    expect(run_rule_hits('README.md', ['/docs\/agents\.md/']))->not->toBe([], 'the README must link to docs/agents.md');
})->group('SkillContent', 'R14', 'AC16');

it('has no em dash in the files the slice adds or changes', function () {
    foreach (run_rule_changed_files() as $file) {
        $hits = run_rule_hits($file, ['/\x{2014}/u']);
        expect($hits)->toBe([], $file.' has an em dash on line(s) '.implode(', ', $hits));
    }
})->group('SkillContent', 'R17', 'AC18');

it('has no attribution line in the files the slice adds or changes', function () {
    foreach (run_rule_changed_files() as $file) {
        $hits = run_rule_hits($file, ['/Co-Authored-By|Claude-Session|Generated with|noreply@anthropic\.com|claude\.ai\/code\/session|\x{1F916}/iu']);
        expect($hits)->toBe([], $file.' has an attribution line on line(s) '.implode(', ', $hits));
    }
})->group('SkillContent', 'R17', 'AC18');

it('passes the deny-list check with docs/agents.md in the tree', function () {
    expect(is_file(run_rule_root().'/docs/agents.md'))->toBeTrue('docs/agents.md must exist');
    $python = trim((string) shell_exec('command -v python3 2>/dev/null'));
    if ($python === '') {
        test()->markTestSkipped('python3 is not available here; sh scripts/check.sh runs the deny-list gate');
    }

    $out = [];
    exec(escapeshellarg($python).' '.escapeshellarg(run_rule_root().'/scripts/check_deny_list.py').' --root '.escapeshellarg(run_rule_root()).' 2>&1', $out, $code);

    expect($code)->toBe(0, implode("\n", $out));
})->group('SkillContent', 'R17', 'AC18');
