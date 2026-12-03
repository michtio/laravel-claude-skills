<?php

declare(strict_types=1);

/**
 * Gate tests for the shape of the measurement record (R16, AC17): internal-docs/token-log.md
 * holds a per-agent table (agent, model, before, after, quality) with one row per agent in
 * agents/, and run rows (steps, cache reads, cache writes, output).
 *
 * The record is git-ignored, so CI never has it: every test here skips with a message when the
 * file is absent. TOKEN_LOG_FILE points the tests at another file (the gate writer used it to
 * prove passability on a scratch copy). The tests check the shape and that the figures are
 * numbers; whether the numbers are right is the owner's manual read. Exact cell rules are in
 * tests/ctx-S5/CONTRACT.md.
 */

/**
 * The path of the record under test.
 */
function token_log_path(): string
{
    $override = getenv('TOKEN_LOG_FILE');

    return is_string($override) && $override !== '' ? $override : dirname(__DIR__, 2).'/internal-docs/token-log.md';
}

/**
 * The record's lines, or a skip when the file is absent.
 *
 * @return list<string>
 */
function token_log_lines(): array
{
    if (! is_file(token_log_path())) {
        test()->markTestSkipped('internal-docs/token-log.md is git-ignored and absent here; the shape of AC17 is checked wherever it exists');
    }

    return explode("\n", (string) file_get_contents(token_log_path()));
}

/**
 * Splits one markdown table row into trimmed cells.
 *
 * @return list<string>
 */
function token_log_cells(string $line): array
{
    return array_map('trim', explode('|', trim(trim($line), '|')));
}

/**
 * Finds the table whose header row has every wanted column and returns its data rows as
 * column => cell maps, or null when there is no such table.
 *
 * @param list<string> $columns Lower-case column names the header must contain
 *
 * @return list<array<string, string>>|null
 */
function token_log_table(array $columns): ?array
{
    $lines = token_log_lines();
    foreach ($lines as $i => $line) {
        if (! str_starts_with(trim($line), '|')) {
            continue;
        }
        $header = array_map('strtolower', token_log_cells($line));
        if (array_diff($columns, $header) !== []) {
            continue;
        }
        $rows = [];
        for ($j = $i + 1; $j < count($lines) && str_starts_with(trim($lines[$j]), '|'); $j++) {
            $cells = token_log_cells($lines[$j]);
            if (preg_match('/^[\s:|-]+$/', $lines[$j]) === 1) {
                continue;
            }
            $rows[] = array_combine($header, array_pad(array_slice($cells, 0, count($header)), count($header), ''));
        }

        return $rows;
    }

    return null;
}

/**
 * The per-agent table's rows, keyed by agent name (backticks stripped).
 *
 * @return array<string, array<string, string>>
 */
function token_log_agents(): array
{
    $rows = token_log_table(['agent', 'model', 'before', 'after', 'quality']);
    expect($rows)->not->toBeNull('the token log must have a table with the columns Agent, Model, Before, After and Quality');
    $byName = [];
    foreach ($rows as $row) {
        $byName[trim($row['agent'], '` ')] = $row;
    }

    return $byName;
}

/**
 * The pack's agents and their pinned model, from the frontmatter of each file in agents/.
 *
 * @return array<string, string>
 */
function token_log_pack_agents(): array
{
    $agents = [];
    foreach (glob(dirname(__DIR__, 2).'/agents/*.md') ?: [] as $file) {
        $text = (string) file_get_contents($file);
        if (preg_match('/^name:\s*(\S+)\s*$/m', $text, $n) === 1 && preg_match('/^model:\s*(\S+)\s*$/m', $text, $m) === 1) {
            $agents[$n[1]] = $m[1];
        }
    }
    ksort($agents);

    return $agents;
}

/**
 * Whether a cell is a whole number, commas allowed as thousands separators.
 */
function token_log_is_count(string $cell): bool
{
    return preg_match('/^\d{1,3}(,\d{3})+$|^\d+$/', $cell) === 1;
}

it('has one row per pack agent in the per-agent table, and no other row', function () {
    $rows = token_log_agents();
    $expected = array_keys(token_log_pack_agents());

    expect($expected)->not->toBe([]);
    $names = array_keys($rows);
    sort($names);
    expect($names)->toBe($expected);
})->group('SkillContent', 'R16', 'AC17');

it('names the model of each agent as agents/ pins it', function () {
    $rows = token_log_agents();
    foreach (token_log_pack_agents() as $name => $model) {
        expect(strtolower(trim($rows[$name]['model'] ?? '', '` ')))->toBe($model, 'model of '.$name);
    }
})->group('SkillContent', 'R16', 'AC17');

it('has a before and an after first-step figure, as whole numbers, for each agent', function () {
    $rows = token_log_agents();
    foreach (array_keys(token_log_pack_agents()) as $name) {
        expect(token_log_is_count($rows[$name]['before'] ?? ''))->toBeTrue('before figure of '.$name.' must be a whole number, got "'.($rows[$name]['before'] ?? '').'"');
        expect(token_log_is_count($rows[$name]['after'] ?? ''))->toBeTrue('after figure of '.$name.' must be a whole number, got "'.($rows[$name]['after'] ?? '').'"');
    }
})->group('SkillContent', 'R16', 'AC17');

it('names the quality signal of each agent, eval cases or the gate-test task, unchanged or better', function () {
    $rows = token_log_agents();
    foreach (array_keys(token_log_pack_agents()) as $name) {
        $quality = $rows[$name]['quality'] ?? '';
        expect(preg_match('/\b(evals?|gate)\b/i', $quality))->toBe(1, 'quality of '.$name.' must name its eval cases or the gate-test task: "'.$quality.'"');
        expect(preg_match('/\b(unchanged|no regression|better|improved)\b/i', $quality))->toBe(1, 'quality of '.$name.' must say unchanged or better: "'.$quality.'"');
        expect(preg_match('/\b(regressed|worse|fails?|failed)\b/i', $quality))->toBe(0, 'quality of '.$name.' shows a regression: "'.$quality.'"');
    }
})->group('SkillContent', 'R16', 'AC17');

it('has run rows with steps, cache reads, cache writes and output as whole numbers', function () {
    $rows = token_log_table(['steps', 'cache reads', 'cache writes', 'output']);

    expect($rows)->not->toBeNull('the token log must have a run table with the columns Steps, Cache reads, Cache writes and Output');
    expect($rows)->not->toBe([], 'the run table must have at least one row');
    foreach ($rows as $n => $row) {
        foreach (['steps', 'cache reads', 'cache writes', 'output'] as $column) {
            expect(token_log_is_count($row[$column]))->toBeTrue('run row '.($n + 1).': '.$column.' must be a whole number, got "'.$row[$column].'"');
        }
    }
})->group('SkillContent', 'R16', 'AC17');

it('never logs the agent\'s reported token figure', function () {
    $lines = token_log_lines();
    foreach ($lines as $line) {
        if (str_starts_with(trim($line), '|')) {
            expect(preg_match('/\breported\b/i', implode(' ', array_slice(token_log_cells($line), 0, 20))) === 1 && str_contains(strtolower($line), 'tokens'))->toBeFalse('a column of the reported token figure is not allowed: '.$line);
        }
    }
    expect(token_log_table(['steps', 'cache reads', 'cache writes', 'output']))->not->toBeNull('the run table must exist');
})->group('SkillContent', 'R16', 'AC17');
