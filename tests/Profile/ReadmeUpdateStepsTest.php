<?php

declare(strict_types=1);

/**
 * The README's update steps say what refreshes the skills and when a setup rerun is needed.
 *
 * Requirement R133, AC245 (its last clause). The section is the README's `## Upgrading` heading up to the next `## `
 * heading. A rule counts when ONE line of it (a paragraph or a list item, as the README writes them) carries it by its
 * operative words; the wording around them is the builder's. All matching is case-insensitive.
 * - `boost:update` alone refreshes the skills: one line holds `boost:update`, `alone` and `skills`;
 * - a setup rerun is only needed for new setup-owned files: one line holds `setup`, a rerun word, `only`, `new` and
 *   `setup-owned` (or "files the setup owns" or "files the setup writes").
 * Earlier locked tests keep the section's `composer update`, `claude-skills:setup`, `boost:update` and `--check`
 * (tests/gate/test_stores_sessions_naming_and_audits.py, tests/gate/test_ll2_readme_updates.py).
 * Contract: tests/S12aa/CONTRACT.md.
 */

/**
 * The lines of the README's Upgrading section.
 *
 * @return list<string>
 */
function readmeUpdateLines(): array
{
    $readme = (string) file_get_contents(dirname(__DIR__, 2).'/README.md');
    preg_match('/^## Upgrading[^\n]*\n(.*?)(?=^## |\z)/ms', $readme, $match);

    return preg_split('/\R/', $match[1] ?? '') ?: [];
}

/**
 * Whether one line of the section matches every pattern.
 *
 * @param list<string> $patterns
 */
function readmeUpdateLineHolds(array $patterns): bool
{
    foreach (readmeUpdateLines() as $line) {
        $holds = true;

        foreach ($patterns as $pattern) {
            $holds = $holds && preg_match($pattern, $line) === 1;
        }

        if ($holds) {
            return true;
        }
    }

    return false;
}

it('has an update section to read', function () {
    expect(count(readmeUpdateLines()))->toBeGreaterThan(5);
})->group('R133', 'AC245');

it('says that boost:update alone refreshes the skills', function () {
    expect(readmeUpdateLineHolds(['/boost:update/i', '/\balone\b/i', '/\bskills\b/i']))
        ->toBeTrue('no line of the README\'s update steps says boost:update alone refreshes the skills');
})->group('R133', 'AC245');

it('says that a setup rerun is only needed for new setup-owned files', function () {
    expect(readmeUpdateLineHolds(['/\bsetup\b/i', '/\bre-?run\b/i', '/\bonly\b/i', '/\bnew\b/i', '/setup-owned|files? the setup (owns|writes)|owned by the setup/i']))
        ->toBeTrue('no line of the README\'s update steps says a setup rerun is only needed for new setup-owned files');
})->group('R133', 'AC245');
