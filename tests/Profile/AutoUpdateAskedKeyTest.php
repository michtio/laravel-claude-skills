<?php

declare(strict_types=1);

/**
 * `laravel.auto_update_asked` in the profile: the record that `laravel-project-setup` asked the auto-update
 * question once (R13). `scripts/marketplace_autoupdate.py --record-asked` writes it; `claude-skills:setup` only
 * reads the profile, so it must accept the key without warning about it and refuse a value that is not a boolean.
 */
it('accepts laravel.auto_update_asked as a known key, without the unknown-key warning', function (bool $value) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['auto_update_asked' => $value]]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($output)->not->toContain('Invalid profile')
        ->not->toContain('Ignoring unknown profile key: laravel.auto_update_asked');
})->with([true, false])->group('R13');

it('refuses a laravel.auto_update_asked that is not true or false, naming the field', function (mixed $value) {
    $dir = $this->project('app');
    $this->writeProfile($dir, ['version' => 1, 'laravel' => ['auto_update_asked' => $value]]);

    [$code, $output] = $this->setupRun($dir, ['--check' => true]);

    expect($code)->toBe(1)
        ->and($output)->toContain('Invalid profile .ai/skills-profile.json: laravel.auto_update_asked:');
})->with(['yes', 1, null, 'true'])->group('R13');
