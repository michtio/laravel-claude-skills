<?php

declare(strict_types=1);

/**
 * Gate tests for the recorded proof of MCP name matching (context-optimisation R10, AC12).
 *
 * The record is internal-docs/spikes/2026-11-30-mcp-matching.md. The plan places it in the
 * git-ignored internal-docs/ (a spike record, like the other specs and research), so it is
 * never committed and CI has no copy: the record checks skip with a message when
 * internal-docs/ is absent and run wherever it exists (the builder's checkout). The probe
 * script scripts/probe_mcp_matching.sh IS committed, so its checks always run.
 *
 * Only the row structure is pinned, never the prose: one table row per probe form, whose
 * first cell names the form, with a command (second cell), an output excerpt (third cell)
 * and a result (last cell: matched, not matched, blocked or restored).
 */

const MCP_RECORD_ROOT = __DIR__.'/../..';
const MCP_RECORD_PATH = MCP_RECORD_ROOT.'/internal-docs/spikes/2026-11-30-mcp-matching.md';
const MCP_RECORD_BASE = 'f1c1c68';
const MCP_RECORD_MERGE = '2e45547';

dataset('mcp probe forms', [
    'tools: exact mcp__<server>__*' => ['~mcp__chrome-devtools-isolated__\*~'],
    'tools: prefix mcp__chrome-devtools*' => ['~mcp__chrome-devtools\*~'],
    'tools: bare mcp__chrome-devtools' => ['~mcp__chrome-devtools(?![\w*-])~'],
    'tools: plugin-qualified mcp__plugin_<plugin>_chrome-devtools__*' => ['~mcp__plugin_\S*chrome-devtools__\*~'],
    'deniedMcpServers: bare key' => ['~deniedMcpServers.*\bbare\b|\bbare\b.*deniedMcpServers~is'],
    'deniedMcpServers: plugin-qualified name' => ['~deniedMcpServers.*plugin:|plugin:.*deniedMcpServers~is'],
    'settings.local.json deny of a user server' => ['~settings\.local\.json.*user server|user server.*settings\.local\.json~is'],
    'settings.local.json deny of a connector' => ['~settings\.local\.json.*connector|connector.*settings\.local\.json~is'],
    'the restore' => ['~restor~i'],
]);

/**
 * @return array<int, array<int, string>> table rows as trimmed cells
 */
function mcp_record_rows(string $markdown): array
{
    $rows = [];
    foreach (preg_split('/\R/', $markdown) as $line) {
        $line = trim($line);
        if (! str_starts_with($line, '|') || preg_match('/^\|[\s:|-]+\|?$/', $line)) {
            continue;
        }
        $rows[] = array_map('trim', explode('|', trim($line, '|')));
    }

    return $rows;
}

function mcp_record_skip_without_docs(): void
{
    if (! is_dir(MCP_RECORD_ROOT.'/internal-docs')) {
        test()->markTestSkipped('internal-docs/ is git-ignored and absent here (CI); the MCP matching record is checked only where it exists.');
    }
}

it('has the MCP matching record', function () {
    mcp_record_skip_without_docs();

    expect(is_file(MCP_RECORD_PATH))->toBeTrue('internal-docs/spikes/2026-11-30-mcp-matching.md must exist');
})->group('McpMatchingRecord', 'AC12');

it('names the Claude Code version', function () {
    mcp_record_skip_without_docs();
    expect(is_file(MCP_RECORD_PATH))->toBeTrue('record missing');

    expect(file_get_contents(MCP_RECORD_PATH))->toMatch('/Claude Code[^\n]*\d+\.\d+\.\d+/i');
})->group('McpMatchingRecord', 'AC12');

it('has a row with a command, an output excerpt and a result for each probe form', function (string $pattern) {
    mcp_record_skip_without_docs();
    expect(is_file(MCP_RECORD_PATH))->toBeTrue('record missing');

    $rows = array_values(array_filter(
        mcp_record_rows((string) file_get_contents(MCP_RECORD_PATH)),
        fn (array $cells) => count($cells) >= 4 && preg_match($pattern, $cells[0]) === 1,
    ));
    expect($rows)->not->toBeEmpty('no table row of 4 or more cells names this probe form in its first cell');

    $complete = array_filter($rows, function (array $cells) {
        $result = end($cells);

        return $cells[1] !== '' && $cells[2] !== ''
            && preg_match('/\b(not matched|matched|blocked|restored)\b/i', $result) === 1;
    });
    expect($complete)->not->toBeEmpty('the row needs a command (cell 2), an output excerpt (cell 3) and a result (last cell: matched, not matched, blocked or restored)');
})->with('mcp probe forms')->group('McpMatchingRecord', 'AC12');

it('ships the probe script, executable', function () {
    $script = MCP_RECORD_ROOT.'/scripts/probe_mcp_matching.sh';

    expect(is_file($script))->toBeTrue('scripts/probe_mcp_matching.sh must exist');
    expect(is_executable($script))->toBeTrue('scripts/probe_mcp_matching.sh must be executable');
})->group('McpMatchingRecord', 'AC12');

it('changes no file under agents/ in the S1 merge itself', function () {
    if (! is_dir(MCP_RECORD_ROOT.'/.git')) {
        test()->markTestSkipped('No git history here; the agents/ unchanged check needs it.');
    }
    exec('git -C '.escapeshellarg(MCP_RECORD_ROOT).' cat-file -e '.MCP_RECORD_BASE.'^{commit} 2>&1', $out, $known);
    if ($known !== 0) {
        test()->markTestSkipped('Base commit '.MCP_RECORD_BASE.' is not in this clone (shallow or fresh); skipping.');
    }

    // S1's own guard (no agent change before the proof), scoped to S1's own diff: the merge
    // commit against its first parent. Later slices (S4 adds tools lines) may change agents/.
    exec('git -C '.escapeshellarg(MCP_RECORD_ROOT).' cat-file -e '.MCP_RECORD_MERGE.'^{commit} 2>&1', $o2, $merged);
    if ($merged !== 0) {
        test()->markTestSkipped('S1 merge commit '.MCP_RECORD_MERGE.' is not in this clone; skipping.');
    }
    exec('git -C '.escapeshellarg(MCP_RECORD_ROOT).' diff --quiet '.MCP_RECORD_MERGE.'^1 '.MCP_RECORD_MERGE.' -- agents/', $o, $code);

    expect($code)->toBe(0, 'a file under agents/ changed in the S1 merge '.MCP_RECORD_MERGE);
})->group('McpMatchingRecord');
