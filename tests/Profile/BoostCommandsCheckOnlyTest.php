<?php

declare(strict_types=1);

/**
 * The setup reads Boost's command list only under `--check`: the read boots Testbench in a
 * child process, so an ordinary run never pays for it.
 *
 * Requirements R4, R8. Skills-gaps row 302 (S11e review round 1). Builder-written under G3.
 */

use Michtio\LaravelClaudeSkills\Setup\BoostCommandsSource;

/**
 * Bind a source that records every root it is asked about and reports no commands.
 */
function checkOnlySource(): object
{
    $source = new class implements BoostCommandsSource
    {
        /** @var list<string> */
        public array $roots = [];

        public function read(string $root): ?array
        {
            $this->roots[] = $root;

            return [];
        }
    };
    app()->instance(BoostCommandsSource::class, $source);

    return $source;
}

it('does not read the boost commands on a run without --check', function (array $options) {
    $dir = $this->applied('package', ['version' => 1]);
    $source = checkOnlySource();

    [$code, $output] = $this->setupRun($dir, $options);

    expect($source->roots)->toBe([])
        ->and($code)->toBe(0)
        ->and($output)->not->toContain('no commands in the boost namespace');
})->with([
    'plain run' => [[]],
    '--yes' => [['--yes' => true]],
])->group('R4', 'R8');

it('reads them under --check', function () {
    $dir = $this->applied('package', ['version' => 1]);
    $source = checkOnlySource();

    [$code] = $this->setupRun($dir, ['--check' => true]);

    expect($source->roots)->toHaveCount(1)
        ->and($code)->toBe(1);
})->group('R4', 'R8');
