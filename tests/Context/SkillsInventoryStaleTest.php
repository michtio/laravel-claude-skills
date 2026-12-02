<?php

declare(strict_types=1);

use Michtio\LaravelClaudeSkills\Tests\Support\InventoryHarness as Inventory;

/**
 * Gate tests for AC4 (context-optimisation R3): the inventory flags an installed pack plugin older
 * than the latest release, naming both versions and `claude plugin update
 * laravel-claude-skills@laravel-claude-skills`; before the first release it compares the installed
 * commit with the head of develop; with the lookup offline it says the check was skipped.
 *
 * The lookup goes through `gh api` (no other flags, JSON parsed) against a stub `gh` first on PATH:
 * fixtures/inventory/gh/release (a release whose tag is $STUB_GH_TAG), gh/develop (no release,
 * develop at $STUB_GH_HEAD) and gh/offline (every call fails). No network, no real gh.
 */

const INVENTORY_BEHIND_DEVELOP = 'behind the head of develop';
const INVENTORY_SKIPPED = 'skipped';
const INVENTORY_OLD_SHA = '0123456789abcdef0123456789abcdef01234567';

dataset('release comparisons', [
    'older minor' => ['1.2.0', 'v1.4.0', true],
    'numeric, not text, order' => ['1.9.0', 'v1.10.0', true],
    'same version' => ['1.4.0', 'v1.4.0', false],
    'installed is ahead' => ['1.10.0', 'v1.9.0', false],
]);

afterEach(fn () => Inventory::cleanup());

/**
 * The stale entries of one plugin id.
 *
 * @param array<string, mixed> $json
 *
 * @return list<array<string, mixed>>
 */
function inventory_stale(array $json, string $pluginId = Inventory::PACK_ID): array
{
    return array_values(array_filter(
        $json['stale'] ?? [],
        static fn (array $entry): bool => ($entry['plugin_id'] ?? null) === $pluginId,
    ));
}

it('flags an installed pack plugin older than the latest release, with both versions and the update command', function () {
    $sandbox = Inventory::sandbox('main');
    Inventory::installPack($sandbox, '1.2.0', INVENTORY_OLD_SHA, true);

    $run = Inventory::run($sandbox, 'release', ['STUB_GH_TAG' => 'v1.4.0']);
    $stale = inventory_stale($run['json'] ?? []);

    expect($run['code'])->toBe(0)
        ->and($stale)->toHaveCount(1)
        ->and($stale[0])->toHaveKeys(['plugin_id', 'kind', 'installed', 'latest', 'command', 'message'])
        ->and($stale[0]['kind'])->toBe('release')
        ->and($stale[0]['installed'])->toBe('1.2.0')
        ->and($stale[0]['latest'])->toBe('1.4.0')
        ->and($stale[0]['command'])->toBe(Inventory::UPDATE_COMMAND)
        ->and($stale[0]['message'])
        ->toContain('1.2.0')
        ->toContain('1.4.0')
        ->toContain(Inventory::UPDATE_COMMAND);
})->group('Inventory', 'R3', 'AC4');

it('compares versions as numbers and flags only a plugin that is older', function (string $installed, string $tag, bool $flagged) {
    $sandbox = Inventory::sandbox('main');
    Inventory::installPack($sandbox, $installed, INVENTORY_OLD_SHA, true);

    $run = Inventory::run($sandbox, 'release', ['STUB_GH_TAG' => $tag]);
    $stale = inventory_stale($run['json'] ?? []);

    expect($run['code'])->toBe(0)
        ->and($run['json'])->toBeArray()
        ->and($stale)->toHaveCount($flagged ? 1 : 0);
    if ($flagged) {
        expect($stale[0]['kind'])->toBe('release');
    }
})->with('release comparisons')->group('Inventory', 'R3', 'AC4');

it('before the first release flags an installed commit that is not the head of develop', function () {
    $sandbox = Inventory::sandbox('main');
    Inventory::installPack($sandbox, substr(INVENTORY_OLD_SHA, 0, 12), INVENTORY_OLD_SHA, false);

    $run = Inventory::run($sandbox, 'develop');
    $stale = inventory_stale($run['json'] ?? []);

    expect($run['code'])->toBe(0)
        ->and($stale)->toHaveCount(1)
        ->and($stale[0]['kind'])->toBe('develop')
        ->and($stale[0]['installed'])->toBe('0123456789ab')
        ->and($stale[0]['latest'])->toBe('fedcba987654')
        ->and($stale[0]['command'])->toBe(Inventory::UPDATE_COMMAND)
        ->and($stale[0]['message'])
        ->toContain(INVENTORY_BEHIND_DEVELOP)
        ->toContain('0123456789ab')
        ->toContain('fedcba987654')
        ->toContain(Inventory::UPDATE_COMMAND);
})->group('Inventory', 'R3', 'AC4');

it('before the first release flags nothing when the installed commit is the head of develop', function () {
    $sandbox = Inventory::sandbox('main');
    Inventory::installPack($sandbox, substr(Inventory::DEVELOP_HEAD, 0, 12), Inventory::DEVELOP_HEAD, false);

    $run = Inventory::run($sandbox, 'develop');

    expect($run['code'])->toBe(0)
        ->and($run['json'])->toBeArray()
        ->and(inventory_stale($run['json']))->toBe([]);
})->group('Inventory', 'R3', 'AC4');

it('says the check was skipped when the lookup is offline, and flags nothing else', function () {
    $sandbox = Inventory::sandbox('main');
    Inventory::installPack($sandbox, '1.2.0', INVENTORY_OLD_SHA, true);

    $run = Inventory::run($sandbox, 'offline');
    $stale = inventory_stale($run['json'] ?? []);

    expect($run['code'])->toBe(0)
        ->and($stale)->toHaveCount(1)
        ->and($stale[0]['kind'])->toBe('skipped')
        ->and($stale[0]['message'])->toContain(INVENTORY_SKIPPED)
        ->and($run['json']['stale'])->toHaveCount(1)
        // Everything else is still listed.
        ->and(Inventory::keys($run['json'], 'skills'))->toContain('personal|alpha-skill');
})->group('Inventory', 'R3', 'AC4');

it('makes no lookup and flags nothing when no pack plugin is installed', function () {
    $run = Inventory::run(Inventory::sandbox('main'), 'release', ['STUB_GH_TAG' => 'v9.9.9']);

    expect($run['code'])->toBe(0)
        ->and($run['json'])->toBeArray()
        ->and($run['json']['stale'])->toBe([]);
})->group('Inventory', 'R3', 'AC4');

it('writes no file for any lookup result: sandbox and fixtures hash the same', function (string $gh, string $version, bool $manifestVersion) {
    $sandbox = Inventory::sandbox('main');
    Inventory::installPack($sandbox, $version, INVENTORY_OLD_SHA, $manifestVersion);

    $run = Inventory::run($sandbox, $gh);

    expect($run['json'])->toBeArray()
        ->and($run['changed'])->toBe([]);
})->with([
    'release' => ['release', '1.2.0', true],
    'develop' => ['develop', '0123456789ab', false],
    'offline' => ['offline', '1.2.0', true],
])->group('Inventory', 'R3', 'AC4');
