<?php

declare(strict_types=1);

/**
 * `laravel.setup_skip` is a list of paths relative to the project root; anything else is refused with its field path,
 * and nothing is written.
 *
 * Requirement R133 (the profile's `laravel.setup_skip` lists paths the setup never writes). The criteria leave the
 * refusals open; these pin the house form of the other list options (`laravel.ci_extensions.<index>`).
 */

it('refuses an invalid setup_skip with its field path and writes nothing', function (mixed $skip, array $needles) {
    $dir = $this->project('app', ddev: true);
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['setup_skip' => $skip]]);
    $before = $this->snapshot($dir);

    foreach ([['--check' => true], ['--yes' => true]] as $options) {
        [$code, $output] = $this->setupRun($dir, $options);

        expect($code)->toBe(1)
            ->and($output)->toContain('Invalid profile .ai/skills-profile.json');

        foreach ($needles as $needle) {
            expect($output)->toContain($needle);
        }

        expect($this->snapshot($dir))->toBe($before);
    }
})->with([
    'not a list' => ['.githooks/commit-msg', ['laravel.setup_skip', 'must be a list']],
    'an object' => [['hook' => '.githooks/commit-msg'], ['laravel.setup_skip', 'must be a list']],
    'not a string' => [[42], ['laravel.setup_skip.0']],
    'empty' => [[''], ['laravel.setup_skip.0']],
    'absolute' => [['/etc/passwd'], ['laravel.setup_skip.0', 'leading']],
    'dot slash' => [['./phpunit.xml'], ['laravel.setup_skip.0']],
    'parent part' => [['../sibling/phpunit.xml'], ['laravel.setup_skip.0']],
    'inner parent part' => [['.ddev/../phpunit.xml'], ['laravel.setup_skip.0']],
    'doubled slash' => [['.ddev//config.claude-skills.yaml'], ['laravel.setup_skip.0']],
    'trailing slash' => [['.githooks/'], ['laravel.setup_skip.0']],
    'backslash' => [['.ddev\\config.claude-skills.yaml'], ['laravel.setup_skip.0', 'forward slashes']],
    'control character' => [[".githooks/commit-msg\n"], ['laravel.setup_skip.0']],
    'the manifest' => [['.ai/claude-skills-setup.json'], ['laravel.setup_skip.0', 'always keeps']],
    'twice' => [['phpunit.xml', 'phpunit.xml'], ['laravel.setup_skip.1', 'twice']],
])->group('R133');

it('accepts a valid setup_skip and prints it among the options', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['setup_skip' => ['.githooks/commit-msg', 'phpunit.xml']]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and($output)->toContain('setup_skip: .githooks/commit-msg, phpunit.xml (profile)')
        ->and($output)->not->toContain('Invalid profile')
        ->and(is_file($dir.'/.githooks/commit-msg'))->toBeFalse('a skipped path was written')
        ->and(is_file($dir.'/phpunit.xml'))->toBeFalse('a skipped path was written');
})->group('R133');

it('names a setup_skip entry that matches no file the setup writes', function () {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['setup_skip' => ['.ddev/config.claude-skill.yaml']]]);

    [$code, $output] = $this->setupRun($dir, ['--yes' => true]);

    expect($code)->toBe(0)
        ->and($output)->toContain('laravel.setup_skip names .ddev/config.claude-skill.yaml, which the setup does not write in this project');
})->group('R133');
