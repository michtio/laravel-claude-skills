<?php

declare(strict_types=1);

/**
 * `--yes` leaves a `testbench.yaml` whose owned values (`laravel`, `APP_DEBUG`) are the project's own, and
 * `--restore=testbench.yaml` rewrites it (on a rerun `--replace` writes nothing: R133, readings item 3).
 *
 * Requirements R9 and R87 (amended 2026-12-01): a file the setup would replace is left under `--yes`. A file the
 * setup has no record of writing counts as edited by hand when an owned value is present and differs from the setup's.
 */

use Michtio\LaravelClaudeSkills\Tests\Support\OwnProjectFiles;

it('leaves a testbench.yaml with its own owned value under --yes and replaces it under --restore', function (string $yaml) {
    $dir = $this->project('package');
    OwnProjectFiles::put($dir, 'testbench.yaml', $yaml);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and(file_get_contents($dir.'/testbench.yaml'))->toBe($yaml)
        ->and($output)->toContain('Left as it is: testbench.yaml');

    [$code] = $this->setupRun($dir, ['--yes' => true, '--restore' => ['testbench.yaml']]);
    $after = (string) file_get_contents($dir.'/testbench.yaml');

    expect($code)->toBe(0)
        ->and($after)->not->toBe($yaml)
        ->and($after)->toContain('APP_DEBUG');
})->with([
    'APP_DEBUG false in a map' => ["laravel: './'\nenv:\n  APP_DEBUG: false\n"],
    'APP_DEBUG 0 in a map' => ["laravel: './'\nenv:\n  APP_DEBUG: 0\n"],
    'APP_DEBUG=false in a list' => ["laravel: './'\nenv:\n  - APP_DEBUG=false\n"],
    'a skeleton path of its own' => ["laravel: ./skeleton\nenv:\n  APP_DEBUG: true\n"],
])->group('R9', 'R87');

it('rewrites an unrecorded testbench.yaml that holds no owned value of its own under --yes', function () {
    $dir = $this->project('package');
    OwnProjectFiles::put($dir, 'testbench.yaml', "providers: []\n");

    [$code] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and(file_get_contents($dir.'/testbench.yaml'))->toContain('APP_DEBUG');
})->group('R9', 'R87');
