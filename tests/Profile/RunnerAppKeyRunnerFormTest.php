<?php

declare(strict_types=1);

/**
 * The throwaway app key command in a package's runner guideline takes the runner's form.
 *
 * Requirement R78 (AC159). On DDEV the key assignment and the Pest command go to the container's shell as one
 * double-quoted string, so `ddev exec` runs Pest with the key in its environment; on the host they run as written.
 */
it('gives the throwaway app key command in the runner form', function (bool $ddev, string $command) {
    $dir = $this->project('package', ddev: $ddev);

    $this->setupRun($dir, ['--yes' => true]);
    $guideline = (string) $this->read($dir, '.ai/guidelines/claude-skills-runner.md');

    expect($guideline)->toContain('`'.$command.'`');
})->with([
    'package on DDEV' => [true, 'ddev exec "APP_KEY=base64:$(openssl rand -base64 32) vendor/bin/pest"'],
    'package on the host' => [false, 'APP_KEY=base64:$(openssl rand -base64 32) vendor/bin/pest'],
])->group('R78', 'AC159');
