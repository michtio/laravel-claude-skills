<?php

declare(strict_types=1);

/**
 * The README's Install section puts the Claude Code plugin first.
 *
 * Requirement R88, AC193. The agents ship only as a Claude Code plugin, so a reader who follows the Composer and
 * Boost steps alone never gets them: the section's first paragraph says so and gives both `/plugin` commands, before
 * any Composer or Boost step. The paragraph is the first block of text after the `## Install` heading up to the first
 * blank line; a fenced code block that opens inside that block, or directly after it, belongs to it (the commands may
 * stand in prose or in a fence). The second sentence of R88 (the plugin those commands install matches the released
 * pack, the marketplace serving the default branch) has no criterion and is a release step, not tested here.
 * Contract: tests/S12r/CONTRACT.md, section 6.
 */

const README_PLUGIN_MARKETPLACE = '/plugin marketplace add michtio/laravel-claude-skills';

const README_PLUGIN_INSTALL = '/plugin install laravel-claude-skills@laravel-claude-skills';

/**
 * The README's `## Install` section, up to the next level-2 heading.
 */
function readmeInstallSection(): string
{
    $readme = (string) file_get_contents(__DIR__.'/../../README.md');

    expect(preg_match('/^## Install\n(.*?)(?=^## |\z)/ms', $readme, $match))->toBe(1, 'README.md has no level-2 Install section');

    return (string) ($match[1] ?? '');
}

/**
 * The first paragraph of a section: its first block of lines up to a blank line, plus a fenced code block that
 * opens inside the block or directly after it.
 */
function readmeFirstParagraph(string $section): string
{
    $lines = preg_split('/\R/', ltrim($section, "\n")) ?: [];
    $paragraph = [];
    $fenced = false;

    foreach ($lines as $index => $line) {
        if (str_starts_with(ltrim($line), '```')) {
            $fenced = ! $fenced;
            $paragraph[] = $line;

            continue;
        }

        if (! $fenced && trim($line) === '') {
            $next = $lines[$index + 1] ?? '';

            // A blank line followed directly by a fence that has not been part of the block yet: the fence belongs to it.
            if (str_starts_with(ltrim($next), '```') && ! in_array(true, array_map(static fn (string $kept): bool => str_starts_with(ltrim($kept), '```'), $paragraph), true)) {
                $paragraph[] = $line;

                continue;
            }

            break;
        }

        $paragraph[] = $line;
    }

    return implode("\n", $paragraph);
}

it('says in the first paragraph of the Install section that the agents ship only as a Claude Code plugin', function () {
    $paragraph = readmeFirstParagraph(readmeInstallSection());

    expect($paragraph)->toMatch('/\bagents\b/i')
        ->toMatch('/\bonly\b/i')
        ->toMatch('/Claude Code plugin/i');
})->group('R88', 'AC193');

it('gives both /plugin commands in the first paragraph of the Install section', function () {
    $paragraph = readmeFirstParagraph(readmeInstallSection());

    expect($paragraph)->toContain(README_PLUGIN_MARKETPLACE)
        ->toContain(README_PLUGIN_INSTALL);
})->group('R88', 'AC193');

it('puts the plugin commands before every Composer and Boost step of the Install section', function () {
    $section = readmeInstallSection();
    $install = strpos($section, README_PLUGIN_INSTALL);
    $marketplace = strpos($section, README_PLUGIN_MARKETPLACE);

    expect($install)->not->toBeFalse()
        ->and($marketplace)->not->toBeFalse()
        ->and($marketplace < $install)->toBeTrue('the marketplace command comes after the install command');

    foreach (['composer require', 'composer config', 'boost:install', 'claude-skills:setup'] as $step) {
        $at = strpos($section, $step);

        expect($at === false || $install < $at)->toBeTrue('the section names `'.$step.'` before the plugin commands');
    }
})->group('R88', 'AC193');
