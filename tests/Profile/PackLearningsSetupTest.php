<?php

declare(strict_types=1);

/**
 * Gate tests for slice LL3: `claude-skills:setup` writes the learning choice into the profile.
 * Requirements R2 (the queue file in .gitignore), R3. Acceptance criteria AC2 (the .gitignore half), AC3.
 * Contract: tests/gate/CONTRACT.md, section LL3.6.
 *
 * The option is `--pack-learnings=report|off`. The skill `laravel-project-setup` asks the question and passes the
 * answer (a non-interactive run passes `report`); the command writes `laravel.pack_learnings` in
 * `.ai/skills-profile.json` and lists `.ai/pack-learnings.jsonl` in the project's `.gitignore`. A run without the
 * option writes neither, so every earlier run of the command behaves as before.
 */

use Michtio\LaravelClaudeSkills\Tests\Profile\ProfileTestCase;

const PACK_LEARNINGS_QUEUE = '.ai/pack-learnings.jsonl';
const PACK_LEARNINGS_GITIGNORE = '.gitignore';

/**
 * The profile as written in the project, decoded.
 *
 * @return array<string, mixed>
 */
function packLearningsProfile(string $dir): array
{
    $text = (string) @file_get_contents($dir.'/'.ProfileTestCase::PROFILE);
    $data = json_decode($text, true);

    return is_array($data) ? $data : [];
}

/**
 * The lines of the project's .gitignore, empty when it has none.
 *
 * @return list<string>
 */
function packLearningsIgnoreLines(string $dir): array
{
    $text = (string) @file_get_contents($dir.'/'.PACK_LEARNINGS_GITIGNORE);

    return preg_split('/\R/', $text) ?: [];
}

it('writes "pack_learnings": "report" under laravel in a new profile, for the answer a non-interactive run gives (AC3)', function () {
    $dir = $this->project('app');

    [$code, $output] = $this->setupRun($dir, ['--yes' => true, '--pack-learnings' => 'report']);

    expect(packLearningsProfile($dir))->toBe(['version' => 1, 'laravel' => ['pack_learnings' => 'report']])
        ->and($code)->toBe(0)
        ->and($output)->toContain('Pack learnings: report');
})->group('R3', 'AC3');

it('writes "pack_learnings": "off" for a no (AC3)', function () {
    $dir = $this->project('app');

    [$code] = $this->setupRun($dir, ['--yes' => true, '--pack-learnings' => 'off']);

    expect(packLearningsProfile($dir))->toBe(['version' => 1, 'laravel' => ['pack_learnings' => 'off']])
        ->and($code)->toBe(0);
})->group('R3', 'AC3');

it('keeps every other key of an existing profile and adds the value under laravel', function () {
    $dir = $this->project('app');
    $profile = [
        'version' => 1,
        'gate_tests' => 'locked',
        'future_key' => ['a' => [1, 2]],
        'setup' => ['steps' => [['name' => 'check', 'command' => 'true']]],
        'laravel' => ['runner' => 'host', 'phpstan_level' => 6, 'unknown_laravel_key' => 'kept'],
    ];
    $this->writeProfile($dir, $profile);

    [$code] = $this->setupRun($dir, ['--yes' => true, '--pack-learnings' => 'report']);

    $expected = $profile;
    $expected['laravel']['pack_learnings'] = 'report';

    expect(packLearningsProfile($dir))->toBe($expected)
        ->and($code)->toBe(0);
})->group('R3', 'AC3');

it('changes the value when the person answers again with the other choice', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['pack_learnings' => 'report']]);

    $this->setupRun($dir, ['--yes' => true, '--pack-learnings' => 'off']);

    expect(packLearningsProfile($dir)['laravel']['pack_learnings'] ?? null)->toBe('off');

    $this->setupRun($dir, ['--yes' => true, '--pack-learnings' => 'report']);

    expect(packLearningsProfile($dir)['laravel']['pack_learnings'] ?? null)->toBe('report');
})->group('R3', 'AC3');

it('shows the current value on a rerun without the option and leaves the profile as it is', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true, '--pack-learnings' => 'off']);
    $before = (string) file_get_contents($dir.'/'.ProfileTestCase::PROFILE);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($output)->toContain('Pack learnings: off')
        ->and($code)->toBe(0)
        ->and(file_get_contents($dir.'/'.ProfileTestCase::PROFILE))->toBe($before);
})->group('R3', 'AC3');

