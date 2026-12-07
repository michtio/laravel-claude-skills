<?php

declare(strict_types=1);

use Michtio\LaravelClaudeSkills\Tests\Support\ContextWriteHarness as Write;

/**
 * Gate tests for the text of the setup step, the Boost skill `laravel-project-setup`
 * (resources/boost/skills/laravel-project-setup/SKILL.md), for AC5 to AC7, AC10, AC11 and AC19:
 * the proposal rules, the MCP question, the hard-block line, the deny forms, the connector note,
 * the rerun and the boundary with user and team settings.
 *
 * A rule counts only when one line of the file (a paragraph or a bullet) carries all of its
 * operative words, as in the pack's other text gates. Patterns are case-insensitive; the exact
 * patterns are below and in tests/ctx-S3/CONTRACT.md.
 */

/**
 * Asserts that one line of the skill carries every pattern, naming the first one when none does.
 *
 * @param list<string> $patterns
 */
function skill_rule(array $patterns): int
{
    expect(is_file(Write::skill()))->toBeTrue('resources/boost/skills/laravel-project-setup/SKILL.md must exist');
    $line = Write::skillLine($patterns);
    expect($line)->not->toBeNull('no single line of the skill matches all of: '.implode('  ', $patterns));

    return (int) $line;
}

it('is a Boost skill named laravel-project-setup', function () {
    expect(is_file(Write::skill()))->toBeTrue('resources/boost/skills/laravel-project-setup/SKILL.md must exist');
    $lines = explode("\n", (string) file_get_contents(Write::skill()));

    expect($lines[0])->toBe('---')
        ->and(in_array('name: laravel-project-setup', $lines, true))->toBeTrue();
})->group('ContextWrite', 'R4');

it('never proposes the pack skills, the pack plugin or Boost skills', function () {
    skill_rule(['/\b(never|must not|do not|don\'t)\b/i', '/propos/i', '/pack/i', '/plugin/i', '/boost/i']);
})->group('ContextWrite', 'R4', 'AC5');

it('keeps the skills and plugins it is unsure about on', function () {
    skill_rule(['/unsure/i', '/stays? on/i']);
})->group('ContextWrite', 'R4', 'AC5');

it('writes nothing unless the person\'s own message says yes', function () {
    skill_rule(['/writes? nothing|nothing is written/i', '/unless/i', '/\byes\b/i']);
})->group('ContextWrite', 'R4', 'AC5');

it('writes skillOverrides off for skills and enabledPlugins false for whole plugins', function () {
    skill_rule(['/skillOverrides/', '/"off"|`off`/i']);
    skill_rule(['/enabledPlugins/', '/\bfalse\b/i']);
})->group('ContextWrite', 'R4', 'AC5');

it('asks which MCP servers to deny', function () {
    skill_rule(['/\bwhich\b/i', '/MCP servers/i', '/\bdeny\b/i', '/\?/']);
})->group('ContextWrite', 'R5', 'AC6');

it('lists every server with its source, what it is and its cost, and marks Boost kept', function () {
    skill_rule(['/every server/i', '/source/i', '/cost/i']);
    skill_rule(['/laravel-boost/', '/\bkept\b/i']);
})->group('ContextWrite', 'R5', 'AC6');

it('writes nothing without an answer that names the servers to deny', function () {
    skill_rule(['/writes? nothing|nothing is written/i', '/\banswer\b/i', '/servers?/i']);
})->group('ContextWrite', 'R5', 'AC6');

it('says before the question that a deniedMcpServers entry is a hard block for this project', function () {
    $hardBlock = skill_rule(['/deniedMcpServers/', '/hard block/i', '/this project/i', '/never needs?/i']);
    $question = skill_rule(['/\bwhich\b/i', '/MCP servers/i', '/\bdeny\b/i', '/\?/']);

    expect($hardBlock)->toBeLessThan($question);
})->group('ContextWrite', 'R6', 'AC7');

it('names the deny forms: disabledMcpjsonServers for .mcp.json, deniedMcpServers serverName for the rest', function () {
    skill_rule(['/disabledMcpjsonServers/', '/\.mcp\.json/']);
    skill_rule(['/deniedMcpServers/', '/serverName/']);
    skill_rule(['/plugin:\S+:\S+/', '/serverName|qualified/i']);
    skill_rule(['/connector/i', '/display name/i']);
})->group('ContextWrite', 'R6', 'AC7');

it('explains ENABLE_CLAUDEAI_MCP_SERVERS=false and why not disableClaudeAiConnectors', function () {
    skill_rule(['/ENABLE_CLAUDEAI_MCP_SERVERS=false/', '/shell/i']);
    skill_rule(['/disableClaudeAiConnectors/', '/\b(never|not|nothing|no)\b/i', '/turn.* (back )?on|re-?enable/i']);
})->group('ContextWrite', 'R8', 'AC10');

it('never writes or suggests disableClaudeAiConnectors', function () {
    expect(is_file(Write::skill()))->toBeTrue('resources/boost/skills/laravel-project-setup/SKILL.md must exist');
    foreach (explode("\n", (string) file_get_contents(Write::skill())) as $number => $line) {
        if (str_contains($line, 'disableClaudeAiConnectors')) {
            expect(preg_match('/\b(never|not|nothing|no|don\'t|do not)\b/i', $line))->toBe(1, 'line '.($number + 1).' names disableClaudeAiConnectors without refusing it');
        }
    }
})->group('ContextWrite', 'R8', 'AC10');

it('lists what a rerun adds, shows every current hiding and denial and lifts only the chosen entry', function () {
    skill_rule(['/rerun/i', '/since the last run/i']);
    skill_rule(['/\blift/i', '/only that entry|just that entry|only the entry/i']);
})->group('ContextWrite', 'R9', 'AC11');

it('lists items off by user or team settings as such and leaves them alone', function () {
    skill_rule(['/off by your user or team settings/i']);
    skill_rule(['/never/i', '/re-?enabl/i']);
    skill_rule(['/\blift/i', '/did not write|didn\'t write|not written by/i']);
})->group('ContextWrite', 'R18', 'AC19');

it('runs the scripts on the host and not inside DDEV', function () {
    skill_rule(['/\bhost\b/i', '/DDEV/']);
    skill_rule(['/skills_inventory\.py/']);
    skill_rule(['/context_write\.py/']);
})->group('ContextWrite', 'R4', 'R5');
