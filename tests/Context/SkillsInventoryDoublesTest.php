<?php

declare(strict_types=1);

use Michtio\LaravelClaudeSkills\Tests\Support\InventoryHarness as Inventory;

/**
 * Gate tests for AC3 (context-optimisation R2): the inventory flags a skill name present from two
 * sources (a personal link and Boost's project copy of laravel-pitfalls, where the personal one
 * wins) with "personal shadows the project copy", and a user or project agent whose name matches a
 * pack agent (laravel-builder.md) with the plugin agent it shadows.
 *
 * The main fixture holds exactly these doubles: the personal link laravel-pitfalls over the project
 * copy, the user agent laravel-builder and the project agent laravel-reviewer. Everything else in it
 * is a single-source name and must not be flagged. The pack's own agent names are the script's only
 * built-in knowledge, so no pack plugin is installed in the fixture.
 */

const INVENTORY_SHADOWS_SKILL = 'personal shadows the project copy';
const INVENTORY_SHADOWS_AGENT = 'shadows the plugin agent';

afterEach(fn () => Inventory::cleanup());

/**
 * The doubles of one kind, keyed by name.
 *
 * @param array<string, mixed> $json
 *
 * @return array<string, array<string, mixed>>
 */
function inventory_doubles(array $json, string $kind): array
{
    $found = [];
    foreach ($json['doubles'] ?? [] as $double) {
        if (($double['kind'] ?? null) === $kind) {
            $found[$double['name']] = $double;
        }
    }
    ksort($found);

    return $found;
}

it('flags the personal link and the project copy of laravel-pitfalls as a double', function () {
    $run = Inventory::run(Inventory::sandbox('main'));
    $doubles = inventory_doubles($run['json'] ?? [], 'skill');

    expect($run['code'])->toBe(0)
        ->and(array_keys($doubles))->toBe(['laravel-pitfalls'])
        ->and($doubles['laravel-pitfalls'])->toHaveKeys(['kind', 'name', 'sources', 'message'])
        ->and($doubles['laravel-pitfalls']['sources'])->toBe(['personal', 'project'])
        ->and($doubles['laravel-pitfalls']['message'])->toContain(INVENTORY_SHADOWS_SKILL);
})->group('Inventory', 'R2', 'AC3');

it('still lists both copies of the doubled skill', function () {
    $json = Inventory::run(Inventory::sandbox('main'))['json'] ?? [];

    expect(Inventory::keys($json, 'skills'))->toContain('personal|laravel-pitfalls', 'project|laravel-pitfalls');
})->group('Inventory', 'R2', 'AC3');

it('flags the user agent laravel-builder with the plugin agent it shadows', function () {
    $doubles = inventory_doubles(Inventory::run(Inventory::sandbox('main'))['json'] ?? [], 'agent');

    expect($doubles)->toHaveKey('laravel-builder')
        ->and($doubles['laravel-builder'])->toHaveKeys(['kind', 'name', 'sources', 'shadows', 'message'])
        ->and($doubles['laravel-builder']['sources'])->toBe(['user'])
        ->and($doubles['laravel-builder']['shadows'])->toBe('laravel-claude-skills:laravel-builder')
        ->and($doubles['laravel-builder']['message'])
        ->toContain(INVENTORY_SHADOWS_AGENT)
        ->toContain('laravel-claude-skills:laravel-builder');
})->group('Inventory', 'R2', 'AC3');

it('flags a project agent named like a pack agent the same way', function () {
    $doubles = inventory_doubles(Inventory::run(Inventory::sandbox('main'))['json'] ?? [], 'agent');

    expect($doubles)->toHaveKey('laravel-reviewer')
        ->and($doubles['laravel-reviewer']['sources'])->toBe(['project'])
        ->and($doubles['laravel-reviewer']['shadows'])->toBe('laravel-claude-skills:laravel-reviewer')
        ->and($doubles['laravel-reviewer']['message'])->toContain(INVENTORY_SHADOWS_AGENT);
})->group('Inventory', 'R2', 'AC3');

it('flags nothing else: single-source skills and agents, and plugin agents, are not doubles', function () {
    $json = Inventory::run(Inventory::sandbox('main'))['json'] ?? [];

    expect($json['doubles'] ?? [])->toHaveCount(3)
        ->and(array_keys(inventory_doubles($json, 'agent')))->toBe(['laravel-builder', 'laravel-reviewer'])
        ->and(array_keys(inventory_doubles($json, 'skill')))->toBe(['laravel-pitfalls']);
})->group('Inventory', 'R2', 'AC3');

it('does not flag a plugin skill that shares a bare name with a personal or project skill', function () {
    $sandbox = Inventory::sandbox('main');
    $skill = $sandbox['home'].'/.claude/plugins/cache/example-market/notes-kit/2.0.1/skills/laravel-pitfalls';
    mkdir($skill);
    file_put_contents($skill.'/SKILL.md', "---\nname: laravel-pitfalls\ndescription: A plugin skill with a borrowed bare name.\n---\n\nBody.\n");

    $json = Inventory::run($sandbox)['json'] ?? [];
    $skillDoubles = inventory_doubles($json, 'skill');

    // Plugin skills are namespaced (notes-kit:laravel-pitfalls), so they never clash.
    expect(Inventory::keys($json, 'skills'))->toContain('plugin|notes-kit:laravel-pitfalls')
        ->and(array_keys($skillDoubles))->toBe(['laravel-pitfalls'])
        ->and($skillDoubles['laravel-pitfalls']['sources'])->toBe(['personal', 'project'])
        ->and($json['doubles'])->toHaveCount(3);
})->group('Inventory', 'R2', 'AC3');

it('flags no skill double once the personal link is gone, and no agent double once the agent files are', function () {
    $sandbox = Inventory::sandbox('main');
    unlink($sandbox['home'].'/.claude/skills/laravel-pitfalls');
    unlink($sandbox['home'].'/.claude/agents/laravel-builder.md');
    unlink($sandbox['project'].'/.claude/agents/laravel-reviewer.md');

    $json = Inventory::run($sandbox)['json'] ?? [];

    expect($json['doubles'] ?? null)->toBe([])
        ->and(Inventory::keys($json, 'skills'))->not->toContain('personal|laravel-pitfalls');
})->group('Inventory', 'R2', 'AC3');

it('writes no file while flagging doubles', function () {
    $run = Inventory::run(Inventory::sandbox('main'));

    expect($run['json'])->toBeArray()
        ->and($run['changed'])->toBe([]);
})->group('Inventory', 'R2', 'AC3');