it('lists the queue file in .gitignore, creating the file when the project has none (AC2)', function () {
    $dir = $this->project('app');

    $this->setupRun($dir, ['--yes' => true, '--pack-learnings' => 'report']);

    expect(array_values(array_filter(packLearningsIgnoreLines($dir), fn (string $l): bool => $l !== '')))
        ->toBe([PACK_LEARNINGS_QUEUE]);
})->group('R2', 'AC2');

it('appends the queue file to an existing .gitignore, keeps its lines and adds the entry once on a rerun (AC2)', function () {
    $dir = $this->project('app');
    file_put_contents($dir.'/'.PACK_LEARNINGS_GITIGNORE, "/vendor\n.env\n");

    $this->setupRun($dir, ['--yes' => true, '--pack-learnings' => 'report']);
    $this->setupRun($dir, ['--yes' => true, '--pack-learnings' => 'report']);

    $lines = array_values(array_filter(packLearningsIgnoreLines($dir), fn (string $l): bool => $l !== ''));

    expect($lines)->toBe(['/vendor', '.env', PACK_LEARNINGS_QUEUE]);
})->group('R2', 'AC2');

it('lists the queue file in .gitignore of a package too, and also for a no (AC2)', function () {
    $dir = $this->project('package');

    $this->setupRun($dir, ['--yes' => true, '--pack-learnings' => 'off']);

    expect(packLearningsIgnoreLines($dir))->toContain(PACK_LEARNINGS_QUEUE);
})->group('R2', 'AC2');

it('shows both changes in the plan with --check, writes neither and exits 1', function () {
    $dir = $this->project('app');

    [$code, $output] = $this->setupRun($dir, ['--check' => true, '--pack-learnings' => 'report']);

    expect($this->diffPaths($output))->toContain(ProfileTestCase::PROFILE)
        ->toContain(PACK_LEARNINGS_GITIGNORE)
        ->and($code)->toBe(1)
        ->and(file_exists($dir.'/'.ProfileTestCase::PROFILE))->toBeFalse()
        ->and(file_exists($dir.'/'.PACK_LEARNINGS_GITIGNORE))->toBeFalse();
})->group('R3', 'AC3');

it('exits 0 with --check once the answer is written and the queue is ignored', function () {
    $dir = $this->project('app');
    $this->setupRun($dir, ['--yes' => true, '--pack-learnings' => 'report']);
    expect(packLearningsProfile($dir)['laravel']['pack_learnings'] ?? null)->toBe('report');

    [$code, $output] = $this->setupRun($dir, ['--check' => true, '--pack-learnings' => 'report']);

    expect($code)->toBe(0)
        ->and($output)->toContain('No changes');
})->group('R3', 'AC3');

it('refuses a value other than report or off, naming the option, and writes nothing', function () {
    $dir = $this->project('app');

    foreach (['maybe', 'never', 'Report', ''] as $value) {
        [$code, $output] = $this->setupRun($dir, ['--yes' => true, '--pack-learnings' => $value]);

        expect($code)->toBe(1, "accepted {$value}")
            ->and($output)->toContain('--pack-learnings')
            ->and(file_exists($dir.'/'.ProfileTestCase::PROFILE))->toBeFalse()
            ->and(file_exists($dir.'/'.PACK_LEARNINGS_GITIGNORE))->toBeFalse();
    }
})->group('R3', 'AC3');

it('refuses a profile whose laravel.pack_learnings is not report or off, naming the field', function (mixed $value) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['pack_learnings' => $value]]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('Invalid profile .ai/skills-profile.json: laravel.pack_learnings:');
})->with(['maybe', true, 1, null, 'Report'])->group('R3', 'AC3');

it('accepts report and off in a hand-written profile and prints the value on every run', function (string $value) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['pack_learnings' => $value]]);

    [, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->not->toContain('Invalid profile')
        ->not->toContain('Ignoring unknown profile key: laravel.pack_learnings')
        ->toContain("Pack learnings: {$value}");
})->with(['report', 'off'])->group('R3', 'AC3');

it('writes nothing about learnings when the option is not given and the profile has no value', function () {
    $dir = $this->project('app');

    $this->setupRun($dir, ['--yes' => true]);

    expect(file_exists($dir.'/'.ProfileTestCase::PROFILE))->toBeFalse()
        ->and(packLearningsIgnoreLines($dir))->not->toContain(PACK_LEARNINGS_QUEUE);
})->group('R3', 'AC3');
